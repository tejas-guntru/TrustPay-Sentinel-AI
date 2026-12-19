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
        long end=SystemClock.elapsedRealtime()+25000;
        AtomicBoolean found=new AtomicBoolean();
        while(SystemClock.elapsedRealtime()<end) {
            runOnMainSync(()->found.set(find(app.body,label)!=null));
            if(found.get())return;
            SystemClock.sleep(100);
        }
        throw new AssertionError(label);
    }

    private void sample() {
        app.show("Analyze");
        item("Load fictional").performClick();
    }

    @Override public void onStart() {
        Bundle report=new Bundle();
        int result=Activity.RESULT_CANCELED;
        try {
            app=(MainActivity)startActivitySync(new Intent(getTargetContext(),MainActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            if(mode.equals("live")) live();
            else if(mode.equals("offline")) offline();
            else if(mode.equals("timeout")) timeout();
            else malformedAndDuplicate();
            report.putString("result","PASS "+mode+observed);
            result=Activity.RESULT_OK;
        } catch(Throwable e) {
            report.putString("result","FAIL "+mode+" at "+step+" "+e.getClass().getSimpleName());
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
        await("On-device rule-based analysis ·");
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
