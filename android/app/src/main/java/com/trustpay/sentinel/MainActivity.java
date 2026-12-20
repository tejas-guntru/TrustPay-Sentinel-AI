package com.trustpay.sentinel;

import android.app.Activity;
import com.trustpay.sentinel.network.ConnectionManager;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.InputMethodManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.NumberFormat;
import java.util.Locale;

/** Native Android UI. No browser or WebView. All data is synthetic. */
public class MainActivity extends Activity {
    static final int NAVY=0xff5038a8,TEAL=0xff5038a8,MINT=0xffede9fe,BG=0xfff7f7fb,
        INK=0xff201d35,MUTED=0xff605f76,BORDER=0xffdfddee,WHITE=Color.WHITE,AMBER=0xff805806,RED=0xffa52c34;
    LocaleManager locale;
    final Studio studio=new Studio(this);
    boolean simple;
    String tr(String s){return locale.tr(s);}
    final ConnectionManager calls = new ConnectionManager(this);
    SharedPreferences prefs;
    JSONArray history = new JSONArray();
    JSONObject latest;
    LinearLayout root, body;
    String page="Home", role="User", lang="en", draft="";
    boolean backendMode=false, ttsReady=false; boolean voiceEnabled=true; float speechRate=1.0f; float textScale=1.0f; InputForms forms;
    TextToSpeech tts;
    final String[] languages={"English","తెలుగు","हिन्दी","தமிழ்","ಕನ್ನಡ","मराठी"};
    final String[] langCodes={"en","te","hi","ta","kn","mr"};
    final ReviewScreen review=new ReviewScreen(this);
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs=getSharedPreferences("trustpay_demo", MODE_PRIVATE);
        try {history=new JSONArray(prefs.getString("history","[]"));} catch(Exception ignored){}
        lang=prefs.getString("language","en"); backendMode=prefs.getBoolean("backend",false);
        voiceEnabled=prefs.getBoolean("voice",true); speechRate=prefs.getFloat("speechRate",1.0f); textScale=prefs.getFloat("textScale",1.0f); forms=new InputForms(this); tts=new TextToSpeech(this,status->ttsReady=status==TextToSpeech.SUCCESS);
        locale=new LocaleManager(this);
        simple=prefs.getBoolean("simple",false);
        show("Home");
        if(android.content.Intent.ACTION_SEND.equals(getIntent().getAction()) && "text/plain".equals(getIntent().getType())){
            String shared=getIntent().getStringExtra(android.content.Intent.EXTRA_TEXT);
            if(shared!=null){show("Review input");review.open("scam_message",shared);}
        }
    }
    @Override public void onRequestPermissionsResult(int code,String[] names,int[] results){
        super.onRequestPermissionsResult(code,names,results);
        review.granted(code,results.length>0&&results[0]==android.content.pm.PackageManager.PERMISSION_GRANTED);
    }
    @Override protected void onStop(){review.stop();calls.cancel();super.onStop();}
    @Override protected void onDestroy(){super.onDestroy();calls.close();if(tts!=null)tts.shutdown();}
    @Override public void onBackPressed(){if(!page.equals("Home"))show("Home");else super.onBackPressed();}
    int dp(float n){return (int)(getResources().getDisplayMetrics().density*n+.5f);}
    GradientDrawable box(int color,int radius,int border){GradientDrawable b=new GradientDrawable();b.setColor(color);b.setCornerRadius(dp(radius));if(border!=0)b.setStroke(dp(1),border);return b;}
    LinearLayout vertical(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    TextView text(String value,int size,int color,boolean bold){TextView t=new TextView(this);locale.bind(t,value);t.setTextSize(size*textScale*(simple?1.15f:1f));t.setTextColor(color);t.setFontFeatureSettings("kern");t.setLineSpacing(dp(2),1.0f);if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
    void add(LinearLayout parent,View v,int h,int margin){if(v instanceof TextView||v instanceof Spinner){if(h>0)v.setMinimumHeight(dp(simple?Math.max(h,58):h));h=-2;}LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,h<0?h:dp(h));lp.setMargins(0,0,0,dp(margin));parent.addView(v,lp);}
    void pad(View v,int p){v.setPadding(dp(p),dp(p),dp(p),dp(p));}
    void label(LinearLayout p,String s){add(p,text(s,12,MUTED,true),-2,5);}
    void paragraph(LinearLayout p,String s){add(p,text(s,14,MUTED,false),-2,12);}
    void title(LinearLayout p,String s){add(p,text(s,18,INK,true),-2,12);}
    Button button(String s,boolean primary,Runnable click){Button b=new Button(this);locale.bind(b,s);b.setAllCaps(false);b.setTextSize((simple?17:14)*textScale);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);b.setTextColor(primary?WHITE:TEAL);b.setBackgroundTintList(null);b.setBackground(new android.graphics.drawable.RippleDrawable(ColorStateList.valueOf(0x287355d8),box(primary?TEAL:WHITE,16,primary?0:BORDER),null));b.setMinimumHeight(dp(simple?60:48));b.setElevation(0);b.setPadding(dp(12),dp(10),dp(12),dp(10));b.setOnClickListener(v->click.run());return b;}
    void action(LinearLayout p,String s,boolean primary,Runnable r){add(p,button(s,primary,r),48,10);}
    LinearLayout card(LinearLayout p){LinearLayout c=vertical();c.setBackground(box(WHITE,20,0));c.setElevation(dp(2));pad(c,17);add(p,c,-2,13);return c;}
    void pill(LinearLayout parent,String value,int color,int background){TextView t=text(value,11,color,true);t.setBackground(box(background,30,0));t.setPadding(dp(11),dp(6),dp(11),dp(6));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-2,-2);lp.bottomMargin=dp(10);parent.addView(t,lp);}
    void notice(LinearLayout p,String s,int color,int bg){TextView t=text(s,13,color,false);pad(t,13);t.setBackground(box(bg,10,0));add(p,t,-2,12);}
    String money(double n){return NumberFormat.getCurrencyInstance(new Locale("en","IN")).format(n);}
    void show(String next){
        calls.cancel();
        review.clear();page=next;root=vertical();root.setBackgroundColor(BG);setContentView(root);
        studio.header();
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setClipToPadding(false);body=vertical();body.setPadding(dp(16),dp(18),dp(16),dp(18));scroll.addView(body,new ScrollView.LayoutParams(-1,-2));root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        if(!next.equals("Home")){add(body,text(next,21,INK,true),-2,16);}
        switch(next){case "Review input":review.menu();break;case "Home":home();break;case "Analyze":analyzeForm(false);break;case "History":historyScreen();break;case "More":more();break;case "Journey intelligence":journey();forms.journeyInputs();break;case "Evidence & reports":reports();break;case "Community watch":community();break;case "TrustPay innovations":innovations();break;case "Settings":settings();break;case "Investigator workspace":if(BuildConfig.DEBUG && "analyst".equals(lab.role))lab.history();else forms.investigator();break;case "Admin console":if(BuildConfig.DEBUG && "admin".equals(lab.role))lab.open();else forms.admin();break;case "Login / registration":forms.login(false);break;case "Developer test setup":forms.developer();break;case "Proof of Purpose":if(lab.active())lab.invoice();else forms.proof();break;case "Trust Recovery":forms.appeal();break;case "Risk assessment":result();break;default:break;}
        studio.nav();
        if(studio.motion()&&!next.equals("Analysis and journey")&&!next.equals("Risk assessment")){
            body.setTranslationY(dp(6));body.animate().translationY(0).setDuration(185).start();
        }
    }
    final Lab lab=new Lab(this);
    void home(){studio.home();}
    void metric(LinearLayout p,String name,String value){LinearLayout c=vertical();pad(c,15);c.setBackground(box(WHITE,14,BORDER));c.addView(text(name,12,MUTED,true));c.addView(text(value,29,INK,true));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1);lp.setMargins(dp(3),0,dp(3),0);p.addView(c,lp);}
    void module(String code,String name,String status,Runnable click){LinearLayout line=row();pad(line,13);line.setBackground(box(WHITE,13,BORDER));TextView badge=text(code,13,TEAL,true);badge.setGravity(Gravity.CENTER);badge.setBackground(box(0xffe0f4ef,9,0));line.addView(badge,new LinearLayout.LayoutParams(dp(45),dp(45)));LinearLayout labels=vertical();labels.setPadding(dp(12),0,dp(8),0);labels.addView(text(name,15,INK,true));labels.addView(text(status,12,MUTED,false));line.addView(labels,new LinearLayout.LayoutParams(0,-2,1));line.addView(text("›",25,TEAL,true));line.setClickable(true);line.setFocusable(true);line.setContentDescription(name+", "+status);line.setOnClickListener(v->click.run());add(body,line,-2,10);}
    EditText field(LinearLayout p,String name,String hint,int type,int lines,int max){label(p,name);EditText e=new EditText(this);e.setTextSize(15*textScale);e.setTextColor(INK);e.setHintTextColor(MUTED);locale.hint(e,hint);e.setMinimumHeight(dp(simple?60:48));e.setInputType(type);e.setMinLines(lines);e.setSingleLine(lines==1);e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(max)});e.setBackground(box(BG,9,BORDER));e.setPadding(dp(12),dp(10),dp(12),dp(10));add(p,e,-2,14);return e;}
    Spinner spinner(LinearLayout p,String name,String[] options,int selected){
        label(p,name);Spinner s=new Spinner(this);
        ArrayAdapter<String> adapter=new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,options){
            private View item(int i){
                TextView t=text(options[i],15,INK,false);t.setMinimumHeight(dp(simple?58:48));
                t.setGravity(Gravity.CENTER_VERTICAL);pad(t,10);return t;
            }
            public View getView(int i,View old,ViewGroup parent){return item(i);}
            public View getDropDownView(int i,View old,ViewGroup parent){return item(i);}
        };
        s.setAdapter(adapter);s.setSelection(selected);
        if(name.equals("Input language"))s.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){
            public void onItemSelected(android.widget.AdapterView<?> v,View child,int position,long id){
                prefs.edit().putInt("analysis_language",position).apply();
            }
            public void onNothingSelected(android.widget.AdapterView<?> v){}
        });s.setBackground(box(BG,12,BORDER));add(p,s,48,14);return s;
    }

    void modelReview(JSONObject response){
        show("Model review");
        LinearLayout panel=card(body);
        if(response.has("summary")){
            title(panel,response.optString("summary"));
            paragraph(panel,response.optBoolean("pause")?"Pause and verify the request independently.":"Verify the recipient and purpose independently.");
        }
        title(panel,"Prototype signals");
        paragraph(panel,"Evidence only. No final decision.");
        notice(panel,Studio.SAFETY,INK,Studio.LILAC);
        for(String line:response.optString("review").split("\\n")){
            if(line.isEmpty()||line.startsWith("Synthetic training"))continue;
            if(line.startsWith("• "))notice(panel,line.substring(2),INK,Studio.LILAC);
            else if(line.contains("   ·   ")){
                String[] parts=line.split("   ·   ",2);lab.pair(panel,parts[0],parts[1]);
            }else if(line.contains(" — ")){
                String[] parts=line.split(" — ",2);lab.pair(panel,parts[0],parts[1]);
            }else paragraph(panel,line);
        }
        action(panel,"Review another input",true,()->show("Analyze"));
    }

    void save(JSONObject j){JSONArray next=new JSONArray().put(j);for(int i=0;i<Math.min(history.length(),49);i++)next.put(history.opt(i));history=next;prefs.edit().putString("history",history.toString()).apply();}
    void result(){if(latest==null){paragraph(body,"No result yet.");action(body,"Analyze a request",true,()->show("Analyze"));return;}JSONObject r=latest;String level=r.optString("risk_level","unknown");int color=(level.equals("high")||level.equals("critical"))?RED:level.equals("medium")?AMBER:TEAL;int back=(level.equals("high")||level.equals("critical"))?0xffffeeee:level.equals("medium")?0xfffff3d7:0xffe0f4ef;LinearLayout c=card(body);studio.gauge(c,r,true);add(c,text(r.optString("upi_id")+"   ·   "+money(r.optDouble("amount")),14,INK,true),-2,10);paragraph(c,"On-device rule-based analysis");
        title(c,"Why this score?");
        JSONArray reasons=r.optJSONArray("reason_codes");
        if(reasons!=null)for(int i=0;i<reasons.length();i++)notice(c,reasons.optString(i),INK,Studio.LILAC);
        title(c,"Missing evidence");
        for(String key:new String[]{"Identity","Scam journey","Scan QR","Reputation"})label(c,key);
        notice(c,Studio.SAFETY,color,back);
        action(c,"Read warning aloud",false,this::speak);action(c,"Verify independently",true,()->new AlertDialog.Builder(this).setTitle(tr("Verify independently")).setMessage(tr(Studio.SAFETY)).setPositiveButton("OK",null).show());action(c,"Cancel simulation",false,()->new AlertDialog.Builder(this).setTitle(tr("Cancel simulation")).setMessage(tr("No transfers. Use sample details only.")).setPositiveButton("OK",null).show());if(BuildConfig.DEBUG)action(c,"Incident reports",false,lab::open);}
    void historyScreen(){if(BuildConfig.DEBUG)studio.shortcut(10,"Cases and reports",()->{if(lab.encrypted==null)lab.open();else lab.history();});if(history.length()==0){LinearLayout c=card(body);title(c,"No request history yet");paragraph(c,"No transfers. Use sample details only.");action(c,"Analyze a request",true,()->show("Analyze"));return;}for(int i=0;i<history.length();i++){JSONObject r=history.optJSONObject(i);if(r==null)continue;LinearLayout c=card(body);pill(c,r.optString("risk_level").toUpperCase(Locale.ROOT)+" • "+r.optInt("risk_score")+"/100",TEAL,0xffe0f4ef);add(c,text(r.optString("upi_id"),17,INK,true),-2,4);paragraph(c,money(r.optDouble("amount"))+"  ·  "+r.optString("request_id"));action(c,"View assessment",false,()->{latest=r;show("Risk assessment");});}}
    void more(){module("R2","Journey intelligence","Illustrative relationship graph",()->show("Journey intelligence"));module("R3","Evidence & reports","Local incident draft",()->show("Evidence & reports"));module("◎","Community watch","Masked demo records",()->show("Community watch"));module("AI","TrustPay innovations","PTIN, FCE, TrustRadar and more",()->show("TrustPay innovations"));module("R4","Login / registration","Authentication placeholder",()->show("Login / registration"));module("R4","Investigator workspace","Role preview",()->show("Investigator workspace"));module("R4","Admin console","Role preview",()->show("Admin console"));module("R5","Settings","Language, roles, local API mode",()->show("Settings"));module("NFR","Developer test setup","Test parameters and expected security checks",()->show("Developer test setup"));action(body,"Replay onboarding",false,()->onboarding(0));}
    void journey(){LinearLayout c=card(body);pill(c,"ILLUSTRATIVE FIXTURE",TEAL,0xffe0f4ef);title(c,"Example escalation journey");String[] amounts={"₹10","₹100","₹500","₹15,000"};for(int i=0;i<amounts.length;i++){TextView node=text("Request "+(i+1)+"     "+amounts[i],17,i==3?RED:TEAL,true);node.setGravity(Gravity.CENTER);node.setBackground(box(i==3?0xffffeeee:0xffe0f4ef,12,0));add(c,node,55,4);if(i<amounts.length-1){TextView edge=text("↓  same fictional recipient",11,MUTED,false);edge.setGravity(Gravity.CENTER);add(c,edge,28,4);}}notice(c,"Graph connections are illustrative, not computed. Escalation alone does not establish fraud.",AMBER,0xfffff3d7);placeholderPage("R2 detection engine","Advanced relationship intelligence is pending.","NetworkX graph / bounded BFS","TF-IDF and cosine similarity","Escalation with corroboration","50 scam + 50 normal evaluation");}
    void community(){if(BuildConfig.DEBUG && lab.encrypted!=null){lab.community();return;}LinearLayout c=card(body);pill(c,"DEMO DATA",TEAL,0xffe0f4ef);title(c,"Masked report fixtures");notice(c,"re***@demo\nRefund claim · Illustrative, unverified",INK,0xfff1f5f7);notice(c,"fe***@demo\nFee request · Illustrative, unverified",INK,0xfff1f5f7);paragraph(c,"A report or risk score is not proof of guilt.");placeholderPage("Moderation","Community reporting is not connected.","Verified reports","Moderation and appeals","Server authorization");}
    void innovations(){if(BuildConfig.DEBUG){
            action(body,"Incident workspace",true,lab::open);
            action(body,"Community watch",false,lab::community);
            action(body,"Verify synthetic invoice",false,lab::invoice);
        }String[][] items={{"PTIN","Pre-transaction observations","Placeholder"},{"FCE","Payment intent contradictions","Basic demo"},{"TrustRadar","Relationship intelligence","Placeholder"},{"Proof of Purpose","Invoice signature verification","Placeholder"},{"Scam interruption","Independent verification or cancellation","Basic demo"},{"Trust Recovery","Appeal and review","Placeholder"}};for(String[] a:items){LinearLayout c=card(body);pill(c,a[2],TEAL,0xffe0f4ef);title(c,a[0]);paragraph(c,a[1]);if(a[0].equals("Proof of Purpose"))action(c,"Open invoice preview",false,()->show("Proof of Purpose"));if(a[0].equals("Trust Recovery"))action(c,"Open appeal form",false,()->show("Trust Recovery"));}}
    void placeholderPage(String name,String description,String...items){LinearLayout c=card(body);pill(c,"PLACEHOLDER",MUTED,0xffe9eff3);title(c,name);paragraph(c,description);for(String item:items)notice(c,"○  "+item+"\n     Not connected",INK,0xfff1f5f7);}
    void placeholderDialog(String name,String desc){new AlertDialog.Builder(this).setTitle(name+" — placeholder").setMessage(desc).setPositiveButton("OK",null).show();}
    int languageIndex(){for(int i=0;i<langCodes.length;i++)if(lang.equals(langCodes[i]))return i;return 0;}
    void speak(){
        if(!voiceEnabled){Toast.makeText(this,tr("Enable voice warnings"),Toast.LENGTH_LONG).show();return;}
        Locale requested=new Locale(lang,"IN");
        if(!ttsReady||tts==null||tts.setLanguage(requested)<0||tts.getVoice()==null||
            !tts.getVoice().getLocale().getLanguage().equals(lang)){
            Toast.makeText(this,tr("Install this voice in Android speech settings. Read the warning above."),Toast.LENGTH_LONG).show();return;
        }
        tts.setSpeechRate(speechRate);
        if(tts.speak(tr(Studio.SAFETY),TextToSpeech.QUEUE_FLUSH,null,"trustpay-warning")==TextToSpeech.ERROR)
            Toast.makeText(this,tr("Install this voice in Android speech settings. Read the warning above."),Toast.LENGTH_LONG).show();
    }
    void analyzeForm(boolean sample){ forms.analyze(sample); }
    void reports(){ forms.reports(); }
    void settings(){ forms.settings(); }
    @Override protected void onActivityResult(int requestCode,int resultCode,android.content.Intent data){ super.onActivityResult(requestCode,resultCode,data); if(requestCode==7373){if(resultCode==RESULT_OK)lab.export(data);return;} review.result(requestCode,resultCode,data); if(forms!=null)forms.onActivityResult(requestCode,resultCode,data); }
    void onboarding(int step){String[] titles={"Welcome to TrustPay","Analyze a fictional UPI request","Read the risk explanation","Choose a safe next step"};String[] descriptions={"Your native Android demo. No payments or banking access.","Use the native Analyze form, or load the sample refund scam.","Review matched rules and missing evidence. A low score does not guarantee safety.","Verify independently or cancel the simulation. Explore reporting and other placeholder modules in More."};AlertDialog.Builder d=new AlertDialog.Builder(this).setTitle((step+1)+" / 4  ·  "+titles[step]).setMessage(descriptions[step]).setNegativeButton("Close",null).setPositiveButton(step==3?"Finish":"Next",(dialog,w)->{if(step<3)onboarding(step+1);});if(step>0)d.setNeutralButton("Back",(dialog,w)->onboarding(step-1));d.show();}
}
