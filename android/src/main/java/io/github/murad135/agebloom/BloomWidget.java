package io.github.murad135.agebloom;

import android.appwidget.*;
import android.app.PendingIntent;
import android.os.Build;
import android.os.SystemClock;
import android.content.*;
import android.icu.text.MeasureFormat;
import android.icu.util.Measure;
import android.icu.util.MeasureUnit;
import android.widget.RemoteViews;
import android.os.Bundle;
import org.json.*;
import java.time.*;
import java.time.temporal.ChronoUnit;
import java.text.NumberFormat;
import java.util.Locale;

public final class BloomWidget extends AppWidgetProvider {
    private static final String PIN="agebloom.PIN_RESULT";
    private static JSONObject pending;
    private static int sequence;
    private static long expires;
    static ComponentName component(Context c){return new ComponentName(c,BloomWidget.class);}
    static JSONObject slots(Context c) throws JSONException {
        return slots(c,BloomSchedule.state(c));
    }
    static JSONObject slots(Context c,JSONObject state) throws JSONException {
        JSONObject saved=state.optJSONObject("widgets"),result=new JSONObject();
        String epoch=LocalBook.get(c).widgetEpoch();
        boolean expired=epoch!=null&&!epoch.equals(state.optString("widgetEpoch",""));
        for(int id:AppWidgetManager.getInstance(c).getAppWidgetIds(component(c))){
            String k=String.valueOf(id);
            if(expired){result.put(k,new JSONObject());continue;}
            JSONObject item=saved==null?null:saved.optJSONObject(k);
            if(item==null)result.put(k,saved==null&&state.has("widget")?JSONObject.NULL:new JSONObject());
            else result.put(k,new JSONObject().put("id",item.optString("id"))
                .put("age",item.optBoolean("age")).put("showName",item.optBoolean("showName")));
        }
        return result;
    }
    static void check(JSONObject item) throws JSONException{
        if(item.length()==0)return;
        LocalDate.parse(item.getString("date"));
        if(!item.getString("id").matches("[a-f0-9]{32}")||item.optString("name").length()>48)throw new JSONException("widget");
        if(!item.optBoolean("showName"))item.put("name","");
    }
    static void pin(Context c,JSONObject choice) throws JSONException {
        check(choice);
        AppWidgetManager manager=AppWidgetManager.getInstance(c);
        if(!manager.isRequestPinAppWidgetSupported())throw new JSONException("launcher");
        int token=++sequence;
        pending=choice;expires=SystemClock.elapsedRealtime()+120000;
        new android.os.Handler(c.getMainLooper()).postDelayed(()->{if(token==sequence)pending=null;},120000);
        Intent event=new Intent(c,BloomWidget.class).setAction(PIN).putExtra("seq",token);
        // The launcher supplies EXTRA_APPWIDGET_ID. Only a known, newly pinned instance may receive the selection.
        int flags=PendingIntent.FLAG_ONE_SHOT|PendingIntent.FLAG_CANCEL_CURRENT;
        if(Build.VERSION.SDK_INT>=31)flags|=PendingIntent.FLAG_MUTABLE;
        PendingIntent result=PendingIntent.getBroadcast(c,0,event,flags);
        if(!manager.requestPinAppWidget(component(c),null,result)){pending=null;throw new JSONException("pin");}
    }
    @Override public void onReceive(Context c,Intent intent){
        if(!PIN.equals(intent.getAction())){super.onReceive(c,intent);return;}
        if(pending==null||SystemClock.elapsedRealtime()>expires||intent.getIntExtra("seq",-1)!=sequence)return;
        String k=String.valueOf(intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,-1));
        JSONObject requested=pending;pending=null;
        PendingResult task=goAsync();
        LocalBook.IO.execute(()->{
            try{
                LocalBook store=LocalBook.get(c);
                JSONObject current=BloomSchedule.state(c);
                if(!store.current(requested.optString("rev"))||!slots(c,current).has(k))return;
                JSONObject state=store.project(current);
                JSONObject map=state.optJSONObject("widgets");
                if(map==null)map=new JSONObject();
                if(map.has(k)&&map.getJSONObject(k).length()>0)return;
                requested.remove("rev");
                map.put(k,requested);state.put("widgets",map);
                state.put("choiceVersion",java.util.UUID.randomUUID().toString());
                BloomSchedule.publish(c,store.project(state));
            }catch(Exception ignored){}finally{task.finish();}
        });
    }
    @Override public void onDeleted(Context c,int[] ids){
        PendingResult task=goAsync();
        LocalBook.IO.execute(()->{
            try{
                JSONObject state=BloomSchedule.state(c);
                JSONObject map=state.optJSONObject("widgets");
                if(map==null)return;
                for(int id:ids)map.remove(String.valueOf(id));
                state.put("choiceVersion",java.util.UUID.randomUUID().toString());
                BloomSchedule.publish(c,LocalBook.get(c).project(state));
            }catch(Exception ignored){}finally{task.finish();}
        });
    }
    static String dayLabel(Locale locale,long days,String fallback){
        // The system may substitute an English day unit for Sorani.
        if(!"ckb".equals(locale.getLanguage())){
            try{
                return MeasureFormat.getInstance(locale,MeasureFormat.FormatWidth.WIDE)
                    .formatMeasures(new Measure(days,MeasureUnit.DAY));
            }catch(RuntimeException unavailable){
                // Keep the countdown usable with incomplete device locale data.
            }
        }
        return NumberFormat.getIntegerInstance(locale).format(days)+" "+fallback;
    }
    static void refresh(Context c,JSONObject state) throws JSONException {
        AppWidgetManager manager=AppWidgetManager.getInstance(c);
        int[] ids=manager.getAppWidgetIds(component(c));
        if(ids.length==0)return;
        JSONObject map=state.optJSONObject("widgets");
        for(int id:ids){
        RemoteViews rv=new RemoteViews(c.getPackageName(),R.layout.bloom_widget);
        JSONObject person=map==null?state.optJSONObject("widget"):map.optJSONObject(String.valueOf(id)),labels=state.optJSONObject("labels");
        String heading=c.getString(R.string.app_name),value=labels==null?"AgeBloom":labels.getString("people");
        if(person!=null && person.has("date") && labels!=null && !LocalDate.parse(person.getString("date")).isAfter(LocalDate.now())){
            LocalDate now=LocalDate.now(),dob=LocalDate.parse(person.getString("date"));
            LocalDate anniversary=dob.withYear(now.getYear());
            long years=now.getYear()-dob.getYear()-(anniversary.isAfter(now)?1:0);
            if(anniversary.isBefore(now))anniversary=dob.withYear(now.getYear()+1);
            long days=ChronoUnit.DAYS.between(now,anniversary);
            boolean age=person.optBoolean("age");
            String name=person.optString("name","");
            heading=(name.isEmpty()?labels.getString(age?"age":"next"):name)+"  ·  #"+id;
            Locale locale=Locale.forLanguageTag(state.optString("lang","en"));
            value=age?NumberFormat.getIntegerInstance(locale).format(years):dayLabel(locale,days,labels.getString("days"));
        }
        boolean dark=state.optBoolean("dark",true);
        rv.setInt(R.id.surface,"setBackgroundResource",dark?R.drawable.widget_background:R.drawable.widget_light);
        rv.setTextColor(R.id.who,dark?0xffedffee:0xff174437);
        rv.setTextColor(R.id.amount,dark?0xffd4f69f:0xff144234);
        rv.setTextViewText(R.id.who,heading);rv.setTextViewText(R.id.amount,value);
        rv.setOnClickPendingIntent(R.id.surface,BloomSchedule.launch(c));
        manager.updateAppWidget(id,rv);
        }
    }
    @Override public void onUpdate(Context c,AppWidgetManager m,int[] ids){
        PendingResult task=goAsync();
        LocalBook.IO.execute(()->{try{BloomSchedule.recover(c.getApplicationContext());}finally{task.finish();}});
    }
    @Override public void onAppWidgetOptionsChanged(Context c,AppWidgetManager m,int id,Bundle b){
        onUpdate(c,m,new int[]{id});
    }
}
