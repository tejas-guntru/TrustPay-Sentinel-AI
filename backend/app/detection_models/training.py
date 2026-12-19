"""Reproducible synthetic baselines. Never import workbook fixtures here."""
from functools import lru_cache
import json
import random
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix, mean_absolute_error

# Last phrase in each group is reserved for evaluation before augmentation.
TEXT = {
    "message": {
        "SCAM": [
            "lottery winner claim your prize click for reward", "congratulations claim cashback win now",
            "bank will block account update kyc immediately", "kyc suspended account click link urgent",
            "approve collect for refund receive cash", "scan qr to receive money enter pin",
            "power disconnected tonight pay electricity officer", "service cutoff pay agent now",
            "unlock loan processing fee advance payment", "install remote app share screen for prize",
            "pin enter cheyandi ventane kyc", "mee refund kosam pin cheppandi",
            "రీఫండ్ పొందడానికి డబ్బు పంపండి వెంటనే", "కేవైసీ బ్లాక్ ఓటీపీ చెప్పండి",
            "रिफंड पाने के लिए तुरंत पैसे भेजें", "खाता बंद होगा ओटीपी बताओ",
            "jaldi kyc karo nahi to account band", "send money for refund right now",
            "approve refund request to unlock prize"],
        "LEGIT": [
            "birthday present enjoy your day", "my gift for your celebration", "thanks for payment",
            "sending dinner share to friend", "transferred monthly apartment rent",
            "weekly groceries paid", "urgent hospital admission deposit for family",
            "usual lunch split yesterday", "electricity bill paid receipt", "refund credited no action required",
            "please never share your pin", "అద్దె పంపాను ధన్యవాదాలు", "भोजन का भुगतान धन्यवाद",
            "thank you for the lunch share"]},
    "purpose": {
        "RENT":["apartment rent monthly","landlord house rent","flat lease deposit","residential rent"],
        "FOOD_GROCERY":["dinner food order","biryani restaurant meal","groceries vegetable basket","grocery order"],
        "UTILITY_BILL":["power utility invoice","electricity bill","water charges bill","electricity charges"],
        "P2P_SPLIT":["share with friends","cinema tickets split","lunch share split","tickets share"],
        "SERVICE_PAYMENT":["website design service","freelance advance","repair technician","design deposit"],
        "MEDICAL":["hospital admission","pharmacy medicines","clinic doctor treatment","medical pharmacy"]},
    "intent": {
        "SEND_MONEY":["paying friend","send transfer","sending advance","paying my cousin"],
        "RECEIVE_REFUND":["get refund","receive refund","refund coming","expecting refund"],
        "BILL_PAYMENT":["pay utility bill","electricity bill","settling invoice","gas bill"],
        "MERCHANT_PURCHASE":["qr shop purchase","buy groceries","merchant checkout","shop checkout"],
        "RECEIVE_PAYMENT":["buyer sending money","receiving payment","collect proceeds","receiving from buyer"],
        "ACCOUNT_VERIFICATION":["bank kyc","verify account","updating details","updating kyc"],
        "CLAIM_REWARD":["scratch card","claim prize","winning reward","collect prize"],
        "CONFUSED_OR_COERCED":["not sure","forced enter code","told to enter pin","confused not sure"],
        "RECURRING_PAYMENT":["monthly rent","monthly sip","recurring subscription","monthly plan"]}}


def fit_text(name, char_only=False):
    rows = TEXT[name]
    examples = [(prefix+phrase, label) for label, phrases in rows.items()
                for phrase in phrases[:-1] for prefix in ("","upi ","today ","transaction ")]
    test = [(phrases[-1], label) for label,phrases in rows.items()]
    union = [("char",TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),sublinear_tf=True))]
    if not char_only:
        union.append(("word",TfidfVectorizer(ngram_range=(1,2))))
    estimator = make_pipeline(FeatureUnion(union), LogisticRegression(
        C=6, max_iter=300, class_weight="balanced",random_state=42))
    return fit(estimator, examples, test)


def fit(estimator, train, test):
    x,y = zip(*train)
    estimator.fit(list(x),list(y))
    x,y = zip(*test)
    predicted = estimator.predict(list(x))
    metrics = dict(train=len(train),held_out=len(test))
    if isinstance(estimator,RandomForestRegressor):
        metrics["mae"] = round(mean_absolute_error(y,predicted),3)
    else:
        labels = list(estimator.classes_)
        p,r,f,_ = precision_recall_fscore_support(y,predicted,average="macro",zero_division=0)
        metrics.update(accuracy=round(accuracy_score(y,predicted),3),precision=round(p,3),
                       recall=round(r,3),f1=round(f,3),labels=labels,
                       matrix=confusion_matrix(y,predicted,labels=labels).tolist())
    return estimator,metrics


def structured(seed, n, sparse=False):
    rng = random.Random(seed)
    rows = {key:[] for key in ("relationship","identity","reputation","risk","fraud")}
    for _ in range(n):
        count=rng.randrange(12)
        successes=rng.randint(0,count)
        days=rng.choice([0,2,10,25,70,110,210,320])
        age=days+rng.randrange(150)
        relationship=("UNFAMILIAR" if not count or successes==0 else
                      "FAMILIAR" if days<=60 and (successes>=3 or days==0) else "PARTIALLY_FAMILIAR")
        rows["relationship"].append(([count,successes,days,age],relationship))
        similarity, overlap = rng.random(),rng.random()
        digits,mixed = rng.random()<.2,rng.random()<.1
        rows["identity"].append(([similarity,overlap,digits,mixed],
            "MATCH" if max(similarity,overlap)>.79 and not (digits or mixed) else "MISMATCH"))
        reports=rng.choice([0,0,0,1,2,3,5,8,16])
        volume=rng.choice([0,5,25,300,3000,15000])
        resolved=rng.randint(0,reports)
        velocity=rng.choice([1,6,15,80,180])
        age=rng.choice([0,5,90,800])
        ratio=reports/max(1,volume)
        active=reports-resolved
        label=("HIGH_RISK" if active>=4 or active and velocity>=80 else
               "SUSPICIOUS" if active>=2 or active and ratio>.1 else
               "UNKNOWN" if volume<8 else "MOSTLY_TRUSTED" if active else "TRUSTED")
        rows["reputation"].append(([reports,ratio,volume,age,resolved,velocity],label))
        # scam, contradiction, anomaly, unfamiliarity, mismatch, reputation, behaviour, QR, debit
        x=[rng.random() if rng.random()<.45 else rng.choice([None,None,0]) for i in range(9)]
        x[rng.randrange(9)]=rng.choice([0,1])
        if sparse:
            selected=rng.sample(range(9),rng.randint(1,3))
            x=[rng.choice([0,1,rng.random()]) if i in selected else None for i in range(9)]
        known=[v if v is not None else 0 for v in x]
        weights=[80,95,70,30,82,93,86,82,6]
        factors=[a*b for a,b in zip(known,weights)]
        severity=min(100,6+.85*max(factors)+.19*sum(factors))
        vector=signals(x)
        rows["risk"].append((vector,severity))
        rows["fraud"].append((vector,"FRAUD" if severity>=78 else "LEGIT" if severity<33 else "REVIEW"))
    return rows


def signals(x):
    return [v if v is not None else -1 for v in x]+[int(v is None) for v in x]


@lru_cache(maxsize=1)
def models():
    train,test=structured(42,900),structured(173,200)
    sparse=structured(111,1500,sparse=True)
    for key in ("risk","fraud"):
        train[key].extend(sparse[key])
    result={key:fit_text(key) for key in TEXT}
    result["multilingual"]=fit_text("message",True)
    for key in train:
        args=dict(n_estimators=40,max_depth=6,random_state=42,n_jobs=1)
        estimator=(RandomForestRegressor(**args) if key=="risk" else
                   RandomForestClassifier(**args,class_weight="balanced"))
        result[key]=fit(estimator,train[key],test[key])
    return result


def infer(key,x):
    model=models()[key][0]
    if key=="risk":
        return round(float(model.predict([x])[0])),None
    probs=model.predict_proba([x])[0]
    return str(model.classes_[np.argmax(probs)]),round(float(max(probs)),4)


if __name__=="__main__":
    print(json.dumps({k:v[1] for k,v in models().items()},indent=2))
