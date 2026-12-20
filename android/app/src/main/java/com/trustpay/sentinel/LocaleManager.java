package com.trustpay.sentinel;

import android.app.AlertDialog;
import android.content.res.*;
import android.view.*;
import android.widget.*;
import java.util.*;

/** Rebind labels in place. Never rebuild or translate editable values. */
final class LocaleManager {
    final MainActivity a;
    final Map<String,Integer> ids=new HashMap<>();
    final WeakHashMap<TextView,String> labels=new WeakHashMap<>();
    final WeakHashMap<TextView,String> hints=new WeakHashMap<>();
    final WeakHashMap<TextView,String> previous=new WeakHashMap<>();
    Resources res;
    LocaleManager(MainActivity a){
        this.a=a;
        ids.put(key("Replay onboarding"),R.string.guide_replay);
        Resources en=resources("en");
        for(int id:Labels.IDS)ids.put(key(en.getString(id)),id);
        alias("intent contradiction","Receive request requires debit");
        alias("incompatible payment direction","Receive request requires debit");
        alias("refund followed by outgoing demand","Receive request requires debit");
        alias("suspicious language","Scam language");
        alias("scam message","Message");
        alias("unusual amount","Amount anomaly");
        alias("credential disclosure requested","Credential mention");
        alias("QR code","Scan QR");
        alias("Scan QR","Scan QR");
        alias("Sign in again.","Login required");
        alias("No request history yet","No checks yet");
        alias("Analyze a request","Check a payment");
        alias("Save API mode","Save");
        alias("Local rule-based analysis active.","On-device rule-based analysis");
        alias("On-device rule-based analysis active.","On-device rule-based analysis");
        alias("Open link","Website URL");
        alias("Model review","Review");
        alias("Prototype signals","Signals");
        alias("Review another input","Choose an input");
        alias("Merchant identity mismatch","Recipient mismatch");
        alias("Recipient identity mismatch","Recipient mismatch");
        alias("URL indicators","Website URL");
        alias("Suspicious urgency","Urgency");
        alias("Secrecy request","Secrecy");
        alias("Credential request","Credential mention");
        alias("payment intent contradiction","Contradiction");
        alias("suspicious QR content","QR threat");
        alias("QR mismatch","QR threat");
        alias("receipt inconsistent","Inconsistent receipt");
        alias("amount differs","Amount anomaly");
        alias("provisional contribution","Risk index");
        alias("provisional risk","Risk index");
        alias("send money","Sending money");
        alias("receive refund","Receiving a refund");
        alias("receive payment","Receiving money");
        alias("unknown recipient","Unfamiliar");
        alias("manual payment","Payment review");
        alias("transcript","Voice transcript");
        alias("verification requested","Review");
        alias("messaging app","Message");
        alias("direct payment","Sending money");
        alias("website","Website URL");
        alias("QR image","Scan QR");
        alias("QR review","QR threat");
        alias("refund mismatch","Receive request requires debit");
        alias("note: verify independently","Verify independently");
        alias("could not display this result.","Request unavailable");
        alias("Start the backend and connect using adb reverse.","Connect the local server with adb reverse.");
        alias("Ready to retry.","Retry or enter manually.");
        alias("Request processed.","Saved");
        alias("Edited • review before sending.","Review your input.");
        alias("Transcribing…","Processing…");
        alias("Reading locally…","Processing…");
        alias("No recognition service. Type the transcript instead.","Speech unavailable. Type instead.");
        alias("Speech unavailable. Retry or type.","Speech unavailable. Type instead.");
        alias("Potential private information. Remove codes and type only safe details.","Remove private codes.");
        alias("No readable text. Retry or enter manually.","Retry or enter manually.");
        alias("Cancelled or unavailable. Retry or type.","Retry or enter manually.");
        alias("Picker unavailable. Enter manually.","Retry or enter manually.");
        alias("Check input format, amount, backend address and length. Remove private codes.","Remove private codes.");
        alias("Offline. Connect to a network or choose on-device rules.","Offline. Choose on-device rules.");
        alias("Connection not checked.","Test connection");
        alias("Saved. Test the connection.","Saved");
        alias("Checking backend and database...","Checking connection");
        alias("Checking payment details...","Processing…");
        alias("Retry analysis","Analyze");
        alias("Analyze request","Analyze request →");
        res=resources(a.lang);
    }
    void alias(String key,String label){ids.put(key(key),ids.get(key(label)));}
    Resources resources(String code){
        Configuration c=new Configuration(a.getResources().getConfiguration());
        c.setLocale(new Locale(code,"IN"));
        return a.createConfigurationContext(c).getResources();
    }
    String key(String value){return value.trim().replace('_',' ').replaceAll("\\s+"," ").toLowerCase(Locale.ROOT);}
    static boolean unsupported(String text){
        return text.matches("(?s).*[\\u0b80-\\u0bff\\u0c80-\\u0cff].*");
    }
    String tr(String value){
        Integer id=ids.get(key(value));
        return id==null?value:res.getString(id);
    }
    void bind(TextView v,String s){
        if(ids.containsKey(key(s))){labels.put(v,s);previous.put(v,tr(s));}
        else {labels.remove(v);previous.remove(v);}
        v.setText(tr(s));
    }
    void hint(TextView v,String s){hints.put(v,s);v.setHint(tr(s));}
    void choose(){
        new AlertDialog.Builder(a).setTitle(tr("Display language")).setSingleChoiceItems(a.languages,a.languageIndex(),
          (dialog,i)->{dialog.dismiss();select(i);}).show();
    }
    void select(int i){
        if(a.tts!=null)a.tts.stop();
        a.lang=a.langCodes[i];
        a.prefs.edit().putString("language",a.lang).apply();
        res=resources(a.lang);
        refresh(a.root);
    }
    void refresh(View v){
        if("original".equals(v.getTag()))return;
        if(v instanceof Spinner){
            Spinner s=(Spinner)v;
            if(s.getAdapter() instanceof ArrayAdapter)((ArrayAdapter<?>)s.getAdapter()).notifyDataSetChanged();
            return;
        }
        if(v instanceof TextView){
            TextView t=(TextView)v;
            if(hints.containsKey(t))t.setHint(tr(hints.get(t)));
            if(!(t instanceof EditText)){
                String text=t.getText().toString();
                if(labels.containsKey(t)&&text.equals(previous.get(t)))bind(t,labels.get(t));
                else if(ids.containsKey(key(text)))bind(t,text);
            }
        }
        if(v.getTag() instanceof Runnable)((Runnable)v.getTag()).run();
        if(v instanceof ViewGroup){
            ViewGroup group=(ViewGroup)v;
            for(int i=0;i<group.getChildCount();i++)refresh(group.getChildAt(i));
        }
    }
}
