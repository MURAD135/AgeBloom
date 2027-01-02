package io.github.murad135.agebloom;

import android.app.*;
import android.content.*;
import android.os.Build;
import android.service.notification.StatusBarNotification;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.time.*;
import java.time.temporal.ChronoUnit;
import org.json.*;

public final class BloomSchedule extends BroadcastReceiver {
    static final String CHANNEL="birthdays", TICK="bloom.tick";
    static SharedPreferences settings(Context c){return c.getSharedPreferences("optional",Context.MODE_PRIVATE);}
    private static volatile boolean maskNames;
    static JSONObject state(Context c) throws JSONException {
        String saved=LocalBook.get(c).presentation();
        SharedPreferences prefs=settings(c);
        JSONObject previous=new JSONObject(saved==null?prefs.getString("state","{}"):saved);
        if(maskNames||prefs.getBoolean("maskNames",false))BookProjection.hideNames(previous);
        return previous;
    }
    static boolean enabled(Context c){
        NotificationManager n=c.getSystemService(NotificationManager.class);
        NotificationChannel ch=n.getNotificationChannel(CHANNEL);
        return n.areNotificationsEnabled() && (ch==null || ch.getImportance()!=NotificationManager.IMPORTANCE_NONE);
    }
    static PendingIntent launch(Context c){
        return PendingIntent.getActivity(c,0,new Intent(c,BloomActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP|Intent.FLAG_ACTIVITY_SINGLE_TOP),PendingIntent.FLAG_IMMUTABLE);
    }
    static boolean receive(Context c,JSONObject data) throws Exception {
        LocalBook store=LocalBook.get(c);
        if(!store.current(data.getString("rev")))throw new JSONException("stale sync");
        JSONObject previous=state(c);
        JSONObject proposed=data.getJSONObject("widgets");
        JSONObject widgets=previous.optJSONObject("widgets");
        if(widgets==null)widgets=previous.has("widget")?proposed:new JSONObject();
        String change=data.optString("change","");
        if(!change.isEmpty()&&!"null".equals(change)){
            if(!BloomWidget.slots(c,previous).has(change)||
                !previous.optString("choiceVersion","").equals(data.optString("choiceVersion","")))
                throw new JSONException("stale widget");
            JSONObject item=proposed.getJSONObject(change);
            BloomWidget.check(item);
            widgets.put(change,item);
            previous.put("choiceVersion",java.util.UUID.randomUUID().toString());
        }
        previous.put("widgets",widgets);
        for(String key:new String[]{"labels","dark","lang"})previous.put(key,data.get(key));
        return publish(c,store.project(previous));
    }
    static boolean recover(Context c){
        try{
            JSONObject fresh=LocalBook.get(c).project(state(c));
            return publish(c,fresh);
        }catch(Exception unreadable){
            // Do not display stale preferences or destroy a recoverable book.
            try{BloomWidget.refresh(c,new JSONObject());}catch(Exception ignored){}
            android.util.Log.w("AgeBloom","Background data unavailable");return false;
        }
    }
    // A change detector, not encryption. Neither birthday nor time is
    // needed outside the book to detect a removed or rescheduled reminder.
    private static JSONObject plans(JSONObject live) throws Exception {
        if(live.has("plans"))return live.getJSONObject("plans");
        JSONObject result=new JSONObject();
        JSONArray alerts=live.optJSONArray("alerts");
        if(alerts==null||alerts.length()==0)return result;
        java.security.MessageDigest digest=java.security.MessageDigest.getInstance("SHA-256");
        for(int i=0;i<alerts.length();i++){
            JSONObject entry=alerts.getJSONObject(i);
            String id=entry.getString("id");
            String value=id+"|"+entry.getString("date")+"|"+entry.getInt("ahead")+"|"+entry.getString("time");
            result.put(id,android.util.Base64.encodeToString(
                digest.digest(value.getBytes(java.nio.charset.StandardCharsets.UTF_8)),android.util.Base64.NO_WRAP));
        }
        return result;
    }
    static boolean publish(Context c,JSONObject data)throws Exception{
        SharedPreferences prefs=settings(c);
        LocalBook store=LocalBook.get(c);
        try{
            if(data.getJSONArray("alerts").length()>1000)throw new JSONException("length");
            JSONObject keys=plans(data);
            JSONObject compact=BookProjection.compact(data).put("plans",keys);
            String serialized=compact.toString();
            if(serialized.length()>180000)throw new JSONException("length");
            String saved=store.presentation();
            if(!serialized.equals(saved)){
                JSONObject before=plans(state(c));
                SharedPreferences.Editor edits=prefs.edit();
                Set<String> removed=new HashSet<>();
                for(java.util.Iterator<String> it=before.keys();it.hasNext();){
                    String id=it.next();
                    if(!before.getString(id).equals(keys.optString(id))){
                        c.getSystemService(NotificationManager.class).cancel(id,1);
                        edits.remove("delivered-"+id).remove("planned-"+id);
                        removed.add(id);
                    }
                }
                // Keep the previous plan fingerprint until old delivery years
                // are durably invalidated. Recovery can safely retry either step.
                if(!removed.isEmpty()){
                    removeMembers(c,data,removed,edits);
                    if(!edits.commit())throw new IllegalStateException("Reminder state");
                }
                store.savePresentation(serialized);
            }
            // Old installs may have a redundant display cache. Retire it only
            // after reading back the committed selection from SQLite.
            if(prefs.contains("state")||prefs.getBoolean("maskNames",false)||maskNames){
                if(!prefs.edit().remove("state").remove("maskNames").commit())
                    throw new IllegalStateException("Compatibility state");
                maskNames=false;
            }
        }catch(Exception unavailable){
            maskNames=true;
            try{BloomWidget.refresh(c,new JSONObject());}catch(Exception ignored){}
            try{
                if(!prefs.edit().putBoolean("maskNames",true).commit())
                    android.util.Log.w("AgeBloom","Widget safeguard not persisted");
            }catch(Exception ignored){}
            throw unavailable;
        }
        return reschedule(c,data);
    }
    private static final String GROUP_TAG="bloom.group",MEMBERS="grouped-reminders";
    private static final int GROUP_ID=2;
    private static boolean groupNotice(StatusBarNotification item){
        return item.getId()==GROUP_ID&&GROUP_TAG.equals(item.getTag());
    }
    private static Notification notice(Context c,String title,int count,boolean update){
        Notification.Builder builder=new Notification.Builder(c,CHANNEL)
            .setSmallIcon(R.drawable.notification).setContentTitle(c.getString(R.string.app_name))
            .setContentText(title).setContentIntent(launch(c)).setAutoCancel(true).setOnlyAlertOnce(update)
            .setVisibility(Notification.VISIBILITY_SECRET);
        // No names, dates, schedule times or lists of identifiers in the notification.
        if(count>0){
            builder.setNumber(count);
            if(count>1)builder.setSubText(java.text.NumberFormat.getIntegerInstance().format(count));
        }
        return builder.build();
    }
    private static void removeMembers(Context c,JSONObject data,Set<String> removed,
                                      SharedPreferences.Editor edits) throws JSONException {
        Set<String> old=settings(c).getStringSet(MEMBERS,Collections.emptySet());
        if(Collections.disjoint(removed,old))return;
        NotificationManager n=c.getSystemService(NotificationManager.class);
        Set<String> keep=ReminderBatch.remaining(old,removed);
        if(!keep.isEmpty()&&data.has("labels")&&enabled(c)){
            // Never recreate a notification that the user has dismissed.
            for(StatusBarNotification item:n.getActiveNotifications()){
                if(!groupNotice(item))continue;
                String title=data.getJSONObject("labels").getString("reminder");
                n.notify(GROUP_TAG,GROUP_ID,notice(c,title,keep.size(),true));
                edits.putStringSet(MEMBERS,keep);
                return;
            }
        }
        n.cancel(GROUP_TAG,GROUP_ID);
        edits.remove(MEMBERS);
    }
    private static boolean postDue(Context c,NotificationManager n,String title,JSONArray alerts,
                                   Set<String> due,SharedPreferences.Editor edits) throws JSONException {
        Set<String> singles=new HashSet<>();
        boolean showing=false;
        for(StatusBarNotification item:n.getActiveNotifications()){
            if(groupNotice(item))showing=true;
            else if(item.getId()==1&&item.getTag()!=null)singles.add(item.getTag());
        }
        Set<String> prior=showing?settings(c).getStringSet(MEMBERS,Collections.emptySet()):Collections.emptySet();
        Set<String> live=new HashSet<>();
        for(int i=0;i<alerts.length();i++)live.add(alerts.getJSONObject(i).getString("id"));
        Set<String> group=ReminderBatch.group(due,singles,prior,live);
        if(group.isEmpty()){
            n.notify(due.iterator().next(),1,notice(c,title,0,true));
            if(!showing)edits.remove(MEMBERS);
            return true;
        }
        // One post per batch. Preserve any older individual notices until Android
        // reports the replacement. A silent rejection must not mark the whole year.
        n.notify(GROUP_TAG,GROUP_ID,notice(c,title,group.size(),prior.containsAll(due)));
        for(StatusBarNotification item:n.getActiveNotifications()){
            if(!groupNotice(item)||item.getNotification().number!=group.size())continue;
            for(String id:singles)if(group.contains(id))n.cancel(id,1);
            edits.putStringSet(MEMBERS,group);
            return true;
        }
        return false;
    }
    private static boolean reschedule(Context c,JSONObject data) throws Exception {
        BloomWidget.refresh(c,data);
        JSONArray a=data.optJSONArray("alerts");
        AlarmManager alarms=c.getSystemService(AlarmManager.class);
        PendingIntent tick=PendingIntent.getBroadcast(c,0,new Intent(c,BloomSchedule.class).setAction(TICK),PendingIntent.FLAG_IMMUTABLE);
        if(a==null||a.length()==0||!data.has("labels")){alarms.cancel(tick);return true;}
        NotificationManager n=c.getSystemService(NotificationManager.class);
        String title=data.getJSONObject("labels").getString("reminder");
        NotificationChannel ch=new NotificationChannel(CHANNEL,title,NotificationManager.IMPORTANCE_DEFAULT);
        ch.setLockscreenVisibility(Notification.VISIBILITY_SECRET);n.createNotificationChannel(ch);
        if(!enabled(c)){alarms.cancel(tick);return true;}
        ZonedDateTime now=ZonedDateTime.now();
        boolean deliveryBlocked=false;
        long first=Long.MAX_VALUE;
        SharedPreferences s=settings(c);
        SharedPreferences.Editor planned=s.edit();
        Map<String,Integer> due=new HashMap<>();
        for(int i=0;i<a.length();i++){
            JSONObject p=a.getJSONObject(i);
            String id=p.getString("id"),key="delivered-"+id;
            LocalDate birthday=LocalDate.parse(p.getString("date"));
            for(int year=now.getYear()-1;year<=now.getYear()+2;year++){
                if(year<birthday.getYear())continue;
                ZonedDateTime when=ReminderPlan.at(birthday,year,p.getInt("ahead"),LocalTime.parse(p.getString("time")),now.getZone());
                if(when.toLocalDate().isBefore(birthday)||s.getInt(key,0)>=year)continue;
                if(when.isAfter(now)){
                    first=Math.min(first,when.toInstant().toEpochMilli());
                    planned.putInt("planned-"+id,year);break;
                }
                if(ReminderPlan.eligible(when,now,year,s.getInt("planned-"+id,0),s.getInt(key,0)))
                    due.put(id,year);
            }
        }
        if(!due.isEmpty()){
            try{
                deliveryBlocked=!postDue(c,n,title,a,due.keySet(),planned);
            }catch(SecurityException blocked){
                deliveryBlocked=true;
            }
            // If posting was blocked, keep the original occurrence eligible. Do not
            // replace its year with next year's schedule until this one is resolved.
            for(Map.Entry<String,Integer> entry:due.entrySet())
                planned.putInt((deliveryBlocked?"planned-":"delivered-")+entry.getKey(),entry.getValue());
            if(deliveryBlocked)first=Math.min(first,now.plusMinutes(15).toInstant().toEpochMilli());
        }
        if(!planned.commit())throw new IllegalStateException("storage");
        if(first!=Long.MAX_VALUE)alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,first,tick);
        else alarms.cancel(tick);
        return !deliveryBlocked;
    }
    @Override public void onReceive(Context c,Intent i){
        String action=i.getAction();
        if(!TICK.equals(action)&&!Intent.ACTION_BOOT_COMPLETED.equals(action)
            &&!Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)&&!Intent.ACTION_TIMEZONE_CHANGED.equals(action)
            &&!Intent.ACTION_TIME_CHANGED.equals(action)&&!Intent.ACTION_DATE_CHANGED.equals(action)
            &&!(Build.VERSION.SDK_INT>=28&&(NotificationManager.ACTION_APP_BLOCK_STATE_CHANGED.equals(action)
                ||NotificationManager.ACTION_NOTIFICATION_CHANNEL_BLOCK_STATE_CHANGED.equals(action))))return;
        PendingResult task=goAsync();
        LocalBook.IO.execute(()->{try{recover(c.getApplicationContext());}finally{task.finish();}});
    }
}
