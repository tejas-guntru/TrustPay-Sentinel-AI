package com.trustpay.sentinel;

import android.animation.ValueAnimator;
import android.graphics.*;
import android.graphics.drawable.*;
import android.view.*;
import android.widget.*;
import android.os.Build;
import java.util.*;
import org.json.*;
import static com.trustpay.sentinel.MainActivity.*;

final class Studio {
    static final int VIOLET=0xff7355d8, LILAC=0xffede9fe, GREEN=0xff16866b, DANGER=0xffdc3545;
    static final String SAFETY="Pause and verify the recipient independently before paying. This score cannot guarantee safety.";
    final MainActivity a;
    Studio(MainActivity a){this.a=a;}
    int dp(int d){return a.dp(d);}
    boolean motion(){return Build.VERSION.SDK_INT>=26?ValueAnimator.areAnimatorsEnabled():
        android.provider.Settings.Global.getFloat(a.getContentResolver(),"animator_duration_scale",1)>0;}
    static int color(String level){
        switch(level.toLowerCase(Locale.ROOT)){
            case "critical":return DANGER;
            case "high":return 0xffb33e16;
            case "medium":return 0xff956409;
            case "low":return GREEN;
            default:return MUTED;
        }
    }
    class Glyph extends View {
        final int id,col;
        Glyph(int id,int col){super(a);this.id=id;this.col=col;setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);}
        protected void onDraw(Canvas c){
            c.scale(getWidth()/24f,getHeight()/24f);
            Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);p.setStyle(Paint.Style.STROKE);p.setColor(col);
            p.setStrokeWidth(1.8f);p.setStrokeCap(Paint.Cap.ROUND);p.setStrokeJoin(Paint.Join.ROUND);
            Path q=new Path();
            switch(id){
            case 0:q.moveTo(3,10);q.lineTo(12,3);q.lineTo(21,10);q.lineTo(21,21);q.lineTo(15,21);q.lineTo(15,14);q.lineTo(9,14);q.lineTo(9,21);q.lineTo(3,21);q.close();break;
            case 1:c.drawCircle(10,10,7,p);c.drawLine(15,15,21,21,p);break;
            case 2:c.drawCircle(12,12,9,p);c.drawLine(12,6,12,12,p);c.drawLine(12,12,16,14,p);break;
            case 3:c.drawCircle(12,12,6,p);c.drawCircle(12,12,2,p);for(int i=0;i<8;i++){c.drawLine(12,3,12,5,p);c.rotate(45,12,12);}break;
            case 4:for(int i:new int[]{3,14})for(int j:new int[]{3,14})c.drawRoundRect(i,j,i+7,j+7,1,1,p);break;
            case 5:c.drawRoundRect(3,4,21,18,4,4,p);c.drawLine(9,18,6,21,p);c.drawLine(8,9,16,9,p);c.drawLine(8,13,12,13,p);break;
            case 6:c.drawRoundRect(9,2,15,14,3,3,p);c.drawArc(5,4,19,18,0,180,false,p);c.drawLine(12,18,12,22,p);break;
            case 7:c.drawRoundRect(5,3,19,21,2,2,p);for(int i=8;i<18;i+=4)c.drawLine(9,i,15,i,p);break;
            case 8:c.drawCircle(12,8,4,p);c.drawArc(4,15,20,29,185,170,false,p);break;
            case 9:for(int i=4;i<=20;i+=8)c.drawCircle(i,i==12?6:17,2.4f,p);c.drawLine(6,15,10,8,p);c.drawLine(14,8,18,15,p);break;
            case 10:c.drawRoundRect(4,10,20,21,3,3,p);c.drawArc(7,2,17,17,180,180,false,p);c.drawLine(12,14,12,17,p);break;
            default:q.moveTo(12,2);q.lineTo(21,6);q.quadTo(21,18,12,22);q.quadTo(3,18,3,6);q.close();c.drawLine(8,12,11,15,p);c.drawLine(11,15,16,9,p);
            }
            c.drawPath(q,p);
        }
    }
    void icon(LinearLayout parent,int id,int color,int size){parent.addView(new Glyph(id,color),dp(size),dp(size));}
    void tap(View v,Runnable fn){
        v.setFocusable(true);v.setOnClickListener(x->fn.run());
        v.setForeground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x227355d8),null,a.box(WHITE,16,0)));
    }
    void header(){
        LinearLayout h=a.row();h.setPadding(dp(18),dp(6),dp(12),dp(6));h.setBackgroundColor(WHITE);
        icon(h,11,VIOLET,27);
        TextView title=a.text("TrustPay",19,INK,true);title.setPadding(dp(7),0,0,0);
        h.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        TextView locale=a.text("",14,TEAL,true);locale.setGravity(Gravity.CENTER);locale.setMinHeight(dp(48));locale.setMinWidth(dp(66));
        Runnable update=()->{locale.setText(a.lang.toUpperCase(Locale.ROOT)+"  ▾");locale.setContentDescription(a.tr("Language")+" "+a.languages[a.languageIndex()]);};
        locale.setTag(update);update.run();tap(locale,a.locale::choose);h.addView(locale);
        LinearLayout profile=a.row();profile.setGravity(Gravity.CENTER);icon(profile,8,TEAL,22);
        profile.setBackground(a.box(LILAC,24,0));Runnable desc=()->profile.setContentDescription(a.tr("Profile"));profile.setTag(desc);desc.run();
        tap(profile,()->{if(BuildConfig.DEBUG)a.lab.open();else a.show("Settings");});h.addView(profile,dp(48),dp(48));
        a.add(a.root,h,-2,0);
    }
    void nav(){
        LinearLayout bar=a.row();bar.setGravity(Gravity.CENTER);bar.setBackgroundColor(WHITE);bar.setElevation(dp(8));
        int i=0;
        for(String name:new String[]{"Home","Analyze","History","Settings"}){
            boolean selected=name.equals(a.page)||name.equals("Analyze")&&Arrays.asList("Risk assessment","Review input","Analysis and journey").contains(a.page);
            LinearLayout v=a.vertical();v.setGravity(Gravity.CENTER);v.setPadding(0,dp(9),0,dp(8));
            LinearLayout shape=a.row();shape.setGravity(Gravity.CENTER);
            if(selected)shape.setBackground(a.box(LILAC,16,0));
            icon(shape,i++,selected?TEAL:MUTED,21);v.addView(shape,dp(52),dp(30));
            TextView t=a.text(name,11,selected?TEAL:MUTED,selected);t.setGravity(Gravity.CENTER);v.addView(t);
            v.setSelected(selected);tap(v,()->a.show(name));bar.addView(v,new LinearLayout.LayoutParams(0,-2,1));
        }
        a.add(a.root,bar,-2,0);
    }
    class Gauge extends View{
        float value;
        final Integer score;
        final int tint;
        Gauge(Integer score,int tint){
            super(a);this.score=score;this.tint=tint;
            if(score==null)return;
            if(!motion()){value=score;return;}
            ValueAnimator anim=ValueAnimator.ofFloat(0,score);anim.setDuration(220);
            anim.addUpdateListener(v->{value=(float)v.getAnimatedValue();invalidate();});anim.start();
        }
        protected void onDraw(Canvas c){
            float r=Math.min(getWidth(),getHeight())*.5f;
            c.translate(getWidth()/2f,getHeight()/2f);
            Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);p.setStrokeCap(Paint.Cap.ROUND);
            p.setStrokeWidth(r*.115f);p.setStyle(Paint.Style.STROKE);p.setColor(LILAC);
            float m=r*.87f;c.drawCircle(0,0,m,p);p.setColor(tint);c.drawArc(-m,-m,m,m,-90,value*3.6f,false,p);
            p.setStyle(Paint.Style.FILL);p.setColor(INK);p.setTextAlign(Paint.Align.CENTER);p.setTypeface(Typeface.DEFAULT_BOLD);
            p.setTextSize(r*.64f);c.drawText(score==null?"—":score.toString(),0,r*.13f,p);
            p.setColor(MUTED);p.setTextSize(r*.22f);if(score!=null)c.drawText("/ 100",0,r*.48f,p);
        }
    }
    void gauge(LinearLayout box,JSONObject r,boolean local){
        String k=local?"risk_score":"score";Integer score=r.isNull(k)?null:Integer.valueOf(r.optInt(k));
        String level=score==null?"Unknown":r.optString(local?"risk_level":"level","Unknown");
        LinearLayout row=a.row();int size=a.getResources().getConfiguration().screenWidthDp<360?98:122;
        Gauge ring=new Gauge(score,color(level));ring.setContentDescription(score==null?a.tr("Unknown"):score+" / 100");
        row.addView(ring,dp(size),dp(size));LinearLayout right=a.vertical();right.setPadding(dp(16),0,0,0);
        a.label(right,"Risk index");a.add(right,a.text(level,21,INK,true),-2,4);
        a.label(right,local?"Offline":"Demo");row.addView(right,new LinearLayout.LayoutParams(0,-2,1));a.add(box,row,-2,12);
    }
    void tile(LinearLayout row,int id,String name,Runnable action){
        LinearLayout v=a.vertical();v.setGravity(Gravity.CENTER);v.setPadding(dp(3),dp(12),dp(3),dp(10));
        LinearLayout circle=a.row();circle.setGravity(Gravity.CENTER);circle.setBackground(a.box(id%2==0?LILAC:0xffe1f6ef,16,0));
        icon(circle,id,id%2==0?TEAL:0xff11765c,22);v.addView(circle,dp(42),dp(42));
        TextView t=a.text(name,12,INK,true);t.setGravity(Gravity.CENTER);t.setPadding(0,dp(6),0,0);v.addView(t);
        tap(v,action);row.addView(v,new LinearLayout.LayoutParams(0,-2,1));
    }
    void shortcut(int id,String title,Runnable action){
        LinearLayout r=a.row();r.setBackground(a.box(WHITE,18,0));a.pad(r,16);icon(r,id,VIOLET,24);
        TextView t=a.text(title,15,INK,true);t.setPadding(dp(14),0,0,0);r.addView(t,new LinearLayout.LayoutParams(0,-2,1));
        r.addView(a.text("›",22,TEAL,true));tap(r,action);a.add(a.body,r,-2,9);
    }
    void home(){
        LinearLayout top=a.row();top.addView(a.text("Payment safety",20,INK,true),new LinearLayout.LayoutParams(0,-2,1));
        TextView status=a.text(a.backendMode||a.lab.encrypted!=null?"Checking connection":"Offline",12,MUTED,true);top.addView(status);a.add(a.body,top,-2,14);
        if(a.backendMode||a.lab.encrypted!=null) new Thread(()->{
            boolean ok=false;
            try{new com.trustpay.sentinel.network.ApiClient(a.lab.encrypted!=null?"http://127.0.0.1:8000":a.forms.endpoint(),BuildConfig.DEBUG).check();ok=true;}catch(Exception ignored){}
            String label=ok?"Connected":"Offline";a.runOnUiThread(()->a.locale.bind(status,label));
        }).start();
        LinearLayout hero=a.card(a.body);hero.setBackground(a.box(TEAL,24,0));a.pad(hero,20);
        LinearLayout lead=a.row();lead.addView(a.text("Check a payment",21,WHITE,true),new LinearLayout.LayoutParams(0,-2,1));icon(lead,11,0xffd3c5ff,44);
        a.add(hero,lead,-2,5);a.add(hero,a.text("No transfers. Use samples.",14,0xffeeeaff,false),-2,16);
        Button go=a.button("Analyze request  →",false,()->a.show("Analyze"));hero.addView(go,new LinearLayout.LayoutParams(-1,-2));
        a.title(a.body,"Quick checks");
        LinearLayout grid=a.row();grid.setGravity(Gravity.TOP);grid.setBackground(a.box(WHITE,18,0));a.add(a.body,grid,-2,18);
        String[] types={"qr_code","scam_message","voice_transcript","invoice"};
        String[] labels={"Scan QR","Message","Voice","Files"};
        for(int i=0;i<4;i++){String type=types[i];tile(grid,i+4,labels[i],()->{a.show("Review input");a.review.open(type,"");});}
        if(BuildConfig.DEBUG){
            shortcut(10,"Protected demo workspace",a.lab::open);
            shortcut(9,"Scam journey",()->{if(a.lab.active())a.lab.submit("contact",null);else a.lab.open();});
            if(!a.simple)shortcut(7,"Evidence vault",()->{if(a.lab.encrypted==null)a.lab.open();else a.lab.history();});
        }
        a.title(a.body,"Recent checks");
        LinearLayout last=a.card(a.body);
        if(a.history.length()==0)a.paragraph(last,"No checks yet");
        else {JSONObject item=a.history.optJSONObject(0);if(item!=null)gauge(last,item,true);}
        a.action(last,"Try a sample scam",false,()->{a.show("Analyze");a.body.removeAllViews();a.analyzeForm(true);});
    }
}
