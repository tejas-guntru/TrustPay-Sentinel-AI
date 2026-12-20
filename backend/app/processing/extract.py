"""Pure extraction. No network requests or payment actions."""
import ipaddress
import re
import unicodedata
from collections import defaultdict
from decimal import Decimal
from urllib.parse import urlsplit, unquote

from pydantic import TypeAdapter
from app.contracts.inputs import Upi

UPI = TypeAdapter(Upi)
VPA = r"(?<![\w.-])[a-zA-Z0-9][\w.-]*@[a-zA-Z0-9][\w.-]*"
NUMBER = r"(?:[0-9]{1,7}(?:\.[0-9]{1,2})?)"
AMOUNT = re.compile(rf"(?i)(?:₹|\bINR|\bRs\.?|\bamount\s*[:=]?)\s*({NUMBER})(?![\d.,]\d|\d)|(?<![\d.,-])({NUMBER})\s*(?:INR\b|rupees\b|रुपये|रुपए|రూపాయలు)")
PHRASES = {
    "urgency": "urgent|immediately|right now|hurry|వెంటనే|తక్షణమే|तुरंत|अभी|जल्दी|jaldi|ventane",
    "threat": "arrest|penalty|police|legal action|అరెస్ట్|జరిమానా|पुलिस|गिरफ्तार|जुर्माना",
    "secrecy": "do not tell|don't tell|keep secret|ఎవరికీ చెప్ప|రహస్య|किसी को मत|गुप्त",
    "refund": "refund|money back|రీఫండ్|రిఫండ్|रिफंड|वापसी",
    "cashback": "cashback|cash back|క్యాష్‌బ్యాక్|క్యాష్ బ్యాక్|कैशबैक",
    "blocking": "blocked|suspended|బ్లాక్|నిలిపి|बंद|ब्लॉक",
    "kyc": "kyc|కేవైసీ|केवाईसी",
    "recruitment": "recruitment|job offer|ఉద్యోగ|नौकरी|भर्ती",
    "investment": "invest|returns|పెట్టుబడి|निवेश",
    "advance": "advance|upfront|ముందస్తు|अग्रिम",
    "verification": "verification fee|processing fee|ధృవీకరణ రుసుము|सत्यापन शुल्क",
    "credentials": "otp|pin|ओटीपी|पिन|ఓటీపీ|పిన్|verification code",
    "remote_access": "anydesk|teamviewer|share screen|remote access|స్క్రీన్ షేర్|स्क्रीन शेयर",
    "repeat": "pay again|send again|మళ్ళీ పంప|మళ్లీ పంప|फिर से भेज|दोबारा",
    "send": "send|pay|transfer|పంప|చెల్లి|भेज|भुगतान|bhejo|pampandi",
    "receive": "receive|get money|పొంద|పుచ్చు|पाने|प्राप्त",
    "collect": "collect request|approve|ఆమోద|स्वीकार|अनुमोद",
}


def minor(number):
    if re.fullmatch(NUMBER, number):
        value = int(Decimal(number) * 100)
        if 1 <= value <= 100_000_000:
            return value
    raise ValueError("Malformed money")


def identifier(raw):
    vpa = UPI.validate_python(raw)
    local, handle = vpa.split("@")
    return dict(recipient_identifier=vpa, local_part=local, handle=handle, syntax_valid=True)


def url(raw):
    parsed = urlsplit(raw)
    host = parsed.hostname
    if not host or parsed.scheme not in ("http", "https") or re.search(r"[\s\\]", raw):
        raise ValueError("Invalid URL")
    try:
        ipaddress.ip_address(host)
        ip = True
    except ValueError:
        ip = False
    if not ip and any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                      for label in host.encode("idna").decode().rstrip(".").split(".")):
        raise ValueError("Invalid hostname")
    return dict(url_text=raw, url_scheme=parsed.scheme, hostname=host, port=parsed.port,
                path_length=len(parsed.path), query_length=len(parsed.query), url_length=len(raw),
                ip_host=ip, has_userinfo=parsed.username is not None, unicode_host=not host.isascii(),
                punycode="xn--" in host, known_shortener=host in {"bit.ly","t.co","tinyurl.com","goo.gl"})


def qr(raw, warnings):
    result = {"payload_type":"invalid"}
    try:
        link = urlsplit(raw)
    except ValueError:
        warnings.append("MALFORMED_URI")
        return result
    scheme = link.scheme
    result.update(uri_scheme=scheme, authority=link.netloc, uri_path=link.path)
    if not scheme and "://" in raw:
        warnings.append("MALFORMED_URI")
        return result
    if scheme != "upi":
        if scheme in ("http","https"):
            try:
                result.update(url(raw), payload_type="url")
            except ValueError:
                warnings.append("MALFORMED_URL")
        elif scheme in ("bitcoin","ethereum","paytmmp","phonepe"):
            result["payload_type"] = "other_payment"
        elif scheme:
            result["payload_type"] = "unsupported"
            warnings.append("UNEXPECTED_SCHEME")
        else:
            result["payload_type"] = "plain_text"
        return result
    result["payload_type"] = "upi_payment"
    if any(char.isspace() for char in raw):
        warnings.append("UNESCAPED_WHITESPACE")
    if link.netloc.lower() != "pay" or link.path or link.fragment:
        warnings.append("UNEXPECTED_AUTHORITY_PATH")
    fields = defaultdict(list)
    parts = link.query.split("&")
    if len(parts)>32:
        raise ValueError("Parameter limit")
    for part in parts:
        key, sep, value = part.partition("=")
        if not sep or not key or not value:
            warnings.append("MALFORMED_PARAMETER")
        if re.search(r"%(?![0-9a-fA-F]{2})",part):
            warnings.append("INVALID_ENCODING")
            continue
        try:
            key, value = unquote(key, errors="strict").lower(), unquote(value, errors="strict")
        except UnicodeError:
            warnings.append("INVALID_ENCODING")
            continue
        if any(unicodedata.category(c) in {"Cc","Cf"} for c in key+value):
            warnings.append("CONTROL_CHARACTER")
            continue
        if len(value)>128 or len(key)>32:
            warnings.append("LONG_PARAMETER")
        if not re.fullmatch("[a-z][a-z0-9_-]{0,31}",key):
            warnings.append("INVALID_PARAMETER_NAME")
            continue
        fields[key].append(value)
    names = {"pn":"claimed_recipient_name","tn":"note","tr":"transaction_reference",
             "tid":"transaction_id","mc":"merchant_category","cu":"currency"}
    duplicates = [k for k,v in fields.items() if len(v)>1]
    conflicts = [k for k in duplicates if len(set(fields[k]))>1]
    unknown = [k for k in fields if k not in {*names,"pa","am"}]
    nested = any(re.search(r"(?i)https?://",v) for values in fields.values() for v in values)
    result.update(duplicates=duplicates, conflicts=conflicts, unknown_parameters=unknown,
                  nested_url=nested, parameter_count=len(parts),
                  invalid_encoding="INVALID_ENCODING" in warnings)
    for flag, label in [(duplicates,"DUPLICATE_PARAMETERS"), (conflicts,"CONFLICTING_PARAMETERS"),
                        (unknown,"UNKNOWN_PARAMETERS"), (nested,"NESTED_URL")]:
        if flag:
            warnings.append(label)
    for k,name in names.items():
        if k in fields and k not in conflicts:
            result[name] = fields[k][0]
    result["missing_recipient"] = not fields.get("pa",[""])[0]
    if result["missing_recipient"]:
        warnings.append("MISSING_RECIPIENT")
    elif "pa" not in conflicts:
        try:
            result.update(identifier(fields["pa"][0]))
        except ValueError:
            warnings.append("INVALID_RECIPIENT")
    if any(v!="INR" for v in fields.get("cu",[])):
        warnings.append("UNSUPPORTED_CURRENCY")
    elif "am" in fields:
        try:
            result["amounts"] = [minor(v) for v in fields["am"]]
            if "am" not in conflicts:
                result["amount_minor_units"] = result["amounts"][0]
        except ValueError:
            warnings.append("INVALID_AMOUNT")
    result["recipient_candidates"] = [v for v in fields.get("pa",[]) if v]
    result["parse_warnings"] = list(dict.fromkeys(warnings))
    return result


def text_features(raw, warnings):
    if any(unicodedata.category(c) == "Cf" for c in raw):
        warnings.append("FORMAT_CHARACTER")
    text = " ".join(unicodedata.normalize("NFC",raw).split())
    scripts = [k for k,r in {"te":r"[\u0c00-\u0c7f]","hi":r"[\u0900-\u097f]","en":"[a-zA-Z]"}.items() if re.search(r,text)]
    urls = [u.rstrip(".,);।") for u in re.findall(r"(?i)https?://[^\s<>]+",text)]
    amounts = []
    for match in AMOUNT.finditer(text):
        try:
            amounts.append(minor(match[1] or match[2]))
        except ValueError:
            warnings.append("INVALID_AMOUNT")
    vpas = [v.rstrip(".") for v in re.findall(VPA,text)]
    words = text.split()
    data = dict(original_text=raw, normalized_text=text, length=len(text), words=words,
                scripts=scripts, mixed_script=len(scripts)>1,
                language_hint="mixed" if len(scripts)>1 else next(iter(scripts),"unknown"),
                urls=urls, url_count=len(urls), amounts=amounts, amount_count=len(amounts),
                identifiers=vpas, identifier_count=len(vpas),
                phones=re.findall(r"(?<!\d)[6-9]\d{9}(?!\d)",text),
                dates=re.findall(r"\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b",text),
                times=re.findall(r"\b\d{1,2}:\d\d(?:\s?[ap]m)?",text,re.I),
                references=re.findall(r"(?i)\b(?:utr|rrn|transaction (?:id|reference)|ref(?:erence)?)\s*[:#-]?\s*([a-z0-9][a-z0-9-]{2,63})",text))
    if urls:
        try:
            data.update(url(urls[0]))
        except ValueError:
            warnings.append("MALFORMED_URL")
    if len(set(amounts))==1:
        data.update(amount_minor_units=amounts[0],currency="INR")
    if len(set(vpas))==1:
        try:
            data.update(identifier(vpas[0]))
        except ValueError:
            warnings.append("INVALID_RECIPIENT")
    for name,pattern in PHRASES.items():
        spans = [f"{m.start()}-{m.end()}" for m in re.finditer(
            "|".join(r"\b"+p+r"\b" if p.isascii() else p for p in pattern.split("|")), text,re.I)
            if name != "urgency" or not re.search(r"(?i)\b(?:not|never|no)\s+$",text[:m.start()])]
        data[name+"_count"] = len(spans)
        data[name+"_spans"] = spans
    for field,label in {"organization":"organization|company|organisation","sender":"from|sender",
                        "claimed_recipient_name":"recipient|paid to|payee|bill to","merchant":"merchant",
                        "issuer":"issuer|issued by","invoice_number":"invoice(?: no| number)?",
                        "due_date":"due date","invoice_date":"invoice date","tax":"tax|gst",
                        "invoice_purpose":"purpose","instructions":"instructions|payment instructions",
                        "payment_app":"app|payment app","note":"note"}.items():
        m = re.search(r"(?im)^\s*(?:"+label+r")\s*[:#]\s*([^\n;]+)",raw)
        if m:
            data[field] = m[1].strip()
    return data


def document(data, text, context):
    statuses = [s.lower() for s in re.findall(r"(?i)\b(?:successful|success|failed|pending|completed)\b",text)]
    if data.get("claimed_payment_status"):
        statuses.append(data["claimed_payment_status"])
    statuses = ["success" if v in {"successful","completed"} else v for v in statuses]
    if len(set(statuses))==1:
        data["claimed_payment_status"] = statuses[0]
    refs = data.get("references",[])
    if len(set(refs))==1:
        data["transaction_reference"] = refs[0]
    recipient = data.get("claimed_recipient_name") or data.get("recipient_identifier")
    amounts = data.get("amounts",[])
    data.update(statuses=statuses, conflicting_status=len(set(statuses))>1,
                conflicting_amount=len(set(amounts))>1, duplicate_reference=len(refs)>len(set(refs)),
                timestamp_available=bool(data.get("dates") and data.get("times")),
                missing_reference=not (refs or data.get("masked_transaction_reference")),
                missing_amount=not (amounts or data.get("amount_minor_units")), missing_recipient=not recipient,
                missing_status=not statuses)
    if context.expected_amount_minor_units and data.get("amount_minor_units"):
        data["amount_mismatch"] = context.expected_amount_minor_units != data["amount_minor_units"]
    if context.expected_recipient and recipient:
        data["recipient_mismatch"] = context.expected_recipient.casefold()!=recipient.casefold()
    if re.search(r"(?i)\b(?:digitally signed|signature\s*[:=])",text):
        data["signature_marker"] = True
