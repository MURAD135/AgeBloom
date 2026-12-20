package io.github.murad135.agebloom;

import android.app.*;
import android.content.Context;
import android.view.*;
import android.widget.*;
import java.time.*;
import java.time.temporal.ChronoUnit;

/** Offline Gregorian calculation when the OS cannot supply a modern WebView. */
final class BasicAge {
    static long[] between(LocalDate start, LocalDate end){
        long total=(end.getYear()-start.getYear())*12L+end.getMonthValue()-start.getMonthValue();
        if(start.plusMonths(total).isAfter(end))total--;
        return new long[]{total/12,total%12,ChronoUnit.DAYS.between(start.plusMonths(total),end)};
    }
    private final Activity activity;
    private final LinearLayout body;
    private LocalDate date;
    private final TextView result,title,byline,heading,help,credit,privacy;
    private final ScrollView scroll;
    private final Button choose;
    private Context copy;
    private int dp(int n){return Math.round(n*activity.getResources().getDisplayMetrics().density);}
    private TextView text(String value,int size){
        TextView t=new TextView(activity);
        t.setText(value);t.setTextSize(size);t.setPadding(0,dp(8),0,dp(12));body.addView(t);
        t.setSaveEnabled(false);
        return t;
    }
    BasicAge(Activity a,String language,String theme){
        activity=a;
        scroll=new ScrollView(a);
        scroll.setFitsSystemWindows(true);
        // Keep a selectable address at the foot of the page from taking
        // initial input focus and scrolling a short viewport past the title.
        scroll.setFocusableInTouchMode(true);
        scroll.requestFocus();
        body=new LinearLayout(a);body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(dp(24),dp(36),dp(24),dp(36));scroll.addView(body);
        title=text("",26);
        title.setCompoundDrawablesRelativeWithIntrinsicBounds(a.getApplicationInfo().icon,0,0,0);
        title.setCompoundDrawablePadding(dp(12));title.setGravity(Gravity.CENTER_VERTICAL);
        byline=text("",15);
        heading=text("",21);
        choose=new Button(a);
        body.addView(choose);
        result=text("",23);result.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        choose.setOnClickListener(v->{
            LocalDate d=date==null?LocalDate.now():date;
            DatePickerDialog picker=new DatePickerDialog(a,(view,y,m,day)->{
                date=LocalDate.of(y,m+1,day);refresh();
            },d.getYear(),d.getMonthValue()-1,d.getDayOfMonth());
            picker.getDatePicker().setMinDate(LocalDate.of(1800,1,1).atStartOfDay(ZoneId.systemDefault()).toInstant().toEpochMilli());
            picker.getDatePicker().setMaxDate(System.currentTimeMillis());
            if(android.os.Build.VERSION.SDK_INT<33&&picker.getWindow()!=null)
                picker.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
            picker.show();
        });
        help=text("",16);
        credit=text("",14);
        privacy=text("",15);
        TextView contact=text("murad.support@gmail.com",15);
        contact.setTextDirection(View.TEXT_DIRECTION_LTR);
        contact.setTextIsSelectable(true);
        applyAppearance(language,theme);
        a.setContentView(scroll);
    }
    void applyAppearance(String language,String theme){
        copy=RenderScreen.localContext(activity,language);
        boolean dark=RenderScreen.dark(copy,theme);
        scroll.setLayoutDirection(copy.getResources().getConfiguration().getLayoutDirection());
        scroll.setBackgroundColor(dark?0xff102721:0xfff6f6ef);
        int ink=dark?0xffe6f7ed:0xff123e34;
        for(int i=0;i<body.getChildCount();i++){
            View v=body.getChildAt(i);
            if(v instanceof TextView)((TextView)v).setTextColor(ink);
        }
        String name=copy.getString(R.string.app_name),brand=copy.getString(R.string.brand_name);
        title.setText(name.equals(brand)?name:name+"  ·  "+brand);
        byline.setText(copy.getString(R.string.render_byline));
        heading.setText(copy.getString(R.string.basic_heading));
        RenderScreen.styleAction(choose,copy.getString(R.string.basic_pick),
                dark?0xff103e37:0xffffffff,dark?0xffd8f7ad:0xff155a48);
        help.setText(copy.getString(R.string.basic_help));
        credit.setText(copy.getString(R.string.author));
        privacy.setText(copy.getString(R.string.basic_privacy));
        refresh();
    }
    void refresh(){
        if(date==null)return;
        LocalDate now=LocalDate.now();
        if(date.isAfter(now)){date=null;result.setText("");return;}
        long[] age=between(date,now);
        result.setText(copy.getString(R.string.basic_result,date.toString(),age[0],age[1],age[2]));
    }
}
