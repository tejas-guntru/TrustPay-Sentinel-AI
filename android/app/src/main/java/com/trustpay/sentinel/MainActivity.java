package com.trustpay.sentinel;

import android.app.Activity;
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
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.text.NumberFormat;
import java.util.Locale;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;

/** Native Android UI. No browser or WebView. All data is synthetic. */
public class MainActivity extends Activity {
    static final int NAVY=0xff0b2132, TEAL=0xff087e74, MINT=0xff42dec3, BG=0xfff1f5f7, INK=0xff172d3f, MUTED=0xff607486, BORDER=0xffdce6e9, WHITE=Color.WHITE, AMBER=0xff805806, RED=0xffa52c34;
    final ExecutorService workers = Executors.newSingleThreadExecutor();
    SharedPreferences prefs;
    JSONArray history = new JSONArray();
    JSONObject latest;
    LinearLayout root, body;
    String page="Home", role="User", lang="en", draft="";
    boolean backendMode=false, ttsReady=false; boolean voiceEnabled=true; float speechRate=1.0f; float textScale=1.0f; InputForms forms;
    TextToSpeech tts;
    final String[] languages={"English", "తెలుగు", "हिन्दी"};
    final String[] langCodes={"en", "te", "hi"};
    final String[] warnings={"Stop and independently verify the request before paying. This is not proof of fraud or safety.","చెల్లించే ముందు ఆగి, అభ్యర్థనను స్వతంత్రంగా ధృవీకరించండి. ఇది మోసం లేదా భద్రతకు రుజువు కాదు.","भुगतान से पहले रुकें और अनुरोध की स्वतंत्र रूप से पुष्टि करें। यह धोखाधड़ी या सुरक्षा का प्रमाण नहीं है।"};

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs=getSharedPreferences("trustpay_demo", MODE_PRIVATE);
        try {history=new JSONArray(prefs.getString("history","[]"));} catch(Exception ignored){}
        lang=prefs.getString("language","en"); backendMode=prefs.getBoolean("backend",false);
        voiceEnabled=prefs.getBoolean("voice",true); speechRate=prefs.getFloat("speechRate",1.0f); textScale=prefs.getFloat("textScale",1.0f); forms=new InputForms(this); tts=new TextToSpeech(this,status->ttsReady=status==TextToSpeech.SUCCESS);
        show("Home");
    }
    @Override protected void onDestroy(){super.onDestroy();workers.shutdownNow();if(tts!=null)tts.shutdown();}
    @Override public void onBackPressed(){if(!page.equals("Home"))show("Home");else super.onBackPressed();}
    int dp(float n){return (int)(getResources().getDisplayMetrics().density*n+.5f);}
    GradientDrawable box(int color,int radius,int border){GradientDrawable b=new GradientDrawable();b.setColor(color);b.setCornerRadius(dp(radius));if(border!=0)b.setStroke(dp(1),border);return b;}
    LinearLayout vertical(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    TextView text(String value,int size,int color,boolean bold){TextView t=new TextView(this);t.setText(value);t.setTextSize(size*textScale);t.setTextColor(color);t.setFontFeatureSettings("kern");t.setLineSpacing(dp(2),1.0f);if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
    void add(LinearLayout parent,View v,int h,int margin){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,h<0?h:dp(h));lp.setMargins(0,0,0,dp(margin));parent.addView(v,lp);}
    void pad(View v,int p){v.setPadding(dp(p),dp(p),dp(p),dp(p));}
    void label(LinearLayout p,String s){add(p,text(s,12,MUTED,true),-2,5);}
    void paragraph(LinearLayout p,String s){add(p,text(s,14,MUTED,false),-2,12);}
    void title(LinearLayout p,String s){add(p,text(s,18,INK,true),-2,12);}
    Button button(String s,boolean primary,Runnable click){Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setTextSize(14*textScale);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);b.setTextColor(primary?WHITE:TEAL);b.setBackgroundTintList(null);b.setBackground(box(primary?TEAL:WHITE,10,primary?0:BORDER));b.setMinimumHeight(dp(48));b.setPadding(dp(12),dp(10),dp(12),dp(10));b.setOnClickListener(v->click.run());return b;}
    void action(LinearLayout p,String s,boolean primary,Runnable r){add(p,button(s,primary,r),48,10);}
    LinearLayout card(LinearLayout p){LinearLayout c=vertical();c.setBackground(box(WHITE,16,BORDER));pad(c,16);add(p,c,-2,13);return c;}
    void pill(LinearLayout parent,String value,int color,int background){TextView t=text(value,11,color,true);t.setBackground(box(background,30,0));t.setPadding(dp(11),dp(6),dp(11),dp(6));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-2,-2);lp.bottomMargin=dp(10);parent.addView(t,lp);}
    void notice(LinearLayout p,String s,int color,int bg){TextView t=text(s,13,color,false);pad(t,13);t.setBackground(box(bg,10,0));add(p,t,-2,12);}
    String money(double n){return NumberFormat.getCurrencyInstance(new Locale("en","IN")).format(n);}
    void show(String next){
        page=next;root=vertical();root.setBackgroundColor(BG);setContentView(root);
        LinearLayout header=row();header.setBackgroundColor(NAVY);header.setPadding(dp(17),dp(13),dp(17),dp(13));
        TextView shield=text("✓",22,NAVY,true);shield.setGravity(Gravity.CENTER);shield.setBackground(box(MINT,12,0));header.addView(shield,new LinearLayout.LayoutParams(dp(40),dp(40)));
        LinearLayout name=vertical();name.setPadding(dp(10),0,0,0);name.addView(text("TrustPay Sentinel",18,WHITE,true));name.addView(text("AI  •  Synthetic demo",11,0xffa8c3cb,false));header.addView(name,new LinearLayout.LayoutParams(0,-2,1));
        TextView profile=text(role.substring(0,1),16,MINT,true);profile.setContentDescription("Current demo role: "+role);profile.setGravity(Gravity.CENTER);profile.setBackground(box(0xff124a4b,20,0));header.addView(profile,new LinearLayout.LayoutParams(dp(38),dp(38)));profile.setOnClickListener(v->show("Settings"));add(root,header,-2,0);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setClipToPadding(false);body=vertical();body.setPadding(dp(16),dp(18),dp(16),dp(18));scroll.addView(body,new ScrollView.LayoutParams(-1,-2));root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        if(!next.equals("Home")){add(body,text(next,25,INK,true),-2,16);}
        switch(next){case "Home":home();break;case "Analyze":analyzeForm(false);break;case "History":historyScreen();break;case "More":more();break;case "Journey intelligence":journey();forms.journeyInputs();break;case "Evidence & reports":reports();break;case "Community watch":community();break;case "TrustPay innovations":innovations();break;case "Settings":settings();break;case "Investigator workspace":forms.investigator();break;case "Admin console":forms.admin();break;case "Login / registration":forms.login(false);break;case "Developer test setup":forms.developer();break;case "Proof of Purpose":forms.proof();break;case "Trust Recovery":forms.appeal();break;case "Risk assessment":result();break;default:break;}
        LinearLayout footer=row();footer.setBackgroundColor(WHITE);footer.setPadding(dp(4),dp(5),dp(4),dp(5));String[] tabs={"Home","Analyze","History","More"};String[] icons={"⌂","⊕","◷","☰"};for(int i=0;i<tabs.length;i++){String tab=tabs[i];boolean selected=next.equals(tab)||(tab.equals("More")&&!next.equals("Home")&&!next.equals("Analyze")&&!next.equals("History")&&!next.equals("Risk assessment"))||(tab.equals("Analyze")&&next.equals("Risk assessment"));LinearLayout item=vertical();item.setGravity(Gravity.CENTER);item.setPadding(dp(3),dp(5),dp(3),dp(5));if(selected)item.setBackground(box(0xffe0f4ef,12,0));TextView icon=text(icons[i],22,selected?TEAL:MUTED,true);icon.setGravity(Gravity.CENTER);TextView caption=text(tab,11,selected?TEAL:MUTED,selected);caption.setGravity(Gravity.CENTER);item.addView(icon);item.addView(caption);item.setContentDescription(tab);item.setFocusable(true);item.setClickable(true);item.setOnClickListener(v->show(tab));footer.addView(item,new LinearLayout.LayoutParams(0,dp(61),1));}add(root,footer,-2,0);
    }
    void home(){
        add(body,text("YOUR PROTECTION WORKSPACE",11,TEAL,true),-2,7);add(body,text("Investigate before you pay.",27,INK,true),-2,8);paragraph(body,"Check a fictional UPI request before any simulated payment.");
        LinearLayout hero=vertical();GradientDrawable grad=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{NAVY,0xff125f59});grad.setCornerRadius(dp(18));hero.setBackground(grad);pad(hero,20);pill(hero,backendMode?"LOCAL API MODE":"OFFLINE DEMO MODE",0xff0c423e,0xffb9f4e8);add(hero,text("Check a payment request",25,WHITE,true),-2,8);add(hero,text("Understand payment intent, suspicious language and missing evidence.",14,0xffc7e1e0,false),-2,18);Button start=button("Analyze request  →",true,()->show("Analyze"));start.setBackground(box(MINT,11,0));start.setTextColor(NAVY);add(hero,start,49,10);Button sample=button("Try a sample scam",false,()->{show("Analyze");body.removeAllViews();add(body,text("Analyze",25,INK,true),-2,16);analyzeForm(true);});sample.setBackground(box(0xff205756,11,0xff4d8583));sample.setTextColor(WHITE);add(hero,sample,48,0);add(body,hero,-2,15);
        int high=0;for(int i=0;i<history.length();i++){JSONObject j=history.optJSONObject(i);if(j!=null&&"high".equals(j.optString("risk_level")))high++;}LinearLayout metrics=row();metric(metrics,"Analyzed",String.valueOf(history.length()));metric(metrics,"High-risk flags",String.valueOf(high));add(body,metrics,-2,15);
        title(body,"Protection modules");module("R1", "Payment request analysis", "Basic rule demo",()->show("Analyze"));module("R2", "Journey intelligence", "Graph placeholder",()->show("Journey intelligence"));module("R3", "Evidence and reporting", "Draft / placeholder",()->show("Evidence & reports"));module("R4", "Security and roles", "Role preview",()->show("Login / registration"));module("R5", "Language and voice", "Warning preview",()->show("Settings"));module("NFR", "Testing and deployment", "Pending measured targets",()->show("More"));notice(body,"Fictional data only. Never share actual credentials, UPI PINs or OTPs.",AMBER,0xfffff3d7);
    }
    void metric(LinearLayout p,String name,String value){LinearLayout c=vertical();pad(c,15);c.setBackground(box(WHITE,14,BORDER));c.addView(text(name,12,MUTED,true));c.addView(text(value,29,INK,true));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1);lp.setMargins(dp(3),0,dp(3),0);p.addView(c,lp);}
    void module(String code,String name,String status,Runnable click){LinearLayout line=row();pad(line,13);line.setBackground(box(WHITE,13,BORDER));TextView badge=text(code,13,TEAL,true);badge.setGravity(Gravity.CENTER);badge.setBackground(box(0xffe0f4ef,9,0));line.addView(badge,new LinearLayout.LayoutParams(dp(45),dp(45)));LinearLayout labels=vertical();labels.setPadding(dp(12),0,dp(8),0);labels.addView(text(name,15,INK,true));labels.addView(text(status,12,MUTED,false));line.addView(labels,new LinearLayout.LayoutParams(0,-2,1));line.addView(text("›",25,TEAL,true));line.setClickable(true);line.setFocusable(true);line.setContentDescription(name+", "+status);line.setOnClickListener(v->click.run());add(body,line,-2,10);}
    EditText field(LinearLayout p,String name,String hint,int type,int lines,int max){label(p,name);EditText e=new EditText(this);e.setTextSize(15*textScale);e.setTextColor(INK);e.setHintTextColor(0xff84929c);e.setHint(hint);e.setInputType(type);e.setMinLines(lines);e.setSingleLine(lines==1);e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(max)});e.setBackground(box(0xfffafcfd,9,BORDER));e.setPadding(dp(12),dp(10),dp(12),dp(10));add(p,e,-2,14);return e;}
    Spinner spinner(LinearLayout p,String name,String[] options,int selected){label(p,name);Spinner s=new Spinner(this);ArrayAdapter<String> a=new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,options);s.setAdapter(a);s.setSelection(selected);s.setBackground(box(0xfffafcfd,9,BORDER));s.setPadding(dp(10),0,dp(10),0);add(p,s,48,14);return s;}
    JSONObject analyzeBackend(String upi,double amount,String note,String intent,String context)throws Exception{String base=prefs.getString("api_host","10.0.2.2");if(!base.equals("10.0.2.2")&&!base.equals("127.0.0.1"))throw new IllegalArgumentException("Local API only");HttpURLConnection connection=(HttpURLConnection)new URL("http://"+base+":8000/api/analyze").openConnection();try{connection.setRequestMethod("POST");connection.setConnectTimeout(4000);connection.setReadTimeout(5000);connection.setRequestProperty("Content-Type","application/json");connection.setDoOutput(true);JSONObject input=new JSONObject().put("upi_id",upi).put("amount",amount).put("note",note).put("intent",intent).put("context",context);try(OutputStream stream=connection.getOutputStream()){stream.write(input.toString().getBytes(StandardCharsets.UTF_8));}if(connection.getResponseCode()!=200)throw new Exception("API response error");try(InputStream stream=connection.getInputStream()){java.io.ByteArrayOutputStream bytes=new java.io.ByteArrayOutputStream();byte[] buffer=new byte[4096];int count;while((count=stream.read(buffer))!=-1)bytes.write(buffer,0,count);return new JSONObject(bytes.toString("UTF-8")).put("source","Local FastAPI starter rules");}}finally{connection.disconnect();}}
    void save(JSONObject j){JSONArray next=new JSONArray().put(j);for(int i=0;i<Math.min(history.length(),49);i++)next.put(history.opt(i));history=next;prefs.edit().putString("history",history.toString()).apply();}
    void result(){if(latest==null){paragraph(body,"No result yet.");action(body,"Analyze a request",true,()->show("Analyze"));return;}JSONObject r=latest;String level=r.optString("risk_level","unknown");int color=level.equals("high")?RED:level.equals("medium")?AMBER:TEAL;int back=level.equals("high")?0xffffeeee:level.equals("medium")?0xfffff3d7:0xffe0f4ef;LinearLayout c=card(body);pill(c,"ILLUSTRATIVE RISK — "+level.toUpperCase(Locale.ROOT),color,back);add(c,text(r.optInt("risk_score")+" / 100",42,color,true),-2,8);TextView bar=text("",1,color,false);bar.setBackground(box(color,4,0));LinearLayout.LayoutParams barParams=new LinearLayout.LayoutParams(Math.max(dp(2),(int)((getResources().getDisplayMetrics().widthPixels-dp(68))*r.optInt("risk_score")/100.0)),dp(7));barParams.bottomMargin=dp(15);c.addView(bar,barParams);add(c,text(r.optString("upi_id")+"   ·   "+money(r.optDouble("amount")),14,INK,true),-2,10);paragraph(c,r.optString("source")+" · Score is not a fraud probability.");if(r.has("request_source")){paragraph(c,"Source: "+r.optString("request_source")+" · Intent: "+r.optString("intent_choice")+" · Selected supporting files: "+r.optInt("supporting_files_selected")+" (not analyzed)");}title(c,"Why this score?");JSONArray reasons=r.optJSONArray("reasons");if(reasons!=null)for(int i=0;i<reasons.length();i++)notice(c,reasons.optString(i),INK,0xfff1f5f7);title(c,"Missing evidence");JSONArray missing=r.optJSONArray("missing_data");if(missing!=null)for(int i=0;i<missing.length();i++)paragraph(c,"• "+missing.optString(i));notice(c,r.optString("recommended_action")+"\n\n"+warnings[languageIndex()],color,back);action(c,"Read warning aloud",false,this::speak);action(c,"Verify independently",true,()->new AlertDialog.Builder(this).setTitle("Independent verification").setMessage("You selected independent verification. No money has moved.").setPositiveButton("OK",null).show());action(c,"Cancel simulation",false,()->new AlertDialog.Builder(this).setTitle("Simulation cancelled").setMessage("No payment has been made.").setPositiveButton("OK",null).show());action(c,"Create complaint draft",false,()->{draft="SYNTHETIC INCIDENT — DO NOT SUBMIT\nRequest ID: "+r.optString("request_id")+"\nUPI: "+r.optString("upi_id")+"\nAmount: "+money(r.optDouble("amount"))+"\nSignals: "+r.optJSONArray("reasons");show("Evidence & reports");});}
    void historyScreen(){if(history.length()==0){LinearLayout c=card(body);title(c,"No request history yet");paragraph(c,"Your synthetic analyses will be saved on this device.");action(c,"Analyze a request",true,()->show("Analyze"));return;}for(int i=0;i<history.length();i++){JSONObject r=history.optJSONObject(i);if(r==null)continue;LinearLayout c=card(body);pill(c,r.optString("risk_level").toUpperCase(Locale.ROOT)+" • "+r.optInt("risk_score")+"/100",TEAL,0xffe0f4ef);add(c,text(r.optString("upi_id"),17,INK,true),-2,4);paragraph(c,money(r.optDouble("amount"))+"  ·  "+r.optString("request_id"));action(c,"View assessment",false,()->{latest=r;show("Risk assessment");});}}
    void more(){module("R2","Journey intelligence","Illustrative relationship graph",()->show("Journey intelligence"));module("R3","Evidence & reports","Local incident draft",()->show("Evidence & reports"));module("◎","Community watch","Masked demo records",()->show("Community watch"));module("AI","TrustPay innovations","PTIN, FCE, TrustRadar and more",()->show("TrustPay innovations"));module("R4","Login / registration","Authentication placeholder",()->show("Login / registration"));module("R4","Investigator workspace","Role preview",()->show("Investigator workspace"));module("R4","Admin console","Role preview",()->show("Admin console"));module("R5","Settings","Language, roles, local API mode",()->show("Settings"));module("NFR","Developer test setup","Test parameters and expected security checks",()->show("Developer test setup"));action(body,"Replay onboarding",false,()->onboarding(0));}
    void journey(){LinearLayout c=card(body);pill(c,"ILLUSTRATIVE FIXTURE",TEAL,0xffe0f4ef);title(c,"Example escalation journey");String[] amounts={"₹10","₹100","₹500","₹15,000"};for(int i=0;i<amounts.length;i++){TextView node=text("Request "+(i+1)+"     "+amounts[i],17,i==3?RED:TEAL,true);node.setGravity(Gravity.CENTER);node.setBackground(box(i==3?0xffffeeee:0xffe0f4ef,12,0));add(c,node,55,4);if(i<amounts.length-1){TextView edge=text("↓  same fictional recipient",11,MUTED,false);edge.setGravity(Gravity.CENTER);add(c,edge,28,4);}}notice(c,"Graph connections are illustrative, not computed. Escalation alone does not establish fraud.",AMBER,0xfffff3d7);placeholderPage("R2 detection engine","Advanced relationship intelligence is pending.","NetworkX graph / bounded BFS","TF-IDF and cosine similarity","Escalation with corroboration","50 scam + 50 normal evaluation");}
    void community(){LinearLayout c=card(body);pill(c,"DEMO DATA",TEAL,0xffe0f4ef);title(c,"Masked report fixtures");notice(c,"re***@demo\nRefund claim · Illustrative, unverified",INK,0xfff1f5f7);notice(c,"fe***@demo\nFee request · Illustrative, unverified",INK,0xfff1f5f7);paragraph(c,"A report or risk score is not proof of guilt.");placeholderPage("Moderation","Community reporting is not connected.","Verified reports","Moderation and appeals","Server authorization");}
    void innovations(){String[][] items={{"PTIN","Pre-transaction observations","Placeholder"},{"FCE","Payment intent contradictions","Basic demo"},{"TrustRadar","Relationship intelligence","Placeholder"},{"Proof of Purpose","Invoice signature verification","Placeholder"},{"Scam interruption","Independent verification or cancellation","Basic demo"},{"Trust Recovery","Appeal and review","Placeholder"}};for(String[] a:items){LinearLayout c=card(body);pill(c,a[2],TEAL,0xffe0f4ef);title(c,a[0]);paragraph(c,a[1]);if(a[0].equals("Proof of Purpose"))action(c,"Open invoice preview",false,()->show("Proof of Purpose"));if(a[0].equals("Trust Recovery"))action(c,"Open appeal form",false,()->show("Trust Recovery"));}}
    void placeholderPage(String name,String description,String...items){LinearLayout c=card(body);pill(c,"PLACEHOLDER",MUTED,0xffe9eff3);title(c,name);paragraph(c,description);for(String item:items)notice(c,"○  "+item+"\n     Not connected",INK,0xfff1f5f7);}
    void placeholderDialog(String name,String desc){new AlertDialog.Builder(this).setTitle(name+" — placeholder").setMessage(desc).setPositiveButton("OK",null).show();}
    int languageIndex(){for(int i=0;i<langCodes.length;i++)if(lang.equals(langCodes[i]))return i;return 0;}
    void speak(){if(!voiceEnabled){Toast.makeText(this,"Voice warnings are disabled. Enable them in Settings.",Toast.LENGTH_LONG).show();return;}int i=languageIndex();if(!ttsReady||tts==null){Toast.makeText(this,"Voice unavailable. Read the warning text.",Toast.LENGTH_LONG).show();return;}int available=tts.setLanguage(new Locale(lang,"IN"));if(available<0){Toast.makeText(this,"No matching voice installed. Read the warning text.",Toast.LENGTH_LONG).show();return;}tts.setSpeechRate(speechRate);tts.speak(warnings[i],TextToSpeech.QUEUE_FLUSH,null,"trustpay-warning");}
    void analyzeForm(boolean sample){ forms.analyze(sample); }
    void reports(){ forms.reports(); }
    void settings(){ forms.settings(); }
    @Override protected void onActivityResult(int requestCode,int resultCode,android.content.Intent data){ super.onActivityResult(requestCode,resultCode,data); if(forms!=null)forms.onActivityResult(requestCode,resultCode,data); }
    void onboarding(int step){String[] titles={"Welcome to TrustPay","Analyze a fictional UPI request","Read the risk explanation","Choose a safe next step"};String[] descriptions={"Your native Android demo. No payments or banking access.","Use the native Analyze form, or load the sample refund scam.","Review matched rules and missing evidence. A low score does not guarantee safety.","Verify independently or cancel the simulation. Explore reporting and other placeholder modules in More."};AlertDialog.Builder d=new AlertDialog.Builder(this).setTitle((step+1)+" / 4  ·  "+titles[step]).setMessage(descriptions[step]).setNegativeButton("Close",null).setPositiveButton(step==3?"Finish":"Next",(dialog,w)->{if(step<3)onboarding(step+1);});if(step>0)d.setNeutralButton("Back",(dialog,w)->onboarding(step-1));d.show();}
}



