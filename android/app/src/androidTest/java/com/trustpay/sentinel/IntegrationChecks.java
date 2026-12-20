package com.trustpay.sentinel;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicBoolean;

/** Run on a disposable emulator. Pass -e origin http://10.0.2.2:8000 for the live test. */
public class IntegrationChecks extends Instrumentation {
    private MainActivity app;
    private String origin;
    private String mode;
    private String observed = "";
    private String step = "launch";

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        origin = args.getString("origin","http://10.0.2.2:8000");
        mode = args.getString("mode","live");
        start();
    }

    private View find(View view, String label) {
        if (view instanceof TextView && ((TextView)view).getText().toString().startsWith(label)) return view;
        if (view instanceof ViewGroup) {
            ViewGroup parent=(ViewGroup)view;
            for(int i=0;i<parent.getChildCount();i++) {
                View match=find(parent.getChildAt(i),label);
                if(match!=null)return match;
            }
        }
        return null;
    }

    private View item(String label) {
        View view=find(app.body,label);
        if(view==null)throw new AssertionError(label);
        return view;
    }

    private void await(String label) {
        step=label;
        long end=SystemClock.elapsedRealtime()+(mode.equals("camera")?60000:25000);
        AtomicBoolean found=new AtomicBoolean();
        while(SystemClock.elapsedRealtime()<end) {
            runOnMainSync(()->found.set(find(app.body,label)!=null));
            if(found.get())return;
            SystemClock.sleep(100);
        }
        throw new AssertionError(label);
    }

    // API 33+ accepts an audio file descriptor. Never fall back to a microphone in this test.
    private void speechProbe(String locale) throws Exception {
        observed+=" "+locale;
        if(android.os.Build.VERSION.SDK_INT<33 || !android.speech.SpeechRecognizer.isOnDeviceRecognitionAvailable(app)){
            observed+=" onDeviceSpeech=unavailable";
            return;
        }
        java.util.concurrent.CountDownLatch done=new java.util.concurrent.CountDownLatch(1);
        android.speech.SpeechRecognizer[] service=new android.speech.SpeechRecognizer[1];
        try(android.os.ParcelFileDescriptor input=getUiAutomation().executeShellCommand("cat /data/local/tmp/trustpay-synthetic.pcm")){
            runOnMainSync(()->{
                service[0]=android.speech.SpeechRecognizer.createOnDeviceSpeechRecognizer(app);
                service[0].setRecognitionListener(new android.speech.RecognitionListener(){
                    public void onReadyForSpeech(Bundle b){}
                    public void onBeginningOfSpeech(){}
                    public void onRmsChanged(float f){}
                    public void onBufferReceived(byte[] b){}
                    public void onEndOfSpeech(){}
                    public void onPartialResults(Bundle b){}
                    public void onEvent(int n,Bundle b){}
                    public void onError(int n){observed+=" recognitionError="+n;done.countDown();}
                    public void onResults(Bundle b){
                        java.util.List<String> words=b.getStringArrayList(android.speech.SpeechRecognizer.RESULTS_RECOGNITION);
                        observed+=" recognizedRefund="+(words!=null&&words.toString().toLowerCase(java.util.Locale.ROOT).contains("refund"));
                        done.countDown();
                    }
                });
                service[0].startListening(new Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                    .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE,locale)
                    .putExtra(android.speech.RecognizerIntent.EXTRA_AUDIO_SOURCE,input)
                    .putExtra(android.speech.RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE,16000)
                    .putExtra(android.speech.RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT,1)
                    .putExtra(android.speech.RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING,android.media.AudioFormat.ENCODING_PCM_16BIT));
            });
            if(!done.await(25,java.util.concurrent.TimeUnit.SECONDS))observed+=" speechTimeout";
        }finally{runOnMainSync(()->{if(service[0]!=null)service[0].destroy();});}
    }

    private void allInputs() throws Exception {
        String[][] examples={{"qr_code","upi://pay?pa=demo@example&am=1500&am=2500"},
            {"upi_link","upi://pay?pa=demo@example&am=1500"},{"upi_id","demo@example"},
            {"url","https://example.invalid/path"},{"scam_message","వెంటనే 500 రూపాయలు పంపండి"},
            {"sms","तुरंत 500 रुपये भेजें"},{"screenshot","Payment Successful\nINR 2500\nReference: DEMO-ABC"},
            {"payment_receipt","Recipient: Demo Store\nINR 2500\nPending"},
            {"invoice","Invoice: DEMO-ABC\nTotal INR 1500"},{"voice_transcript","Send INR 500 for refund"}};
        for(String[] pair:examples){
            step=pair[0];
            com.google.gson.JsonObject env=com.trustpay.sentinel.models.ReviewedInput.envelope(
                pair[0],pair[1],"en",BuildConfig.VERSION_NAME,new com.google.gson.JsonObject());
            try{
                new com.trustpay.sentinel.network.ApiClient(origin,true).submit(env);
                throw new AssertionError();
            }catch(com.trustpay.sentinel.network.ApiException error){
                if(!"ANALYSIS_UNAVAILABLE".equals(error.code)||error.requestId==null)throw error;
            }
        }
        observed+=" nonManual501="+examples.length;
    }

    private void camera(){
        step="camera start";
        runOnMainSync(()->{
            app.show("Review input");
            item("Scan or select QR").performClick();
            item("Scan with camera").performClick();
        });
        await("upi://pay?pa=demo@example");
        runOnMainSync(()->item("Unverified claims"));
        observed+=" decodedVirtualPoster";
    }

    private void media() throws Exception {
        step="invalid image";
        try{
            new LocalExtraction().read(app,new ByteArrayInputStream(new byte[]{1,2,3}),false);
            throw new AssertionError();
        }catch(IOException expected){}
        step="QR";
        String uri="upi://pay?pa=demo@example&am=1500&am=2500&cu=INR";
        com.google.zxing.common.BitMatrix matrix=new com.google.zxing.qrcode.QRCodeWriter().encode(
            uri,com.google.zxing.BarcodeFormat.QR_CODE,450,450);
        android.graphics.Bitmap bitmap=android.graphics.Bitmap.createBitmap(450,450,android.graphics.Bitmap.Config.ARGB_8888);
        for(int y=0;y<450;y++)for(int x=0;x<450;x++)bitmap.setPixel(x,y,matrix.get(x,y)?0xff000000:0xffffffff);
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,bytes);
        bitmap.recycle();
        long start=SystemClock.elapsedRealtime();
        String value=new LocalExtraction().read(app,new ByteArrayInputStream(bytes.toByteArray()),true);
        observed+=" QRms="+(SystemClock.elapsedRealtime()-start);
        if(!uri.equals(value)||!com.trustpay.sentinel.models.ReviewedInput.preview(value).contains("Duplicate am"))throw new AssertionError();
        step="OCR";
        bitmap=android.graphics.Bitmap.createBitmap(1200,750,android.graphics.Bitmap.Config.ARGB_8888);
        android.graphics.Canvas canvas=new android.graphics.Canvas(bitmap);
        canvas.drawColor(0xffffffff);
        android.graphics.Paint paint=new android.graphics.Paint(1);
        paint.setTextSize(54);
        String[] lines={"Payment Successful","INR 2500","Reference: DEMO-ABC","Recipient: Demo Store"};
        for(int i=0;i<lines.length;i++)canvas.drawText(lines[i],80,120+i*110,paint);
        bytes.reset();
        bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,bytes);
        bitmap.recycle();
        start=SystemClock.elapsedRealtime();
        LocalExtraction extraction=new LocalExtraction();
        String receipt=extraction.read(app,new ByteArrayInputStream(bytes.toByteArray()),false);
        observed+=" OCRms="+(SystemClock.elapsedRealtime()-start)+" blocks="+extraction.boxes.size();
        if(!receipt.contains("2500")||!receipt.contains("DEMO-ABC")||!receipt.contains("Successful"))throw new AssertionError();
        step="PDF";
        bytes.reset();
        android.graphics.pdf.PdfDocument pdf=new android.graphics.pdf.PdfDocument();try{
            android.graphics.pdf.PdfDocument.Page page=pdf.startPage(new android.graphics.pdf.PdfDocument.PageInfo.Builder(1200,900,1).create());
            page.getCanvas().drawText("Invoice: DEMO-ABC",80,120,paint);
            page.getCanvas().drawText("Total INR 1500",80,240,paint);
            pdf.finishPage(page);
            pdf.writeTo(bytes);
        } finally {pdf.close();}
        start=SystemClock.elapsedRealtime();
        String invoice=new LocalExtraction().read(app,new ByteArrayInputStream(bytes.toByteArray()),false);
        observed+=" PDFms="+(SystemClock.elapsedRealtime()-start);
        if(!invoice.contains("1500")||!invoice.contains("DEMO-ABC"))throw new AssertionError();
        step="screen";
        runOnMainSync(()->{
            long opened=SystemClock.elapsedRealtime();
            app.show("Review input");
            item("Voice transcript").performClick();
            item("Start or retry recording");

            observed+=" openMs="+(SystemClock.elapsedRealtime()-opened)+" speechService="+android.speech.SpeechRecognizer.isRecognitionAvailable(app);
            app.review.open("payment_receipt",receipt);
            item("Analyze reviewed input");
        });
    }

    private void sample() {
        app.show("Analyze");
        item("Try a sample scam").performClick();
    }

    private void capture(String name) throws Exception {
        waitForIdleSync();
        SystemClock.sleep(350);
        android.graphics.Bitmap screen=getUiAutomation().takeScreenshot();
        if(screen==null)throw new AssertionError();
        try(FileOutputStream out=new FileOutputStream(new File(app.getExternalFilesDir(null),name+".png"))){
            screen.compress(android.graphics.Bitmap.CompressFormat.PNG,100,out);
        }
        screen.recycle();
    }
    private void r5(Bundle report) {
        String[] labels={"Quick checks","Sign in securely","Payment review","Amount anomaly","Read warning aloud",
            "Scam journey","Evidence vault","Report preview","Login required","Replay onboarding"};
        int original=app.languageIndex();
        float scale=app.textScale;
        boolean simple=app.simple;
        for(int i=0;i<100;i++){
            final int lang=i%5+1, k=i%50/5, n=i;
            long start=SystemClock.elapsedRealtimeNanos();
            AtomicBoolean ok=new AtomicBoolean();
            runOnMainSync(()->{
                try {
                    app.locale.select(0);
                    app.simple=n>=50;
                    app.textScale=n>=50?1.5f:scale;
                    app.show("Analyze");
                    item("Try a sample scam").performClick();
                    if(n>=50)app.locale.select(lang%5+1);
                    app.locale.select(lang);
                    item("refund-demo@upi");
                    item(app.tr("Payment review"));
                    String text=app.tr(labels[k]);
                    if(text.isEmpty()||text.equals(labels[k])||!app.lang.equals(app.prefs.getString("language","")))return;
                    TextView v=app.text(text,16,MainActivity.INK,false);
                    int width=(int)(300*app.getResources().getDisplayMetrics().density);
                    v.measure(View.MeasureSpec.makeMeasureSpec(width,View.MeasureSpec.EXACTLY),
                        View.MeasureSpec.makeMeasureSpec(0,View.MeasureSpec.UNSPECIFIED));
                    v.layout(0,0,width,v.getMeasuredHeight());
                    android.text.Layout l=v.getLayout();
                    if(l==null||l.getLineCount()==0)return;
                    for(int j=0;j<l.getLineCount();j++)if(l.getEllipsisCount(j)>0||l.getLineWidth(j)>width)return;
                    ok.set(true);
                }catch(RuntimeException|AssertionError e){ok.set(false);}
            });
            report.putString("r5_"+n,(ok.get()?"PASS":"FAIL")+","+((SystemClock.elapsedRealtimeNanos()-start)/1e6));
        }
        runOnMainSync(()->{app.textScale=scale;app.simple=simple;app.locale.select(original);app.show("Home");});
    }
    private void localeChecks() throws Exception {
        final String original=app.lang;
        for(int i=0;i<6;i++){
            final int n=i;
            step="home "+n;
            runOnMainSync(()->{
                app.locale.select(n);
                app.show("Home");
                item(app.tr("Quick checks"));
                if(!app.lang.equals(app.prefs.getString("language","")))throw new AssertionError();
                if(n!=0 && app.tr("Language").equals("Language"))throw new AssertionError();
            });
            capture("home-"+app.lang);
            step="input "+n;
            runOnMainSync(()->{
                app.show("Analyze");
                item(app.tr("Try a sample scam")).performClick();
                item("refund-demo@upi");
                app.locale.select((n+1)%6);
                item("refund-demo@upi");
                item(app.tr("Payment review"));
                app.locale.select(n);
            });
            if(n==1)capture("payment-te");
            step="review "+n;
            runOnMainSync(()->{
                app.show("Review input");app.review.open("voice_transcript","");
                item(app.tr("Input language"));
                app.show("Settings");item(app.tr("Simple mode"));
                app.show("History");
                app.lab.open();item(app.tr("Sign in securely"));
            });
            if(n==3)capture("signin-ta");
        }
        step="local";
        runOnMainSync(()->{
            app.locale.select(0);app.backendMode=false;sample();item("Analyze request").performClick();
        });
        await("Why this score?");
        capture("assessment");
        runOnMainSync(()->app.locale.select(2));
        capture("assessment-hi");
        runOnMainSync(()->app.locale.select(java.util.Arrays.asList(app.langCodes).indexOf(original)));
        observed+=" width="+app.getResources().getConfiguration().screenWidthDp;
    }
    @Override public void onStart() {
        Bundle report=new Bundle();
        int result=Activity.RESULT_CANCELED;
        try {
            app=(MainActivity)startActivitySync(new Intent(getTargetContext(),MainActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            if(mode.equals("r5"))r5(report);
            else if(mode.equals("locales"))localeChecks();
            else if(mode.equals("lab")){
                runOnMainSync(()->{app.locale.select(0);((View)item("Protected demo workspace").getParent()).performClick();});
                step="Disposable demo sign-in";
                File pipe=new File(app.getCacheDir(),"lab-login");
                if(!android.system.OsConstants.S_ISFIFO(android.system.Os.stat(pipe.getAbsolutePath()).st_mode))
                    throw new AssertionError();
                String password;
                try(BufferedReader reader=new BufferedReader(new FileReader(pipe))){password=reader.readLine();}
                runOnMainSync(()->{
                    int input=0;
                    for(int i=0;i<app.body.getChildCount();i++){
                        View child=app.body.getChildAt(i);
                        if(child instanceof EditText)((EditText)child).setText(input++==0?"alice":password);
                    }
                    item("Sign in securely").performClick();
                });
                await("Weekly friend payment");
                long started=SystemClock.elapsedRealtimeNanos();
                runOnMainSync(()->((View)item("Weekly friend payment").getParent()).performClick());
                await("Evidence vault");
                observed+=" friendMs="+((SystemClock.elapsedRealtimeNanos()-started)/1e6);
                runOnMainSync(()->item("My dashboard").performClick());
                await("Start refund journey");
                for(String label:new String[]{"Start refund journey","Add ₹10","Add ₹2","Add ₹5",
                        "Evidence vault","Verify and test altered copy"}){
                    await(label);
                    if(label.equals("Evidence vault")){
                        runOnMainSync(()->app.locale.select(1));
                        capture("journey-te");
                        runOnMainSync(()->app.locale.select(0));
                        capture("journey");
                    }
                    if(label.equals("Verify and test altered copy"))capture("vault");
                    runOnMainSync(()->item(label).performClick());
                }
                await("Original matches");
                for(String label:new String[]{"Return to incident","Incident reports","Generate PDF","View PDF"}){
                    await(label);
                    if(label.equals("Evidence vault")){
                        runOnMainSync(()->app.locale.select(1));
                        capture("journey-te");
                        runOnMainSync(()->app.locale.select(0));
                        capture("journey");
                    }
                    if(label.equals("Verify and test altered copy"))capture("vault");
                    runOnMainSync(()->item(label).performClick());
                }
                await("Report preview");
                capture("report-preview");
                runOnMainSync(()->{
                    boolean image=false;
                    for(int i=0;i<app.body.getChildCount();i++)
                        image|=app.body.getChildAt(i) instanceof ImageView;
                    if(!image)throw new AssertionError();
                    app.lab.open();
                });
                await("Log out");
                runOnMainSync(()->item("Log out").performClick());
                await("Sign in securely");

            }else if(mode.equals("models")){
                runOnMainSync(()->{
                    app.backendMode=true;
                    app.prefs.edit().putString("api_origin",origin).apply();
                    sample();
                    item("Analyze request").performClick();
                });
                await("Prototype signals");
                runOnMainSync(()->{
                    item("Contradiction");item("Familiarity");
                });
            }else if(mode.equals("camera"))camera();
            else if(mode.equals("media"))media();
            else if(mode.equals("speech")){for(String locale:new String[]{"en-IN","te-IN","hi-IN"})speechProbe(locale);}
            else if(mode.equals("live")){live();allInputs();}
            else if(mode.equals("offline")) offline();
            else if(mode.equals("timeout")) timeout();
            else malformedAndDuplicate();
            report.putString("result","PASS "+mode+observed);
            result=Activity.RESULT_OK;
        } catch(Throwable e) {
            report.putString("result","FAIL "+mode+" at "+step+" "+e.getClass().getSimpleName()+observed);
        } finally {
            if(app!=null)runOnMainSync(app::finish);
            finish(result,report);
        }
    }

    private void live() {
        AtomicInteger historySize=new AtomicInteger();
        final String[] history=new String[1];
        step="settings";
        runOnMainSync(()->{
            app.show("Settings");
            Switch toggle=(Switch)item("Use backend");
            toggle.setChecked(true);
            EditText address=(EditText)item(app.prefs.getString("api_origin","http://"+app.prefs.getString("api_host","10.0.2.2")+":8000"));
            address.setText(origin);
            item("Save API mode").performClick();
            item("Test connection").performClick();
        });
        await("Backend connected. Database ready.");
        step="invalid input";
        runOnMainSync(()->{
            app.latest=null;
            historySize.set(app.history.length());
            history[0]=app.history.toString();
            sample();
            EditText amount=(EditText)item("15000");
            amount.setText("1.001");
            item("Analyze request").performClick();
            item("Use 0.01");
            amount.setText("150.50");
            item("Analyze request").performClick();
        });
        await("Backend fraud detection is not yet available.");
        runOnMainSync(()->{
            if(!((TextView)item("Backend fraud detection")).getText().toString().contains("Reference: "))throw new AssertionError();
            if(app.latest!=null || historySize.get()!=app.history.length() || !history[0].equals(app.history.toString()) || item("Use on-device").getVisibility()!=View.VISIBLE)
                throw new AssertionError();
        });
    }

    private void offline() {
        step="offline submit";
        runOnMainSync(()->{
            app.backendMode=true;
            app.prefs.edit().putString("api_origin",origin).apply();
            sample();
            item("Analyze request").performClick();
        });
        step="offline feedback";
        long until=SystemClock.elapsedRealtime()+30000;
        while(SystemClock.elapsedRealtime()<until) {
            AtomicBoolean done=new AtomicBoolean();
            runOnMainSync(()->{
                for(String label:new String[]{"Backend unreachable","Connection timed out","Request timed out","Offline."}) {
                    if(find(app.body,label)!=null && item("Use on-device").getVisibility()==View.VISIBLE) {
                        observed=" ("+label+")";
                        done.set(true);
                        return;
                    }
                }
            });
            if(done.get())break;
            SystemClock.sleep(100);
        }
        if(observed.isEmpty())throw new AssertionError();
        runOnMainSync(()->item("Use on-device").performClick());
        await("On-device rule-based analysis");
        runOnMainSync(()->{
            app.backendMode=false;
            sample();
            item("Analyze request").performClick();
        });
        await("On-device rule-based analysis");
        runOnMainSync(()->{
            if(app.latest==null || !"On-device rule-based analysis".equals(app.latest.optString("source")))
                throw new AssertionError();
            observed+=" offlineMs="+app.latest.optDouble("elapsed_ms");
        });
    }

    private void timeout() throws Exception {
        step="controlled deadline";
        String id="10000000-0000-4000-8000-000000000001";
        String body="{\"schema_version\":\"1.0\",\"request_id\":\""+id+"\",\"error_code\":\"EXECUTION_TIMEOUT\","
                +"\"message\":\"Synthetic timeout\",\"field_errors\":[],\"retryable\":true}";
        try(ServerSocket server=new ServerSocket(0,1,InetAddress.getByName("127.0.0.1"))) {
            server.setSoTimeout(12000);
            Thread mock=new Thread(()->{
                try(Socket socket=server.accept()) {
                    socket.setSoTimeout(5000);
                    BufferedReader input=new BufferedReader(new InputStreamReader(socket.getInputStream(),StandardCharsets.UTF_8));
                    String line;
                    int length=0;
                    while((line=input.readLine())!=null && !line.isEmpty())
                        if(line.toLowerCase(java.util.Locale.ROOT).startsWith("content-length:"))
                            length=Integer.parseInt(line.split(":")[1].trim());
                    while(length-->0 && input.read()!=-1) {}
                    String reply="HTTP/1.1 504 Gateway Timeout\r\nX-Request-ID: "+id
                        +"\r\nContent-Length: "+body.length()+"\r\nConnection: close\r\n\r\n"+body;
                    socket.getOutputStream().write(reply.getBytes(StandardCharsets.UTF_8));
                } catch(IOException ignored) {}
            });
            mock.start();
            runOnMainSync(()->{
                app.latest=null;
                app.backendMode=true;
                app.prefs.edit().putString("api_origin","http://127.0.0.1:"+server.getLocalPort()).apply();
                sample();
                item("Analyze request").performClick();
            });
            await("Analysis timed out.");
            runOnMainSync(()->{
                if(!((TextView)item("Analysis timed out.")).getText().toString().contains(id)
                    || !item("Retry analysis").isEnabled() || item("Use on-device").getVisibility()!=View.VISIBLE
                    || app.latest!=null)throw new AssertionError();
                item("15000");
            });
        }
    }

    private void malformedAndDuplicate() throws Exception {
        step="mock server";
        try(ServerSocket server=new ServerSocket(0,4,InetAddress.getByName("127.0.0.1"))) {
            server.setSoTimeout(10000);
            AtomicInteger count=new AtomicInteger();
            Thread mock=new Thread(()->{
                try {
                    for(int i=0;i<2;i++) {
                        try(Socket socket=server.accept()) {
                            count.incrementAndGet();
                            BufferedReader input=new BufferedReader(new InputStreamReader(socket.getInputStream(),StandardCharsets.UTF_8));
                            String line;
                            int length=0;
                            while((line=input.readLine())!=null && !line.isEmpty()) {
                                if(line.toLowerCase(java.util.Locale.ROOT).startsWith("content-length:"))
                                    length=Integer.parseInt(line.split(":")[1].trim());
                            }
                            while(length-->0 && input.read()!=-1) {}
                            SystemClock.sleep(500);
                            socket.getOutputStream().write("HTTP/1.1 200 OK\r\nContent-Length: 1\r\nConnection: close\r\n\r\n{".getBytes(StandardCharsets.UTF_8));
                        }
                    }
                } catch(IOException ignored) {}
            });
            mock.start();
            runOnMainSync(()->{
                app.backendMode=true;
                app.latest=null;
                app.prefs.edit().putString("api_origin","http://127.0.0.1:"+server.getLocalPort()).apply();
                sample();
                View submit=item("Analyze request");
                submit.performClick();
                submit.performClick();
                if(submit.isEnabled())throw new AssertionError();
            });
            await("Invalid or incomplete backend response");
            SystemClock.sleep(650);
            if(count.get()!=1)throw new AssertionError();
            step="cancel";
            runOnMainSync(()->item("Retry analysis").performClick());
            for(int n=0;n<50 && count.get()!=2;n++)SystemClock.sleep(50);
            if(count.get()!=2)throw new AssertionError();
            runOnMainSync(()->{
                item("Cancel request").performClick();
                if(!item("Analyze request").isEnabled())throw new AssertionError();
                app.show("Home");
            });
            SystemClock.sleep(750);
            runOnMainSync(()->{
                if(!app.page.equals("Home")||app.latest!=null)throw new AssertionError();
            });
        }
    }
}
