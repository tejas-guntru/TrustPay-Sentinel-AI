package com.trustpay.sentinel;

import android.app.Activity;
import com.google.gson.JsonObject;
import com.trustpay.sentinel.models.ReviewedInput;
import com.trustpay.sentinel.network.ApiClient;
import com.trustpay.sentinel.network.ApiConfig;
import com.trustpay.sentinel.network.ApiException;
import com.trustpay.sentinel.models.AnalysisRequest;
import java.math.BigDecimal;
import android.app.DatePickerDialog;
import android.app.TimePickerDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.widget.AdapterView;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.Spinner;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/** Native input screens. Analysis uses reviewed text. Complaint attachments remain metadata previews. */
final class InputForms {
    private final MainActivity a;
    private final Map<Integer,Attachment> pending = new HashMap<>();
    private int nextPicker=200;
    private static final int TEXT=InputType.TYPE_CLASS_TEXT;
    private static final int MULTI=TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE;
    private static final int DECIMAL=InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL;
    private static final int EMAIL=TEXT|InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS;
    private static final int PASSWORD=TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD;
    InputForms(MainActivity activity){a=activity;}

    private String value(EditText e){return e.getText().toString().trim();}
    private String selected(Spinner s){return String.valueOf(s.getSelectedItem());}
    private EditText field(LinearLayout c,String label,String hint,int type,int lines,int max){return a.field(c,label,hint,type,lines,max);}
    private EditText field(LinearLayout c,String label,String hint){return field(c,label,hint,TEXT,1,100);}
    private TextView error(LinearLayout c){TextView e=a.text("",13,MainActivity.RED,true);a.add(c,e,-2,8);return e;}
    private boolean require(EditText e,TextView error,String label){if(value(e).isEmpty()){error.setText(label+" is required.");e.requestFocus();return false;}return true;}
    private double amount(EditText e,boolean allowZero){try{String s=value(e);
        if(allowZero && s.matches("0{1,7}(?:\\.0{1,2})?"))return 0;
        return AnalysisRequest.minor(s)/100.0;}catch(Exception ex){return -1;}}
    private boolean upiValid(String s){return ReviewedInput.validId(s);}
    private void toast(String message){Toast.makeText(a,message,Toast.LENGTH_LONG).show();}
    private void noAutofill(LinearLayout c){if(Build.VERSION.SDK_INT>=26)c.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);}
    private CheckBox check(LinearLayout c,String label,boolean checked){CheckBox b=new CheckBox(a);b.setText(label);b.setTextColor(MainActivity.INK);b.setChecked(checked);a.add(c,b,-2,12);return b;}

    private static final class Attachment {
        final TextView status;
        final String[] mime;
        String name="";
        Attachment(TextView status,String[] mime){this.status=status;this.mime=mime;}
    }
    private Attachment attachment(LinearLayout c,String name,String[] mime){
        a.label(c,name);TextView state=a.text("No file selected",12,MainActivity.MUTED,false);a.add(c,state,-2,4);
        Attachment file=new Attachment(state,mime);
        a.action(c,"Choose file",false,()->{
            Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType(mime.length==1?mime[0]:"*/*");intent.putExtra(Intent.EXTRA_MIME_TYPES,mime);
            int code=nextPicker++;pending.put(code,file);
            try{a.startActivityForResult(intent,code);}catch(Exception ex){pending.remove(code);toast("No file picker is available on this device.");}
        });
        return file;
    }
    void onActivityResult(int code,int result,Intent data){
        Attachment chosen=pending.remove(code);if(chosen==null||result!=Activity.RESULT_OK||data==null||data.getData()==null)return;
        Uri uri=data.getData();String name="Selected document";
        try{
            String type=a.getContentResolver().getType(uri);boolean supported=false;for(String m:chosen.mime)if(m.equalsIgnoreCase(type))supported=true;
            if(type!=null&&!supported){toast("Unsupported file type. Choose a listed image or PDF.");return;}
            try(Cursor cursor=a.getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){if(cursor!=null&&cursor.moveToFirst()&&!cursor.isNull(0))name=cursor.getString(0);}
            if(name.length()>100)name=name.substring(0,100)+"…";
            chosen.name=name;chosen.status.setText("Selected: "+name+" (preview only)");
        }catch(Exception ex){toast("Could not read the file selection.");}
    }
    private String[] images(){return new String[]{"image/png","image/jpeg"};}
    private String[] pdf(){return new String[]{"application/pdf"};}
    private String[] evidence(){return new String[]{"image/png","image/jpeg","application/pdf"};}

    void analyze(boolean sample){
        LinearLayout c=a.card(a.body);noAutofill(c);a.title(c,"Payment review");Spinner analysisLanguage=a.spinner(c,"Input language",new String[]{"English","తెలుగు","हिन्दी"},a.prefs.getInt("analysis_language",0));a.paragraph(c,"Analysis supports English, Telugu and Hindi only.");
        a.paragraph(c,"No transfers. Use sample details only.");
        a.action(c,"Input options",false,()->a.show("Review input"));
        EditText upi=field(c,"Recipient UPI ID *","example@demo",EMAIL,1,100);
        EditText amt=field(c,"Requested amount (₹) *","0.00",DECIMAL,1,12);
        EditText note=field(c,"Payment note (optional)","Optional",MULTI,2,500);
        Spinner intent=a.spinner(c,"What are you trying to do? *",new String[]{"Select intention","Sending money","Receiving money","Receiving a refund","Paying a merchant","Paying an institution","Verifying a payment request","Unsure"},0);
        Spinner source=a.spinner(c,"Where did you receive the request? *",new String[]{"Select source","WhatsApp","SMS","Phone call","Email","QR code","UPI app (manual entry)","In person","Other","Direct payment","Website","Unknown"},11);
        EditText context=field(c,"Additional context","Optional",MULTI,3,500);
        EditText claimed=field(c,"Claimed recipient name","Optional");
        Spinner action=a.spinner(c,"Requested action",new String[]{"unknown","send","receive","approve_collect","scan_qr","open_link"},0);
        Spinner purpose=a.spinner(c,"Declared purpose",ReviewScreen.PURPOSES,0);
        Spinner familiarity=a.spinner(c,"Declared familiarity",new String[]{"unknown","known","previously_paid","first_time"},0);
        EditText purposeText=field(c,"Custom purpose","Optional");
        EditText reference=field(c,"Reference","Optional");
        TextView review=a.text("",14,MainActivity.INK,true);
        a.add(c,review,-2,10);
        Runnable update=()->review.setText(a.tr("Review")+" • "+ReviewedInput.mask(value(upi))+" • "+value(claimed)+" • ₹"+value(amt)
            +"\n"+a.tr(selected(intent))+" / "+a.tr(selected(action))+" / "+a.tr(selected(purpose))+" / "+a.tr(selected(source)));review.setTag(update);
        for(EditText edit:new EditText[]{upi,amt,claimed})edit.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){update.run();}
            public void afterTextChanged(android.text.Editable s){}
        });
        for(Spinner spinner:new Spinner[]{intent,action,purpose,source})spinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onItemSelected(AdapterView<?> p,View v,int i,long l){update.run();}
            public void onNothingSelected(AdapterView<?> p){}
        });
        Runnable fill=()->{upi.setText("refund-demo@upi");amt.setText("15000");note.setText("Urgent: Send payment to receive your refund. Do not tell anyone.");action.setSelection(1);purpose.setSelection(4);intent.setSelection(3);source.setSelection(3);context.setText("Fictional caller said a refund would be released after I send a processing fee.");claimed.setText("Fictional bank representative");};
        if(sample)fill.run();a.action(c,"Try a sample scam",false,fill);
        TextView error=error(c);Button submit=a.button("Analyze request  →",true,()->{});a.add(c,submit,50,0);
        Button local=a.button("Use on-device rules",false,()->{});
        Button cancel=a.button("Cancel request",false,a.calls::cancel);
        a.add(c,local,50,0);
        a.add(c,cancel,50,0);
        cancel.setVisibility(View.GONE);
        local.setVisibility(View.GONE);
        a.paragraph(c,a.backendMode||a.lab.active()
            ? "Server receives reviewed text and context. Images stay on your device."
            : "On-device rule-based analysis active.");
        View.OnClickListener analyze = v -> {
            if (!submit.isEnabled()) return;
            local.setVisibility(View.GONE);
            boolean remote=(a.backendMode || a.lab.active()) && v!=local;
            String id=value(upi), message=value(note), description=value(context);
            if(LocaleManager.unsupported(message+description+value(purposeText))){a.locale.bind(error,"Switch to English, Telugu or Hindi for analysis.");return;}
            if (!ReviewedInput.validId(id) || !id.equals(upi.getText().toString())) {a.locale.bind(error,"Use fictional IDs only.");return;}
            try {AnalysisRequest.minor(value(amt));}
            catch(IllegalArgumentException e) {
                a.locale.bind(error,"Enter a valid amount.");return;
            }
            if(AnalysisRequest.sensitive(value(claimed))||AnalysisRequest.sensitive(value(reference))){
                a.locale.bind(error,"Remove private codes.");return;
            }
            int position=intent.getSelectedItemPosition(),sourceIndex=source.getSelectedItemPosition();
            if(position==0||sourceIndex==0){a.locale.bind(error,"Review your input.");return;}
            String direction=new String[]{"","send","receive","receive","pay","pay","verify","unsure"}[position];
            String[] sources={"","messaging_app","sms","phone_call","email","qr","payment_app","in_person","other","direct","website","unknown"};
            long paise=AnalysisRequest.minor(value(amt));
            JsonObject payload=new JsonObject(), ctx=new JsonObject(), request;
            payload.addProperty("upi_id",id);
            payload.addProperty("amount_minor_units",paise);
            payload.addProperty("currency","INR");
            payload.addProperty("intent",direction);
            if(!message.isEmpty())payload.addProperty("note",message);
            if(!value(claimed).isEmpty())payload.addProperty("claimed_recipient_name",value(claimed));
            if(!value(reference).isEmpty())payload.addProperty("transaction_reference",value(reference));
            if(!description.isEmpty())ctx.addProperty("details",description);
            if(!value(purposeText).isEmpty())ctx.addProperty("purpose_description",value(purposeText));
            ctx.addProperty("payment_purpose",selected(purpose));
            ctx.addProperty("requested_action",selected(action));
            ctx.addProperty("familiarity",selected(familiarity));
            try {
                request=ReviewedInput.create("manual_payment",sources[sourceIndex],a.langCodes[analysisLanguage.getSelectedItemPosition()],BuildConfig.VERSION_NAME,ctx,payload);
            } catch(IllegalArgumentException e) {
                a.locale.bind(error,"Remove private codes.");return;
            }
            String intentLabel=selected(intent),sourceLabel=selected(source);
            boolean claimedIdentityEntered=!value(claimed).isEmpty();
            ApiClient client;
            try {client=remote?new ApiClient(endpoint(),BuildConfig.DEBUG):null;}
            catch(IllegalArgumentException e) {
                a.locale.bind(error,"Configure a valid backend in Settings.");local.setVisibility(View.VISIBLE);return;
            }
            if(remote && a.lab.active()){a.lab.review(request);return;}
            boolean offline=remote && offline();
            if(offline && !endpoint().startsWith("http://127.0.0.1:")) {
                a.locale.bind(error,"Offline. Connect to a network or choose on-device rules.");
                local.setVisibility(View.VISIBLE);return;
            }
            submit.setEnabled(false);
            a.locale.bind(submit,"Checking payment details...");
            cancel.setVisibility(View.VISIBLE);
            error.setText("");
            ((InputMethodManager)a.getSystemService(Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(submit.getWindowToken(),0);
            a.calls.run(client,()->{
                JSONObject r=remote ? client.submit(request) :
                    RiskEngine.analyze(ReviewedInput.mask(id),BigDecimal.valueOf(paise,2),message,direction,description,ctx.get("payment_purpose").getAsString(),ctx.get("requested_action").getAsString());
                r.put("amount_minor_units",paise).put("intent_choice",intentLabel)
                    .put("request_source",sourceLabel).put("claimed_identity_supplied",claimedIdentityEntered)
                    .put("supporting_files_selected",0);
                r.put("observed_at",new SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.ROOT).format(Calendar.getInstance().getTime()));
                return r;
            },r->{
                if(r.has("review")){a.modelReview(r);return;}
                a.latest=r;
                a.save(r);
                a.show("Risk assessment");
            },failure->{
                error.setText(remote?failure.display():"Unable to complete local analysis.");
                if(remote && failure.fallback) local.setVisibility(View.VISIBLE);
                submit.setText(failure.retryable?"Retry analysis":"Analyze request");
            },()->{
                submit.setEnabled(true);
                a.locale.bind(submit,"Analyze request");
                cancel.setVisibility(View.GONE);
            });
        };
        local.setOnClickListener(analyze);
        submit.setOnClickListener(analyze);
        a.notice(a.body,"Never enter OTPs, UPI PINs, real banking passwords or private account information.",MainActivity.AMBER,0xfffff3d7);
    }
    void reports(){
        a.draft="";
        LinearLayout c=a.card(a.body);noAutofill(c);a.title(c,"Report suspicious activity");
        a.paragraph(c,"Prepare a fictional complaint draft. No real report submission or case creation is connected.");
        ArrayList<JSONObject> records=new ArrayList<>();ArrayList<String> labels=new ArrayList<>();labels.add("Select related analysis");
        int defaultSelection=0;
        for(int i=0;i<a.history.length();i++){JSONObject r=a.history.optJSONObject(i);if(r==null)continue;records.add(r);labels.add(r.optString("request_id")+" · "+r.optString("upi_id"));if(a.latest!=null&&r.optString("request_id").equals(a.latest.optString("request_id")))defaultSelection=records.size();}
        Spinner related=a.spinner(c,"Related request ID *",labels.toArray(new String[0]),defaultSelection);
        if(records.isEmpty())a.action(c,"Analyze a fictional request first",false,()->a.show("Analyze"));
        Spinner category=a.spinner(c,"Complaint category *",new String[]{"Select category","Fake refund","Merchant payment fraud","Malicious QR code","Impersonation","Fake job offer","Fraudulent fee request","Investment scam","Other suspicious activity"},0);
        EditText details=field(c,"Incident description *","Describe the fictional incident",MULTI,4,1500);
        Calendar incident=Calendar.getInstance();TextView date=a.text(formatDate(incident),15,MainActivity.INK,true);a.label(c,"Incident date and time *");a.add(c,date,-2,10);
        a.action(c,"Choose incident date & time",false,()->new DatePickerDialog(a,(view,year,month,day)->{incident.set(Calendar.YEAR,year);incident.set(Calendar.MONTH,month);incident.set(Calendar.DAY_OF_MONTH,day);new TimePickerDialog(a,(v,h,m)->{incident.set(Calendar.HOUR_OF_DAY,h);incident.set(Calendar.MINUTE,m);date.setText(formatDate(incident));},incident.get(Calendar.HOUR_OF_DAY),incident.get(Calendar.MINUTE),true).show();},incident.get(Calendar.YEAR),incident.get(Calendar.MONTH),incident.get(Calendar.DAY_OF_MONTH)).show());
        EditText upi=field(c,"Suspicious fictional UPI ID *","example@demo",EMAIL,1,100);EditText requested=field(c,"Amount requested (₹) *","0.00",DECIMAL,1,12);
        related.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onNothingSelected(AdapterView<?> parent){}public void onItemSelected(AdapterView<?> p,View v,int pos,long id){if(pos>0&&pos<=records.size()){JSONObject selected=records.get(pos-1);upi.setText(selected.optString("upi_id"));requested.setText(String.valueOf(selected.optDouble("amount",0)));}}});
        if(defaultSelection>0){JSONObject r=records.get(defaultSelection-1);upi.setText(r.optString("upi_id"));requested.setText(String.valueOf(r.optDouble("amount",0)));}
        CheckBox paid=check(c,"A simulated payment occurred",false);
        EditText lost=field(c,"Actual simulated amount lost (₹)","0.00",DECIMAL,1,12);EditText txn=field(c,"Fictional transaction reference (if payment occurred)","DEMO-TXT-123");
        lost.setEnabled(false);txn.setEnabled(false);paid.setOnCheckedChangeListener((b,checked)->{lost.setEnabled(checked);txn.setEnabled(checked);if(!checked){lost.setText("");txn.setText("");}});
        EditText phone=field(c,"Suspected fictional phone number (optional)","Demo number only",InputType.TYPE_CLASS_PHONE,1,20);
        EditText message=field(c,"Suspicious message (optional)","Fictional message",MULTI,3,500);
        Attachment image=attachment(c,"Supporting screenshot (optional)",images());Attachment doc=attachment(c,"Supporting PDF (optional)",pdf());
        CheckBox consent=check(c,"I consent to preparing this fictional complaint draft.",false);
        TextView error=error(c);TextView preview=a.text("No draft generated. Complete the form above.",13,MainActivity.INK,false);a.pad(preview,12);preview.setBackground(a.box(0xfff1f5f7,10,MainActivity.BORDER));
        a.action(c,"Generate local complaint draft",true,()->{
            if(related.getSelectedItemPosition()==0){a.locale.bind(error,"Select a related synthetic analysis.");return;}
            if(category.getSelectedItemPosition()==0){a.locale.bind(error,"Choose a complaint category.");return;}
            if(!require(details,error,"Incident description"))return;
            if(!upiValid(value(upi))||amount(requested,false)<0){a.locale.bind(error,"Enter a valid fictional UPI ID and requested amount.");return;}
            if(paid.isChecked()&&(amount(lost,true)<0||!require(txn,error,"Fictional transaction reference"))){a.locale.bind(error,"Enter the simulated amount lost and transaction reference.");return;}
            if(!consent.isChecked()){a.locale.bind(error,"Consent is required to prepare the draft.");return;}
            JSONObject r=records.get(related.getSelectedItemPosition()-1);
            a.draft="SYNTHETIC INCIDENT — DO NOT SUBMIT\nRequest: "+r.optString("request_id")+"\nCategory: "+selected(category)+"\nIncident: "+value(details)+"\nDate/time: "+formatDate(incident)+"\nUPI: "+value(upi)+"\nRequested: "+a.money(amount(requested,false))+"\nSimulated loss: "+(paid.isChecked()?a.money(amount(lost,true)):"No simulated payment")+"\nTransaction reference: "+value(txn)+"\nClaimed phone: "+value(phone)+"\nMessage: "+value(message)+"\nScreenshot selected: "+(image.name.isEmpty()?"No":"Yes (not analyzed)")+"\nPDF selected: "+(doc.name.isEmpty()?"No":"Yes (not analyzed)")+"\nDemo score: "+r.optInt("risk_score")+"/100\nReasons: "+r.optJSONArray("reasons");
            preview.setText(a.draft);error.setText("");toast("Local fictional draft generated.");
        });
        a.add(c,preview,-2,10);a.action(c,"Copy generated complaint draft",false,()->{if(a.draft.isEmpty()){toast("Generate a complaint draft first.");return;}ClipboardManager clipboard=(ClipboardManager)a.getSystemService(Context.CLIPBOARD_SERVICE);clipboard.setPrimaryClip(ClipData.newPlainText("Synthetic complaint",a.draft));toast("Local draft copied; do not submit it to any authority.");});
        a.placeholderPage("R3 evidence and reporting engine","These fields are prepared for future backend integration.","Evidence PDF and SHA-256 manifest","Case ID and investigator assignment","Community report moderation","Authorized reporting guidance and appeal resolution");
    }
    private String formatDate(Calendar c){return new SimpleDateFormat("dd MMM yyyy, HH:mm",Locale.getDefault()).format(c.getTime());}

    void journeyInputs(){
        LinearLayout c=a.card(a.body);a.title(c,"R2 automatic input preview");
        a.paragraph(c,"R2 receives the authorized synthetic request history rather than asking users to re-enter inputs. The following are local observations, not computed graph links.");
        if(a.history.length()==0){a.notice(c,"No local observations yet. Analyze a fictional request first.",MainActivity.MUTED,0xffe9eff3);a.action(c,"Analyze a request",false,()->a.show("Analyze"));}
        else for(int i=0;i<Math.min(a.history.length(),5);i++){JSONObject r=a.history.optJSONObject(i);if(r==null)continue;a.notice(c,r.optString("request_id")+" · "+r.optString("upi_id")+"\n"+a.money(r.optDouble("amount"))+" · "+r.optString("intent_choice","Intent not available")+"\n"+r.optString("observed_at","Earlier observation")+" · "+r.optString("request_source","Source not available"),MainActivity.INK,0xfff1f5f7);}
        a.paragraph(c,"Pending automated fields: synthetic device ID, verified community reports, relationship edges, historical claims, risk corroboration, and held-out labels for evaluation. Ground-truth labels must never be detection features.");
    }

    void login(boolean register){
        LinearLayout c=a.card(a.body);noAutofill(c);a.pill(c,"UI PREVIEW — NO AUTHENTICATION",MainActivity.MUTED,0xffe9eff3);a.title(c,register?"Create a demo account":"Demo account sign-in");a.paragraph(c,"Do not enter real credentials. These inputs are validated locally, then discarded.");
        EditText name=register?field(c,"Full name *","Demo User"):null;EditText email=field(c,"Email address *","user@example.test",EMAIL,1,120);EditText pass=field(c,"Demo password *","Fictional password",PASSWORD,1,128);EditText confirm=register?field(c,"Confirm demo password *","Re-enter fictional password",PASSWORD,1,128):null;
        TextView error=error(c);a.action(c,register?"Validate registration preview":"Validate sign-in preview",true,()->{
            if(register&&!require(name,error,"Full name"))return;
            if(!android.util.Patterns.EMAIL_ADDRESS.matcher(value(email)).matches()){a.locale.bind(error,"Enter a valid fictional email address.");return;}
            if(value(pass).length()<8){a.locale.bind(error,"Use a fictional password with at least 8 characters.");return;}
            if(register&&!value(pass).equals(value(confirm))){a.locale.bind(error,"Passwords do not match.");return;}
            pass.setText("");if(confirm!=null)confirm.setText("");error.setText("");toast("Input validation passed. No account created and no credentials sent or saved.");
        });
        a.action(c,register?"Switch to sign-in":"Create a demo account",false,()->{a.body.removeAllViews();a.add(a.body,a.text("Login / registration",25,MainActivity.INK,true),-2,16);login(!register);});
        a.placeholderPage("Server authentication","Public registration will create User accounts only.","JWT sign-in / expiry","bcrypt password hashing","Server-enforced roles and ownership","Rate limiting and audit logging");
    }

    void investigator(){
        LinearLayout c=a.card(a.body);a.pill(c,"INVESTIGATOR UI PREVIEW",MainActivity.MUTED,0xffe9eff3);a.title(c,"Case review inputs");a.paragraph(c,"A preview role does not grant access to any real cases.");
        EditText id=field(c,"Fictional case ID *","CASE-DEMO-001");EditText notes=field(c,"Investigation notes *","Fictional review notes",MULTI,4,1000);
        Spinner verification=a.spinner(c,"Evidence verification",new String[]{"Pending","Insufficient evidence","Review complete (demo)"},0);
        Spinner classification=a.spinner(c,"Case classification",new String[]{"Unreviewed","Suspicious","Benign","Inconclusive"},0);
        Spinner decision=a.spinner(c,"Review decision",new String[]{"Pending","Approve demo report","Reject demo report","Request more information"},0);
        EditText resolution=field(c,"Appeal resolution (optional)","Describe demo resolution",MULTI,2,500);TextView error=error(c);
        a.action(c,"Validate review preview",true,()->{if(!require(id,error,"Case ID")||!require(notes,error,"Investigation notes"))return;error.setText("");a.notice(c,"Review preview: "+selected(verification)+" / "+selected(classification)+" / "+selected(decision)+". No case or audit record was changed.",MainActivity.TEAL,0xffe0f4ef);});
        a.placeholderPage("Investigator backend","Server-side permissions and assigned cases remain pending.","Assigned case list","Protected evidence files","Review persistence","Audit trail and appeal decisions");
    }

    void admin(){
        LinearLayout c=a.card(a.body);a.pill(c,"ADMIN UI PREVIEW",MainActivity.MUTED,0xffe9eff3);a.title(c,"Account and case controls");a.paragraph(c,"This does not create accounts, grant privileges or change real user roles.");
        EditText account=field(c,"Fictional user ID *","USER-DEMO-001");Spinner role=a.spinner(c,"Proposed assigned role",new String[]{"User","Investigator","Admin"},0);
        Spinner status=a.spinner(c,"Account status",new String[]{"Active","Disabled"},0);EditText assigned=field(c,"Case assignment (optional)","CASE-DEMO-001");EditText permissions=field(c,"Permission change reason", "Reason for preview change",MULTI,2,500);
        Spinner audit=a.spinner(c,"Audit filter",new String[]{"All events","Authentication","Access denied","Case decisions","Role changes"},0);TextView error=error(c);
        a.action(c,"Validate administrative preview",true,()->{if(!require(account,error,"User ID"))return;error.setText("");a.notice(c,"Preview: "+selected(role)+" / "+selected(status)+" / audit: "+selected(audit)+". No actual permission change or audit query occurred.",MainActivity.TEAL,0xffe0f4ef);});
        a.placeholderPage("R4 protected controls","All administrative operations must be enforced by the server.","RBAC and ownership checks","Protected audit records","Case authorization","Rate limiting and token validation");
    }

    String endpoint(){
        if(!BuildConfig.DEBUG)return BuildConfig.BACKEND_URL;
        String host=a.prefs.getString("api_host","10.0.2.2");
        return a.prefs.getString("api_origin","http://"+host+":8000");
    }

    private boolean offline(){
        android.net.ConnectivityManager manager=a.getSystemService(android.net.ConnectivityManager.class);
        return manager!=null && manager.getActiveNetwork()==null;
    }

    void settings(){
        LinearLayout c=a.card(a.body);
        a.action(c,"Display language",false,a.locale::choose);
        Switch simple=new Switch(a);a.locale.bind(simple,"Simple mode");simple.setChecked(a.simple);simple.setTextColor(MainActivity.INK);a.add(c,simple,52,8);
        simple.setOnCheckedChangeListener((v,enabled)->{a.simple=enabled;a.prefs.edit().putBoolean("simple",enabled).apply();a.show("Settings");});
        Switch voice=new Switch(a);a.locale.bind(voice,"Enable voice warnings");voice.setTextColor(MainActivity.INK);voice.setChecked(a.voiceEnabled);a.add(c,voice,-2,12);
        a.label(c,"Speech speed");TextView speedLabel=a.text(String.format(Locale.ROOT,"%.1fx",a.speechRate),14,MainActivity.INK,true);a.add(c,speedLabel,-2,5);SeekBar speed=new SeekBar(a);speed.setMax(10);speed.setProgress(Math.round((a.speechRate-.5f)*10));a.add(c,speed,43,12);speed.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar b){}public void onStopTrackingTouch(SeekBar b){}public void onProgressChanged(SeekBar b,int p,boolean u){speedLabel.setText(String.format(Locale.ROOT,"%.1fx",.5f+p/10f));}});
        Spinner scale=a.spinner(c,"Text size",new String[]{"Standard","Large","Extra large"},a.textScale>=1.25f?2:a.textScale>=1.1f?1:0);
        a.action(c,"Save",true,()->{a.voiceEnabled=voice.isChecked();a.speechRate=.5f+speed.getProgress()/10f;a.textScale=new float[]{1f,1.15f,1.3f}[scale.getSelectedItemPosition()];a.prefs.edit().putString("language",a.lang).putBoolean("voice",a.voiceEnabled).putFloat("speechRate",a.speechRate).putFloat("textScale",a.textScale).apply();a.show("Settings");});
        a.notice(c,Studio.SAFETY,MainActivity.TEAL,Studio.LILAC);a.action(c,"Read warning aloud",false,a::speak);
        LinearLayout api=a.card(a.body);
        a.title(api,"Backend connection");
        Switch toggle=new Switch(a);
        a.locale.bind(toggle,"Use backend for analysis requests");
        toggle.setTextColor(MainActivity.INK);
        toggle.setChecked(a.backendMode);
        a.add(api,toggle,-2,12);
        EditText address=BuildConfig.DEBUG ? field(api,"Development URL","http://10.0.2.2:8000",TEXT,1,255) : null;
        if(address!=null) {
            address.setText(endpoint());
            a.paragraph(api,"10.0.2.2:8000  ·  USB 127.0.0.1:8000");
        }
        TextView status=error(api);
        a.locale.bind(status,a.backendMode?"Test connection":"On-device rule-based analysis");
        a.action(api,"Save API mode",true,()->{
            a.calls.cancel();
            try {
                if(toggle.isChecked() || (address!=null && !value(address).isEmpty())) {
                    String url=ApiConfig.origin(address==null?endpoint():value(address),BuildConfig.DEBUG);
                    if(BuildConfig.DEBUG) a.prefs.edit().putString("api_origin",url).apply();
                }
                a.backendMode=toggle.isChecked();
                a.prefs.edit().putBoolean("backend",a.backendMode).apply();
                status.setText(a.backendMode?"Saved. Test the connection.":"Local rule-based analysis active.");
            } catch(IllegalArgumentException e) {a.locale.bind(status,"Enter an HTTPS origin or a private debug HTTP address.");}
        });
        Button test=a.button("Test connection",false,()->{});
        a.add(api,test,50,0);
        Button stop=a.button("Cancel check",false,a.calls::cancel);
        a.add(api,stop,50,0);
        stop.setVisibility(View.GONE);
        test.setOnClickListener(v->{
            ApiClient client;
            try {client=new ApiClient(address==null?endpoint():value(address),BuildConfig.DEBUG);}
            catch(IllegalArgumentException e){a.locale.bind(status,"Invalid or missing backend URL.");return;}
            test.setEnabled(false);
            if(address!=null)address.setEnabled(false);
            stop.setVisibility(View.VISIBLE);
            a.locale.bind(status,"Checking backend and database...");
            a.calls.run(client,client::check,status::setText,failure->status.setText(failure.getMessage()),()->{
                test.setEnabled(true);
                if(address!=null)address.setEnabled(true);
                stop.setVisibility(View.GONE);
                a.locale.bind(status,"Connection not checked.");
            });
        });
        a.action(a.body,"Clear synthetic history",false,()->new android.app.AlertDialog.Builder(a).setTitle(a.tr("Clear synthetic history")+"?").setNegativeButton(a.tr("Cancel"),null).setPositiveButton(a.tr("Clear"),(d,w)->{a.history=new JSONArray();a.latest=null;a.draft="";a.prefs.edit().remove("history").apply();a.show("Home");}).show());
    }

    void proof(){a.review.open("invoice","");}
    void appeal(){LinearLayout c=a.card(a.body);a.pill(c,"TRUST RECOVERY — PLACEHOLDER",MainActivity.MUTED,0xffe9eff3);a.title(c,"Dispute a demo case");EditText id=field(c,"Fictional case ID *","CASE-DEMO-001");EditText reason=field(c,"Appeal reason *","Explain the disputed flag",MULTI,4,1000);attachment(c,"Supporting document (optional)",evidence());TextView error=error(c);a.action(c,"Validate appeal input preview",true,()->{if(!require(id,error,"Case ID")||!require(reason,error,"Appeal reason"))return;error.setText("");toast("Appeal form validated. No case was created or submitted.");});}
    void developer(){LinearLayout c=a.card(a.body);a.pill(c,"DEVELOPER ONLY — TEST CONFIGURATION",MainActivity.MUTED,0xffe9eff3);a.title(c,"Performance and evaluation inputs");a.paragraph(c,"Configuration preview only. No load or security test runs from the mobile app.");Spinner users=a.spinner(c,"Concurrent test users",new String[]{"1","10","25","50"},0);Spinner seconds=a.spinner(c,"Test duration",new String[]{"1 minute","3 minutes","5 minutes"},0);Spinner dataset=a.spinner(c,"Historical dataset size",new String[]{"100 records","1,000 records","10,000 records"},0);Spinner payload=a.spinner(c,"Synthetic request payloads",new String[]{"Valid requests","Invalid requests","Mixed valid / invalid"},2);Spinner width=a.spinner(c,"Layout test width metadata",new String[]{"360px","768px","1440px"},0);EditText target=field(c,"Response target (seconds)","2",DECIMAL,1,6);target.setText("2");a.action(c,"Preview test configuration",false,()->a.notice(c,"Config: "+selected(users)+" users · "+selected(seconds)+" · "+selected(dataset)+" · "+selected(payload)+" · "+selected(width)+" · "+value(target)+" seconds. No test executed.",MainActivity.TEAL,0xffe0f4ef));a.placeholderPage("Evaluation and security test inputs","Use synthetic fixtures and authorized local test accounts in the developer environment.","50 scam + 50 normal independent journeys","Invalid/expired/modified token, unauthorized resource","Negative amount, invalid schema, excessive requests","Coverage, integration tests, latency and accessibility reports");}
}
