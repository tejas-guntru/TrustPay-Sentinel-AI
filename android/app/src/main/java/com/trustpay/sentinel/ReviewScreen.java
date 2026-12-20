package com.trustpay.sentinel;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.speech.*;
import android.widget.*;
import android.view.View;
import android.text.InputType;
import com.google.gson.JsonObject;
import com.trustpay.sentinel.models.*;
import com.trustpay.sentinel.network.ApiClient;
import java.io.InputStream;
import java.util.ArrayList;

final class ReviewScreen {
    static final String[] PURPOSES={"unknown","personal","shopping","merchant","refund","bill","loan","recruitment","investment","donation","other"};
    private static final String[] TYPES={"qr_code","upi_link","upi_id","url","sms","scam_message","screenshot","payment_receipt","invoice","voice_transcript"};
    private static final int CAMERA=71, AUDIO=72, FILE=73;
    private final MainActivity a;
    private String kind, machine="", origin="user_declared";
    private SpeechRecognizer recognizer;
    private EditText text;
    private TextView status;
    private Spinner language;
    private float confidence=-1;
    private int pending;
    ReviewScreen(MainActivity activity){a=activity;}

    void menu(){
        LinearLayout list=a.card(a.body);
        a.title(list,"Choose an input");
        String[] labels={"Scan QR","UPI payment link","UPI ID","Website URL","SMS","Message","Screenshot","Payment receipt","Invoice","Voice transcript"};
        for(int i=0;i<TYPES.length;i++){
            String type=TYPES[i];
            a.action(list,labels[i],false,()->open(type,""));
        }
    }
    void open(String type,String initial){
        clear();
        a.calls.cancel();
        kind=type;
        a.body.removeAllViews();
        LinearLayout c=a.card(a.body);
        if(android.os.Build.VERSION.SDK_INT>=26)c.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        a.title(c,new String[]{"Scan QR","UPI payment link","UPI ID","Website URL","SMS","Message","Screenshot","Payment receipt","Invoice","Voice transcript"}[java.util.Arrays.asList(TYPES).indexOf(type)]);
        a.paragraph(c,"No transfers. Use sample details only.");
        language=a.spinner(c,"Input language",new String[]{"en","te","hi"},a.prefs.getInt("analysis_language",0));a.paragraph(c,"Analysis supports English, Telugu and Hindi only.");
        boolean qr=type.equals("qr_code"),voice=type.equals("voice_transcript");
        if(qr)a.action(c,"Scan with camera",false,()->permission(CAMERA));
        if(qr||type.matches("screenshot|invoice|payment_receipt")){
            a.paragraph(c,qr?"Select one clear QR, up to 10 MB.":"On-device Latin OCR • PNG, JPEG or PDF up to 10 MB. First five pages. Correct errors below.");
            a.action(c,"Choose file",false,()->pick(qr));
        }
        if(voice){
            a.paragraph(c,"Only record yourself. The speech service may use the internet. You can type instead.");
            status=a.text("",14,MainActivity.RED,true);
            a.add(c,status,-2,6);
            a.action(c,"Start or retry recording",false,()->new AlertDialog.Builder(a)
                .setMessage(a.tr("Allow recognition of your speech, potentially online?"))
                .setNegativeButton(a.tr("Cancel"),null).setPositiveButton(a.tr("I agree"),(d,w)->permission(AUDIO)).show());
            a.action(c,"Stop recording",false,()->{if(recognizer!=null)recognizer.stopListening();});
            a.action(c,"Cancel recording",false,this::stop);
        }
        text=a.field(c,"Review input","Type or paste reviewed text",
            InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS,4,8192);
        text.setSaveEnabled(false);
        text.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){
                if(status!=null&&recognizer==null)a.locale.bind(status,"Edited • review before sending.");
            }
            public void afterTextChanged(android.text.Editable e){}
        });
        if(!voice){
            status=a.text("",14,MainActivity.INK,true);
            a.add(c,status,-2,10);
        }
        if(!initial.isEmpty())display(initial,"user_declared","");
        EditText amount=a.field(c,"Expected amount in INR (optional)","0.00",InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL,1,20);
        EditText recipient=a.field(c,"Expected recipient (optional)","Name or identifier",InputType.TYPE_CLASS_TEXT,1,100);
        Spinner purpose=a.spinner(c,"Declared purpose",PURPOSES,0);
        a.action(c,"Review extracted claims",false,()->status.setText(ReviewedInput.preview(text.getText().toString())));
        a.paragraph(c,"Server receives reviewed text and context. Images stay on your device.");
        Button submit=a.button("Analyze reviewed input",true,()->{});
        a.add(c,submit,52,8);
        submit.setOnClickListener(v->{
            stop();
            String raw=text.getText().toString().trim();
            if(LocaleManager.unsupported(raw)&&type.matches("voice_transcript|sms|scam_message")){
                a.locale.bind(status,"Switch to English, Telugu or Hindi for analysis.");return;
            }
            try{
                JsonObject ctx=new JsonObject();
                if(amount.length()>0)ctx.addProperty("expected_amount_minor_units",AnalysisRequest.minor(amount.getText().toString()));
                if(recipient.length()>0)ctx.addProperty("expected_recipient",recipient.getText().toString().trim());
                ctx.addProperty("payment_purpose",purpose.getSelectedItem().toString());
                boolean corrected=!machine.isEmpty()&&!machine.equals(raw);
                ctx.addProperty("origin",corrected?"user_corrected":type.equals("upi_link")?"uri":origin);
                if(corrected)ctx.addProperty("corrected_from",origin);
                JsonObject input=ReviewedInput.envelope(type,raw,language.getSelectedItem().toString(),BuildConfig.VERSION_NAME,ctx);
                if(voice&&!corrected&&confidence>=0&&confidence<=1)
                    input.getAsJsonObject("payload").addProperty("transcription_confidence",confidence);
                if(!a.backendMode&&!a.lab.active()){status.setText(a.tr("Enable the backend in Settings to submit.")+"\n"+ReviewedInput.preview(raw));return;}
                ApiClient client=new ApiClient(a.forms.endpoint(),BuildConfig.DEBUG);
                new AlertDialog.Builder(a).setTitle(a.tr("Confirm reviewed text"))
                    .setMessage(raw+"\n\n"+ReviewedInput.preview(raw)+"\n"+a.tr("Send for analysis only?"))
                    .setNegativeButton(a.tr("Edit"),null).setPositiveButton(a.tr("Confirm and send"),(dialog,w)->{
                        a.locale.bind(status,"Processing…");submit.setEnabled(false);
                        if(a.lab.active()){submit.setEnabled(true);a.lab.review(input);return;}
                        a.calls.run(client,()->client.submit(input),r->{if(r.has("review"))a.modelReview(r);else a.locale.bind(status,"Request processed.");},
                            e->status.setText(e.display()),()->{submit.setEnabled(true);a.locale.bind(status,"Ready to retry.");});
                    }).show();
            }catch(IllegalArgumentException e){a.locale.bind(status,"Check input format, amount, backend address and length. Remove private codes.");}
        });
        a.action(c,"Cancel and return",false,()->a.show("Review input"));
        a.action(c,"Manual payment / local rules",false,()->a.show("Analyze"));
    }

    private void display(String raw,String source,String notice){
        machine="";
        text.setText("");
        origin="user_declared";
        confidence=-1;
        raw=raw.trim();
        if(raw.isEmpty()){a.locale.bind(status,"No readable text. Retry or enter manually.");return;}
        if(raw.length()>8192){a.locale.bind(status,"Too much text. Choose a smaller section.");return;}
        if(raw.length()<=500&&!ReviewedInput.safe(raw)){
            a.locale.bind(status,"Potential private information. Remove codes and type only safe details.");return;
        }
        if(raw.length()>500){status.setText(notice+"Over 500 characters. Crop or enter a shorter excerpt manually.");return;}
        origin=source;
        machine=source.equals("user_declared")?"":raw;
        text.setText(raw);
        status.setText(notice+ReviewedInput.preview(raw));
    }

    private void pick(boolean qr){
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
        i.putExtra(Intent.EXTRA_MIME_TYPES,qr?new String[]{"image/png","image/jpeg"}:
                new String[]{"image/png","image/jpeg","application/pdf"});
        pending=FILE;
        try{a.startActivityForResult(i,FILE);}catch(Exception e){pending=0;a.locale.bind(status,"Picker unavailable. Enter manually.");}
    }
    void result(int code,int result,Intent data){
        if(pending!=code||kind==null)return;
        pending=0;
        if(result!=Activity.RESULT_OK||data==null){a.locale.bind(status,"Cancelled or unavailable. Retry or type.");return;}
        if(code==CAMERA){
            String qr=data.getStringExtra("qr");
            if(qr!=null)display(qr,"qr","");
            return;
        }
        if(data.getData()==null||!"content".equals(data.getData().getScheme())){a.locale.bind(status,"Unsupported selection.");return;}
        boolean qr=kind.equals("qr_code");
        a.calls.cancel();
        text.setText("");
        LocalExtraction extraction=new LocalExtraction();
        a.locale.bind(status,"Reading locally…");
        a.calls.run(null,()->{
            try(InputStream in=a.getContentResolver().openInputStream(data.getData())){
                return extraction.read(a,in,qr);
            }
        },raw->display(raw,qr?"qr":extraction.pdf?"document":"ocr",extraction.warning),
        e->a.locale.bind(status,"Cannot read. Select a single clear QR or readable, unlocked file under 10 MB. You can type instead."),
        ()->a.locale.bind(status,"Ready to retry."));
    }

    private void permission(int code){
        stop();
        String name=code==CAMERA?Manifest.permission.CAMERA:Manifest.permission.RECORD_AUDIO;
        pending=code;
        if(a.checkSelfPermission(name)!=PackageManager.PERMISSION_GRANTED)a.requestPermissions(new String[]{name},code);
        else granted(code,true);
    }
    static String permissionDenied(){return "Permission denied. You can still type or choose a file.";}
    void granted(int code,boolean ok){
        if(pending!=code||kind==null)return;
        pending=0;
        if(!ok){a.locale.bind(status,"Allow camera or microphone access in Settings or type instead.");return;}
        if(code==CAMERA){pending=CAMERA;a.startActivityForResult(new Intent(a,QrCamera.class),CAMERA);return;}
        if(!SpeechRecognizer.isRecognitionAvailable(a)){a.locale.bind(status,"No recognition service. Type the transcript instead.");return;}
        try {
            SpeechRecognizer service=SpeechRecognizer.createSpeechRecognizer(a);
            recognizer=service;
            service.setRecognitionListener(new RecognitionListener(){
                public void onReadyForSpeech(Bundle b){}
                public void onBeginningOfSpeech(){}
                public void onRmsChanged(float x){}
                public void onBufferReceived(byte[] b){}
                public void onEndOfSpeech(){if(recognizer==service)a.locale.bind(status,"Transcribing…");}
                public void onError(int n){if(recognizer==service){stop();a.locale.bind(status,"Speech unavailable. Retry or type.");}}
                public void onPartialResults(Bundle b){}
                public void onEvent(int n,Bundle b){}
                public void onResults(Bundle b){
                    if(recognizer!=service)return;
                    stop();
                    ArrayList<String> values=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    float[] scores=b.getFloatArray(SpeechRecognizer.CONFIDENCE_SCORES);
                    if(values==null||values.isEmpty())return;
                    display(values.get(0),"speech","");
                    confidence=!"speech".equals(origin)||scores==null||scores.length==0?-1:scores[0];
                }
            });
            a.locale.bind(status,"Recording");
            service.startListening(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE,language.getSelectedItem()+"-IN")
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM));
        } catch(Exception e){stop();a.locale.bind(status,"Speech unavailable. Type instead.");}
    }
    void stop(){
        if(recognizer!=null){
            SpeechRecognizer old=recognizer;recognizer=null;
            old.cancel();old.destroy();a.locale.bind(status,"Recording stopped.");
        }
    }
    void clear(){stop();kind=null;pending=0;machine="";origin="user_declared";confidence=-1;text=null;status=null;language=null;}
}
