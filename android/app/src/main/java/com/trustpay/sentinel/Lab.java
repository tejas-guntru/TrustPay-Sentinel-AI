package com.trustpay.sentinel;

import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.pdf.PdfRenderer;
import android.net.Uri;
import android.os.*;
import android.security.keystore.*;
import android.text.InputType;
import android.widget.*;
import org.json.*;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;

/** Debug-only loopback workspace. Session ciphertext never leaves this activity. */
final class Lab {
    final MainActivity a;
    final String base="http://127.0.0.1:8000/api/lab/";
    byte[] encrypted,iv,pdf;
    String role;
    boolean busy;
    Lab(MainActivity app){a=app;}
    SecretKey key() throws Exception {
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        if(!ks.containsAlias("sentinel.lab")){
            KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
            g.init(new KeyGenParameterSpec.Builder("sentinel.lab",KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
            g.generateKey();
        }
        return (SecretKey)ks.getKey("sentinel.lab",null);
    }
    void remember(String value)throws Exception{
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE,key());
        iv=c.getIV();
        encrypted=c.doFinal(value.getBytes(StandardCharsets.UTF_8));
    }
    String session()throws Exception{
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,iv));
        return new String(c.doFinal(encrypted),StandardCharsets.UTF_8);
    }
    boolean active(){return BuildConfig.DEBUG && encrypted!=null && "user".equals(role);}
    void clear(){a.backendMode=a.prefs.getBoolean("backend",false);encrypted=null;iv=null;role=null;pdf=null;}
    void toast(String s){Toast.makeText(a,s,Toast.LENGTH_LONG).show();}
    void page(String name){a.show(name);a.paragraph(a.body,"SYNTHETIC DEMO  •  Local backend  •  No payments");}
    void line(String s){a.paragraph(a.body,s);}
    void heading(String s){a.title(a.body,s);}
    void button(String s,Runnable r){a.action(a.body,s,false,r);}
    JSONObject obj(Object... values){
        JSONObject o=new JSONObject();
        try{for(int i=0;i<values.length;i+=2)o.put((String)values[i],values[i+1]);}
        catch(JSONException e){throw new IllegalArgumentException();}
        return o;
    }
    interface Done {void accept(JSONObject value)throws Exception;}
    void call(String path,JSONObject body,Done done){
        if(busy || !BuildConfig.DEBUG)return;
        busy=true;
        TextView progress=a.text("Contacting local backend…",14,MainActivity.TEAL,true);
        a.body.addView(progress,0);
        new Thread(()->{
            HttpURLConnection c=null;
            int code=0;
            try{
                c=(HttpURLConnection)new URL(base+path).openConnection();
                c.setConnectTimeout(4000);c.setReadTimeout(20000);c.setInstanceFollowRedirects(false);
                c.setUseCaches(false);
                if(!path.equals("login"))c.setRequestProperty("Authorization","Bearer "+session());
                if(body!=null){
                    byte[] data=body.toString().getBytes(StandardCharsets.UTF_8);
                    c.setDoOutput(true);c.setFixedLengthStreamingMode(data.length);
                    c.setRequestProperty("Content-Type","application/json");
                    try(OutputStream out=c.getOutputStream()){out.write(data);}
                }
                code=c.getResponseCode();
                if(code!=200)throw new IOException();
                ByteArrayOutputStream buf=new ByteArrayOutputStream();
                try(InputStream in=c.getInputStream()){
                    byte[] b=new byte[8192];int n;
                    while((n=in.read(b))!=-1){if(buf.size()+n>2000000)throw new IOException();buf.write(b,0,n);}
                }
                byte[] bytes=buf.toByteArray();
                boolean file=path.endsWith("/pdf");
                JSONObject result=file?obj():new JSONObject(new String(bytes,StandardCharsets.UTF_8));
                a.runOnUiThread(()->{
                    busy=false;progress.setVisibility(8);
                    if(a.isDestroyed())return;
                    try{if(file)pdf=bytes;done.accept(result);}
                    catch(Exception e){toast("Could not display this result.");}
                });
            }catch(Exception e){
                int status=code;
                a.runOnUiThread(()->{
                    busy=false;progress.setVisibility(8);
                    if(status==401 || path.equals("logout")){clear();open();}
                    toast(status==401?"Sign in again.":status==0?"Start the backend and connect using adb reverse.":"Request unavailable • HTTP "+status);
                });
            }finally{if(c!=null)c.disconnect();}
        }).start();
    }
    EditText field(String hint,boolean secret){
        EditText v=new EditText(a);v.setHint(hint);v.setSingleLine(true);v.setSaveEnabled(false);
        if(secret)v.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        a.add(a.body,v,56,8);return v;
    }
    void open(){
        if(encrypted!=null){call("me",null,this::dashboard);return;}
        page("Protected sign in");
        line("Use a disposable account from the local demo server. Never enter real credentials.");
        EditText name=field("Demo account",false),pass=field("Demo password",true);
        a.action(a.body,"Sign in securely",true,()->{
            JSONObject b=obj("name",name.getText().toString(),"password",pass.getText().toString());
            pass.setText("");
            call("login",b,r->{remember(r.getString("token"));open();});
        });
    }
    void dashboard(JSONObject me){
        role=me.optString("role");
        page("Incident workspace");
        heading(me.optString("name")+"  •  "+role.toUpperCase());
        button("Log out",()->call("logout",obj(),r->{clear();open();}));
        button("Cases and reports",this::history);
        if(role.equals("admin"))button("Accounts and audit",()->call("admin",null,this::admin));
        if(!active())return;
        a.action(a.body,"Start refund journey",true,()->submit("contact",null));
        line("Reviewed inputs save masked findings to your vault. Use fictional details only.");
        button("Analyze payment",()->{a.backendMode=true;a.show("Analyze");});
        button("QR, message, voice and files",()->{a.backendMode=true;a.show("Review input");});
        heading("Run a synthetic example");
        String[] names={"friend","spike","direction","refund","telugu","qr","hospital","receipt","cold"};
        String[] labels={"Weekly friend payment","20× familiar amount","Unexpected collect","Refund vs debit","Telugu message","Swapped QR","Emergency hospital","Receipt discrepancy","No history"};
        for(int i=0;i<names.length;i++){String n=names[i];button(labels[i],()->submit(n,null));}
    }
    void review(com.google.gson.JsonObject input){
        try{call("analyze",obj("envelope",new JSONObject(input.toString())),this::result);}
        catch(Exception e){toast("Review your input.");}
    }
    void submit(String name,String id){call("analyze",obj("sample",name,"case",id),this::result);}
    void history(){
        call("cases",null,r->{
            page("Protected cases");
            button("My dashboard",this::open);
            JSONArray rows=r.getJSONArray("cases");
            if(rows.length()==0)line("No available cases.");
            for(int i=0;i<rows.length();i++){
                JSONObject row=rows.getJSONObject(i);String id=row.getString("id");
                line(row.getString("time")+"\n"+id);
                if(role.equals("admin"))button(row.optBoolean("assigned")?"Assigned to analyst":"Assign to analyst",
                    ()->call("admin/"+id+"/assign",obj(),x->history()));
                else button("Open incident",()->load(id));
            }
        });
    }
    void load(String id){call("cases/"+id,null,this::result);}
    void result(JSONObject r)throws Exception{
        page("Analysis and journey");
        String id=r.getString("id");
        JSONArray t=r.getJSONArray("timeline");
        JSONObject last=t.getJSONObject(t.length()-1);
        if(!last.optString("integrity").equals("match")){heading("Integrity mismatch");return;}
        heading(r.getString("level")+"   "+(r.isNull("score")?"—":r.optInt("score")+" / 100"));
        line("Prototype index • "+r.optString("journey")+"\n"+r.optString("next_step"));
        String[] next={"contact","fee","collect","further"};
        String[] labels={"","Add ₹10 verification demand","Add ₹2,000 collect request","Add ₹5,000 demand"};
        int n=t.length();
        if(active()&&n<4&&last.optString("scenario").equals(next[n-1]))
            a.action(a.body,labels[n],true,()->submit(next[n],id));
        button("Evidence vault",()->vault(r));
        button("Incident reports",()->call("cases/"+id,null,this::reports));
        button("My dashboard",this::open);
        heading("Latest payment evidence");
        line(last.optString("recipient")+"  •  "+money(last)+"\nIntent "+last.optString("intent")+"  →  "+last.optString("action")
            +"\nFamiliarity "+last.optString("familiarity")+"\n"+last.optString("details"));
        line("ML "+last.optString("raw")+" • adjusted "+last.optString("score")+" • evidence weight "+last.optInt("coverage")+"%"
            +"\nSignals "+last.optJSONArray("signals")+"\nGroups "+last.optJSONObject("groups")+"\nDuration "+r.optString("ms","unavailable")+" ms");
        java.util.List<String> factors=new java.util.ArrayList<>();
        JSONObject groups=last.optJSONObject("groups");
        for(java.util.Iterator<String> it=groups.keys();it.hasNext();)factors.add(it.next());
        java.util.Collections.sort(factors,(left,right)->Integer.compare(groups.optInt(right),groups.optInt(left)));
        for(String k:factors.subList(0,Math.min(3,factors.size())))line(k+"  •  "+groups.optInt(k)+"/100");
        button("Show model details",()->{
            StringBuilder b=new StringBuilder();JSONArray rows=r.optJSONArray("outputs");
            for(int i=0;i<rows.length();i++){
                JSONObject v=rows.optJSONObject(i);
                b.append(v.optString("name")+" • "+v.optString("result")+"  "+v.optString("score")+"\n"+v.optString("missing")+"  "+v.optString("ms")+" ms\n\n");
            }
            new AlertDialog.Builder(a).setTitle("Model results and gaps").setMessage(b.toString()).setPositiveButton("Close",null).show();
        });
        heading("Scam journey • stage "+r.optString("stage"));
        line(id+"\n"+r.optInt("links")+" links  "+r.optJSONArray("warnings"));
        for(int i=0;i<n;i++){
            JSONObject v=t.getJSONObject(i);
            line(v.optString("time")+"\n"+v.optString("source")+" • "+money(v)+" • "+v.optString("level")+"\n"+v.optString("message")+"\n"+v.optString("signals"));
        }
    }
    String money(JSONObject v){return v.isNull("amount")?"Amount unknown":"₹"+v.optLong("amount")/100.0;}
    void verification(JSONObject x){
        a.body.addView(a.text("Original matches "+x.optBoolean("match")+" • altered copy matches "+x.optBoolean("modified_copy_matches"),16,MainActivity.INK,true),0);
        ((ScrollView)a.body.getParent()).smoothScrollTo(0,0);
    }
    void note(String id,String note){
        call("cases/"+id+"/notes",obj("note",note),x->call("cases/"+id,null,this::vault));
    }
    void vault(JSONObject r){
        page("Evidence vault");String id=r.optString("id");line("Session and journey "+id);
        if(active())button("Record cancellation",()->note(id,"reported_cancelled"));
        if("analyst".equals(role))button("Note: verify independently",()->note(id,"verify_independently"));
        if(r.has("notes"))line("Recorded actions "+r.optString("notes"));
        button("Return to incident",()->load(id));
        JSONArray list=r.optJSONArray("timeline");
        for(int i=0;i<list.length();i++){
            JSONObject v=list.optJSONObject(i);
            line(v.optString("type")+" • "+v.optString("source")+" • "+v.optString("recipient")+"\n"+v.optString("time")+"\nSHA-256 "+v.optString("sha256")+"\n"+v.optString("integrity"));
            button("Verify and test altered copy",()->call("verify/"+v.optString("evidence"),obj(),
                x->verification(x)));
        }
    }
    void reports(JSONObject r){
        page("Incident reports");String id=r.optString("id");
        button("Return to incident",()->load(id));
        if(active())button("Generate PDF",()->call("cases/"+id+"/reports",obj(),x->call("cases/"+id,null,this::reports)));
        JSONArray reports=r.optJSONArray("reports");
        for(int i=0;i<reports.length();i++){
            JSONObject v=reports.optJSONObject(i);String path="reports/"+v.optString("id")+"/pdf";
            line(v.optString("id")+"\n"+v.optString("time")+"\n"+v.optString("draft"));
            button("View PDF",()->call(path,null,x->viewPdf()));
            button("Export PDF",()->call(path,null,x->a.startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT)
                .setType("application/pdf").putExtra(Intent.EXTRA_TITLE,"TrustPay.pdf").addCategory(Intent.CATEGORY_OPENABLE),7373)));
            button("Copy complaint draft",()->{((ClipboardManager)a.getSystemService(Context.CLIPBOARD_SERVICE))
                .setPrimaryClip(ClipData.newPlainText("Demo",v.optString("draft")));toast("Draft copied. Nothing submitted.");});
        }
        line("Contact your bank or payment app. India financial fraud helpline 1930. Never submit demo incidents.");
        button("Open cybercrime.gov.in",()->a.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://cybercrime.gov.in/"))));
    }
    void export(Intent data){
        if(data==null||data.getData()==null||pdf==null||!"content".equals(data.getData().getScheme()))return;
        try(OutputStream out=a.getContentResolver().openOutputStream(data.getData())){out.write(pdf);toast("PDF exported.");}
        catch(Exception e){toast("Export failed.");}
    }
    void viewPdf()throws Exception{
        File f=File.createTempFile("review",".pdf",a.getCacheDir());
        try{
            try(FileOutputStream out=new FileOutputStream(f)){out.write(pdf);}
            try(PdfRenderer doc=new PdfRenderer(ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_READ_ONLY))){
                page("Report preview");button("Cases and reports",this::history);
                for(int i=0;i<doc.getPageCount();i++)try(PdfRenderer.Page p=doc.openPage(i)){
                    Bitmap b=Bitmap.createBitmap(p.getWidth()*2,p.getHeight()*2,Bitmap.Config.ARGB_8888);b.eraseColor(Color.WHITE);
                    p.render(b,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
                    ImageView image=new ImageView(a);image.setImageBitmap(b);image.setAdjustViewBounds(true);a.add(a.body,image,-2,10);
                }
            }
        }finally{f.delete();}
    }
    void admin(JSONObject r){
        page("Accounts and audit");button("My dashboard",this::open);
        JSONArray users=r.optJSONArray("accounts");
        for(int i=0;i<users.length();i++){
            JSONObject u=users.optJSONObject(i);
            String role=u.optString("role");boolean enabled=u.optBoolean("active");
            line(u.optString("name")+" • "+role);
            if(role.equals("admin"))continue;
            String p="admin/"+u.optString("id")+"/account";
            button(enabled?"Disable account":"Enable account",()->call(p,obj("role",role,"active",!enabled),x->open()));
            button("Switch user / analyst",()->call(p,obj("role",role.equals("user")?"analyst":"user","active",enabled),x->open()));
        }
        heading("Recent audit events");
        JSONArray events=r.optJSONArray("audit");
        for(int i=0;i<events.length();i++){JSONObject v=events.optJSONObject(i);line(v.optString("time")+" • "+v.optString("action")+" • "+v.optString("result"));}
    }
}
