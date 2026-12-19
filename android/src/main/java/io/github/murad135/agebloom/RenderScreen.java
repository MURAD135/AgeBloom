package io.github.murad135.agebloom;

import android.app.Activity;
import android.content.Context;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.Locale;

/** These controls must work independently of the browser and of the book. */
final class RenderScreen {
    private static final int GREEN=0xff103e37;
    private static int dp(Context c,int x){
        return Math.round(x*c.getResources().getDisplayMetrics().density);
    }
    private static TextView brand(Activity host){
        TextView label=new TextView(host);
        label.setText(R.string.brand_name);
        label.setTextSize(23);
        label.setTypeface(Typeface.DEFAULT_BOLD);
        label.setGravity(Gravity.CENTER);
        Drawable mark=host.getDrawable(host.getApplicationInfo().icon);
        int size=dp(host,52);
        if(mark!=null)mark.setBounds(0,0,size,size);
        label.setCompoundDrawables(null,mark,null,null);
        label.setCompoundDrawablePadding(dp(host,10));
        label.setSaveEnabled(false);
        return label;
    }
    static View loading(Activity host){
        // A single, opaque surface avoids a white flash and non-interactive
        // controls. It is removed on visual readiness with no dwell timer.
        final Drawable flower=host.getDrawable(R.drawable.petals);
        final String title=host.getString(R.string.brand_name);
        final android.graphics.Paint ink=new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
        ink.setTextAlign(android.graphics.Paint.Align.CENTER);
        ink.setTypeface(Typeface.DEFAULT_BOLD);
        ink.setColor(0xfff4fbee);
        final float size=android.util.TypedValue.applyDimension(android.util.TypedValue.COMPLEX_UNIT_SP,
                24,host.getResources().getDisplayMetrics());
        View cover=new View(host){
            @Override protected void onDraw(android.graphics.Canvas c){
                super.onDraw(c);
                int x=getWidth()/2,y=getHeight()/2;
                int radius=Math.min(dp(host,48),Math.min(getWidth()/5,getHeight()/5));
                ink.setTextSize(Math.min(size,getHeight()/6f));
                float maxText=getWidth()*.85f;
                if(ink.measureText(title)>maxText)ink.setTextSize(ink.getTextSize()*maxText/ink.measureText(title));
                y-=Math.round(ink.getTextSize()/2);
                if(flower!=null){
                    flower.setBounds(x-radius,y-radius,x+radius,y+radius);
                    flower.draw(c);
                }
                c.drawText(title,x,y+radius-ink.ascent(),ink);
            }
        };
        cover.setBackgroundColor(GREEN);
        cover.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        return cover;
    }
    static void styleAction(Button b,String text,int ink,int background){
        Context host=b.getContext();
        b.setAllCaps(false);
        b.setText(text);
        b.setTextSize(17);
        b.setTextColor(ink);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setMinHeight(dp(host,52));
        GradientDrawable shape=new GradientDrawable();
        shape.setColor(background);
        shape.setCornerRadius(dp(host,15));
        int[][] states={{android.R.attr.state_focused},{android.R.attr.state_pressed},{}};
        int accent=ink==GREEN?0x40103e37:0x4dffffff;
        b.setBackground(new RippleDrawable(new ColorStateList(states,new int[]{accent,accent,accent}),shape,null));
        b.setPadding(dp(host,16),dp(host,12),dp(host,16),dp(host,12));
        b.setSaveEnabled(false);
    }
    private static Button action(Activity host,String text,int ink,int background){
        Button b=new Button(host);
        styleAction(b,text,ink,background);
        return b;
    }
    private static void row(LinearLayout box,View v,int top){
        LinearLayout.LayoutParams params=new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,ViewGroup.LayoutParams.WRAP_CONTENT);
        params.topMargin=dp(box.getContext(),top);
        box.addView(v,params);
    }
    private static TextView text(Activity host,String value,int ink,int size){
        TextView v=new TextView(host);
        v.setText(value);
        v.setTextColor(ink);
        v.setTextSize(size);
        v.setGravity(Gravity.CENTER);
        v.setLineSpacing(0,1.16f);
        v.setSaveEnabled(false);
        return v;
    }
    static Context localContext(Activity host,String language){
        Configuration config=new Configuration(host.getResources().getConfiguration());
        if(!"system".equals(language))config.setLocale(Locale.forLanguageTag(language));
        return host.createConfigurationContext(config);
    }
    static boolean dark(Context host,String theme){
        return "dark".equals(theme)||("system".equals(theme)&&
                (host.getResources().getConfiguration().uiMode&Configuration.UI_MODE_NIGHT_MASK)
                        ==Configuration.UI_MODE_NIGHT_YES);
    }
    static void show(Activity host,String language,String theme){
        Context copy=localContext(host,language);
        boolean dark=dark(copy,theme);
        int ink=dark?0xffeef9ef:GREEN;
        ScrollView scroll=new ScrollView(host);
        scroll.setFillViewport(true);
        scroll.setFitsSystemWindows(true);
        scroll.setLayoutDirection(copy.getResources().getConfiguration().getLayoutDirection());
        scroll.setBackgroundColor(dark?0xff0d211d:0xfff6f5ef);
        LinearLayout box=new LinearLayout(host);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setPadding(dp(host,20),dp(host,36),dp(host,20),dp(host,36));
        box.addOnLayoutChangeListener((v,l,t,r,b,pl,pt,pr,pb)->{
            int side=Math.max(dp(host,20),(r-l-dp(host,500))/2);
            if(side!=v.getPaddingLeft())v.setPadding(side,dp(host,36),side,dp(host,36));
        });
        scroll.addView(box);
        TextView name=brand(host);
        name.setTextColor(ink);
        row(box,name,0);
        row(box,text(host,copy.getString(R.string.render_byline),ink,14),6);
        TextView heading=text(host,copy.getString(R.string.render_heading),ink,23);
        heading.setTypeface(Typeface.DEFAULT_BOLD);
        if(Build.VERSION.SDK_INT>=28)heading.setAccessibilityHeading(true);
        heading.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        row(box,heading,28);
        row(box,text(host,copy.getString(R.string.render_help),ink,17),12);
        Button reopen=action(host,copy.getString(R.string.render_retry),
                dark?GREEN:0xffffffff,dark?0xffd8f7ad:0xff155a48);
        reopen.setId(android.R.id.button1);
        Button close=action(host,copy.getString(R.string.render_close),ink,dark?0xff25463b:0xffe2ecdf);
        row(box,reopen,26);
        row(box,close,10);
        reopen.setOnClickListener(v->{
            if(!v.isEnabled()||host.isFinishing()||host.isDestroyed())return;
            v.setEnabled(false);close.setEnabled(false);
            host.recreate();
        });
        close.setOnClickListener(v->host.finish());
        host.setContentView(scroll);
    }
}
