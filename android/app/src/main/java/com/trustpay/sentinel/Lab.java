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
import android.view.View;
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
    void toast(String s){Toast.makeText(a,a.tr(s),Toast.LENGTH_LONG).show();}
    void page(String name){a.show(name);a.pill(a.body,"Demo",MainActivity.TEAL,Studio.LILAC);}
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
        EditText v=new EditText(a);a.locale.hint(v,hint);v.setBackground(a.box(MainActivity.WHITE,16,MainActivity.BORDER));a.pad(v,14);v.setSingleLine(true);v.setSaveEnabled(false);
        if(secret)v.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        a.add(a.body,v,56,8);return v;
    }
    void open(){
        if(encrypted!=null){call("me",null,this::dashboard);return;}
        page("Protected sign in");
        line("Use demo credentials only.");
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
        pair(a.body,role,me.optString("name"));
        button("Log out",()->call("logout",obj(),r->{clear();open();}));
        button("Cases and reports",this::history);
        button("Community watch",this::community);
        if(role.equals("admin"))button("Accounts and audit",()->call("admin",null,this::admin));
        if(!active())return;
        a.action(a.body,"Start refund journey",true,()->submit("contact",null));
        line("Use samples. Masked results are saved.");
        button("Analyze payment",()->{a.backendMode=true;a.show("Analyze");});
        button("Choose an input",()->{a.backendMode=true;a.show("Review input");});
        button("Proof of Purpose",this::invoice);
        heading("Run a synthetic example");
        String[] names={"friend","spike","direction","refund","telugu","qr","hospital","receipt","cold"};
        String[] labels={"Weekly friend payment","20× familiar amount","Unexpected collect","Refund vs debit","Telugu message","Swapped QR","Emergency hospital","Receipt discrepancy","No history"};
        for(int i=0;i<names.length;i++){
            String name=names[i];
            a.studio.shortcut(new int[]{8,9,1,5,5,4,10,7,2}[i],labels[i],()->submit(name,null));
        }
    }
    void community(){
        if(encrypted==null){open();return;}
        call("community",null,r->{
            page("Community reports");
            line(r.getString("scope"));
            JSONArray reports=r.getJSONArray("reports");
            if(reports.length()==0)line("No reports yet");
            for(int i=0;i<reports.length();i++){
                JSONObject report=reports.getJSONObject(i);
                pair(a.body,report.getString("sample"),report.getString("count"));
            }
            heading("FCE");
            line(r.getString("basis"));
            pair(a.body,"Conflicting claims",r.getString("conflicts"));
            line("Unverified reports are not proof of fraud.");
            button("My dashboard",this::open);
        });
    }
    void invoice(){
        if(!active()){open();return;}
        call("invoices",obj(),r->{
            page("Synthetic invoice");
            JSONObject invoice=r.getJSONObject("invoice");
            line(invoice.getString("purpose"));
            line(invoice.getString("reference"));
            line("INR "+java.math.BigDecimal.valueOf(invoice.getLong("amount_minor_units"),2));
            button("Verify invoice",()->verifyInvoice(r,false));
            button("Test altered copy",()->verifyInvoice(r,true));
            button("My dashboard",this::open);
        });
    }
    void verifyInvoice(JSONObject original,boolean alter){
        try{
            JSONObject copy=new JSONObject(original.toString());
            if(alter)copy.getJSONObject("invoice").put("amount_minor_units",1);
            call("invoices/verify",copy,result->{
                heading(result.getBoolean("valid")?"Signature matches":"Signature mismatch");
                line(result.getString("scope"));
            });
        }catch(Exception invalid){toast("Invalid response");}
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
        LinearLayout overview=a.card(a.body);
        a.studio.gauge(overview,r,false);
        a.notice(overview,Studio.SAFETY,MainActivity.INK,Studio.LILAC);
        a.action(overview,"Read warning aloud",false,a::speak);
        if(!r.optString("ms").isEmpty())a.label(overview,r.optString("ms")+" ms");
        for(int i=0;i<r.optJSONArray("warnings").length();i++)
            a.notice(overview,r.optJSONArray("warnings").optString(i),MainActivity.RED,0xffffeeee);
        String[] next={"contact","fee","collect","further"};
        String[] labels={"","Add ₹10 verification demand","Add ₹2,000 collect request","Add ₹5,000 demand"};
        int n=t.length();
        if(active()&&n<4&&last.optString("scenario").equals(next[n-1]))
            a.action(a.body,labels[n],true,()->submit(next[n],id));
        button("Evidence vault",()->vault(r));
        if(r.has("components"))button("PTIN • TrustRadar",()->{
            page("Journey intelligence");
            pair(a.body,"Incomplete requests",r.optString("incomplete"));
            pair(a.body,"Connected groups",String.valueOf(r.optJSONArray("components").length()));
            line(r.optString("radar"));
            JSONArray edges=r.optJSONArray("relations");
            for(int i=0;i<edges.length();i++){
                JSONObject e=edges.optJSONObject(i);
                pair(a.body,(1+e.optInt("start"))+" → "+(1+e.optInt("end")),e.optJSONArray("reasons").toString());
            }
            button("Cases and reports",this::history);
        });
        button("Incident reports",()->call("cases/"+id,null,this::reports));
        button("My dashboard",this::open);
        LinearLayout details=a.card(a.body);
        a.title(details,"Latest payment evidence");
        a.paragraph(details,last.optString("recipient")+"    "+money(last));
        pair(details,"Intent",last.optString("intent"));
        pair(details,"Requested action",last.optString("action"));
        pair(details,"Familiarity",last.optString("relationship",last.optString("familiarity")));
        if(last.has("pattern"))pair(details,"Pattern",last.optString("pattern"));
        pair(details,"Evidence coverage",last.optInt("coverage")+"%");
        a.label(details,"Signals");
        signals(details,last.optJSONArray("signals"));
        JSONObject groups=last.optJSONObject("groups");
        java.util.List<String> names=new java.util.ArrayList<>();
        for(java.util.Iterator<String> it=groups.keys();it.hasNext();)names.add(it.next());
        java.util.Collections.sort(names,(x,y)->Integer.compare(groups.optInt(y),groups.optInt(x)));
        for(String key:names.subList(0,Math.min(3,names.size())))pair(details,key,groups.optInt(key)+" / 100");
        LinearLayout models=a.vertical();
        a.action(details,"Show model details",false,()->toggle(models));
        a.add(details,models,-2,0);models.setVisibility(View.GONE);
        if(!last.isNull("raw"))pair(models,"ML",last.optString("raw"));
        if(!last.optString("details").isEmpty())a.paragraph(models,last.optString("details"));
        JSONArray outputs=r.getJSONArray("outputs");
        for(int i=0;i<outputs.length();i++){
            JSONObject v=outputs.getJSONObject(i);
            pair(models,v.optString("name"),v.optString("result"));
            a.label(models,(v.isNull("score")?"—":v.optString("score")+" / 100")+"    "+v.optString("ms")+" ms");
        }
        heading("Scam journey");
        pair(a.body,"Stage",r.optString("stage"));
        pair(a.body,"Links",r.optString("links"));
        if(r.has("edges")&&r.optInt("links")>0&&n<=6){
            View graph=new View(a){
                protected void onDraw(Canvas c){
                    Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
                    float gap=getWidth()/(float)n;
                    float mid=getHeight()*.58f;
                    JSONArray links=r.optJSONArray("edges");
                    paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(a.dp(2));paint.setColor(Studio.VIOLET);
                    for(int i=0;i<links.length();i++){
                        JSONArray pair=links.optJSONArray(i);
                        float l=(pair.optInt(0)+.5f)*gap,h=(pair.optInt(1)+.5f)*gap;
                        Path path=new Path();path.moveTo(l,mid);path.quadTo((l+h)/2,mid-a.dp(38)*(h-l)/gap,h,mid);c.drawPath(path,paint);
                    }
                    paint.setTextAlign(Paint.Align.CENTER);paint.setTextSize(a.dp(14));paint.setStyle(Paint.Style.FILL);
                    for(int i=0;i<n;i++){
                        float x=(i+.5f)*gap;paint.setColor(MainActivity.TEAL);c.drawCircle(x,mid,a.dp(14),paint);
                        paint.setColor(Color.WHITE);c.drawText(String.valueOf(i+1),x,mid+a.dp(5),paint);
                    }
                }
            };
            a.add(a.body,graph,Math.max(86,n*31),8);
        }
        a.label(a.body,id);
        for(int i=0;i<n;i++){
            JSONObject v=t.getJSONObject(i);
            LinearLayout row=a.row();row.setGravity(android.view.Gravity.TOP);
            LinearLayout track=a.vertical();track.setGravity(android.view.Gravity.CENTER_HORIZONTAL);
            TextView dot=a.text(String.valueOf(i+1),13,MainActivity.WHITE,true);
            dot.setGravity(android.view.Gravity.CENTER);dot.setBackground(a.box(MainActivity.TEAL,18,0));
            track.addView(dot,a.dp(30),a.dp(30));
            if(i<n-1){View line=new View(a);line.setBackgroundColor(Studio.LILAC);track.addView(line,new LinearLayout.LayoutParams(a.dp(3),0,1));}
            row.addView(track,a.dp(44),-1);
            LinearLayout panel=a.vertical();panel.setBackground(a.box(MainActivity.WHITE,18,0));a.pad(panel,14);
            row.addView(panel,new LinearLayout.LayoutParams(0,-2,1));a.add(a.body,row,-2,10);
            a.label(panel,v.optString("time").replace("T"," ").split("\\.")[0]+" UTC");
            a.title(panel,money(v));
            pair(panel,v.optString("level"),v.isNull("score")?"—":v.optString("score")+" / 100");
            signals(panel,v.optJSONArray("signals"));
            LinearLayout more=a.vertical();a.action(panel,"Evidence",false,()->toggle(more));a.add(panel,more,-2,0);
            more.setVisibility(View.GONE);
            a.label(more,v.optString("source"));
            TextView original=a.text("",15,MainActivity.INK,false);
            original.setText(v.optString("message"));original.setTag("original");a.add(more,original,-2,8);
            a.label(more,v.optString("evidence"));
        }
    }
    void pair(LinearLayout box,String label,String value){
        LinearLayout row=a.row();
        row.addView(a.text(label,13,MainActivity.MUTED,false),new LinearLayout.LayoutParams(0,-2,1));
        row.addView(a.text(value,14,MainActivity.INK,true),new LinearLayout.LayoutParams(0,-2,1));
        a.add(box,row,-2,10);
    }
    void signals(LinearLayout box,JSONArray codes){
        if(codes==null)return;
        for(int i=0;i<codes.length();i++)a.notice(box,codes.optString(i),MainActivity.INK,Studio.LILAC);
    }
    void toggle(View v){
        boolean show=v.getVisibility()!=View.VISIBLE;
        v.setVisibility(show?View.VISIBLE:View.GONE);
        if(show&&a.studio.motion()){v.setAlpha(.3f);v.animate().alpha(1).setDuration(175).start();}
    }
    String money(JSONObject v){return v.isNull("amount")?"Amount unknown":"₹"+v.optLong("amount")/100.0;}
    void verification(JSONObject x){
        LinearLayout proof=a.vertical();
        pair(proof,"Original matches",x.optBoolean("match")?"Yes":"No");
        pair(proof,"Altered copy matches",x.optBoolean("modified_copy_matches")?"Yes":"No");
        a.body.addView(proof,0);
        ((ScrollView)a.body.getParent()).smoothScrollTo(0,0);
    }
    void note(String id,String note){
        call("cases/"+id+"/notes",obj("note",note),x->call("cases/"+id,null,this::vault));
    }
    void vault(JSONObject r){
        page("Evidence vault");String id=r.optString("id");heading("Scam journey");line(id);
        if(active())button("Record cancellation",()->note(id,"reported_cancelled"));
        if("analyst".equals(role))button("Note: verify independently",()->note(id,"verify_independently"));
        if(r.has("notes"))for(int k=0;k<r.optJSONArray("notes").length();k++)line(r.optJSONArray("notes").optString(k));
        button("Return to incident",()->load(id));
        JSONArray list=r.optJSONArray("timeline");
        for(int i=0;i<list.length();i++){
            JSONObject v=list.optJSONObject(i);
            LinearLayout card=a.card(a.body);
            pair(card,v.optString("type"),v.optString("source"));
            a.label(card,v.optString("recipient")+"   "+v.optString("time"));
            a.paragraph(card,"SHA-256 "+v.optString("sha256"));
            a.title(card,v.optString("integrity"));
            a.action(card,"Verify and test altered copy",false,()->call("verify/"+v.optString("evidence"),obj(),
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
