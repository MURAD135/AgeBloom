package local.bloom.guard64;
import android.app.*;
import android.content.*;
import android.database.*;
import android.database.sqlite.*;
import android.os.*;
import java.io.*;
import java.lang.reflect.*;
import java.util.*;
import org.json.*;

/** Isolated storage checks on the test-signed app. Never use the installed database, actual records or networking. */
public final class Contract extends Instrumentation {
 private static final String APP="io.github.murad135.agebloom.preview";
 private static final String NAME="agebloom-local.db";
 private static final String FIRST="000000000000000000000000000000a1",SECOND="000000000000000000000000000000b2";
 private static void check(boolean x,String why){if(!x)throw new IllegalStateException(why);}
 private final Bundle result=new Bundle();

 private static final class Isolated extends ContextWrapper {
  final File home,path;
  Isolated(Context c,String tag,boolean init)throws IOException{
   super(c);
   File base=c.getCacheDir().getCanonicalFile();
   home=new File(base,"temporary-agebloom-check-"+tag);
   check(home.getCanonicalFile().getParentFile().equals(base),"parent");
   if(init)check(home.mkdir(),"fresh");else check(home.isDirectory(),"missing");
   path=new File(home,NAME);
   check(path.getCanonicalFile().getParentFile().equals(home)&&!path.equals(c.getDatabasePath(NAME)),"test only");
  }
  @Override public Context getApplicationContext(){return this;}
  @Override public File getDatabasePath(String n){check(NAME.equals(n),"db");return path;}
  @Override public File getNoBackupFilesDir(){return home;}
  @Override public SQLiteDatabase openOrCreateDatabase(String n,int m,SQLiteDatabase.CursorFactory f,DatabaseErrorHandler h){
   return SQLiteDatabase.openOrCreateDatabase(getDatabasePath(n).getPath(),f,h);
  }
  @Override public SQLiteDatabase openOrCreateDatabase(String n,int m,SQLiteDatabase.CursorFactory f){return openOrCreateDatabase(n,m,f,null);}
 }
 private SQLiteOpenHelper store; private Class<?> api;
 private void startDb(Isolated c)throws Exception{
  // The exact class from the signed application. This test APK never bundles a copy.
  api=Class.forName("io.github.murad135.agebloom.LocalBook",true,getTargetContext().getClassLoader());
  Constructor<?> constructor=api.getDeclaredConstructor(Context.class);constructor.setAccessible(true);
  store=(SQLiteOpenHelper)constructor.newInstance(c);
  check(new File(store.getWritableDatabase().getPath()).getCanonicalFile().equals(c.path),"path");
 }
 private Object invoke(String method,JSONObject data)throws Exception{
  Method m=data==null?api.getDeclaredMethod(method):api.getDeclaredMethod(method,JSONObject.class);
  m.setAccessible(true);
  try{return data==null?m.invoke(store):m.invoke(store,data);}
  catch(InvocationTargetException error){if(error.getCause() instanceof Exception)throw (Exception)error.getCause();throw error;}
 }
 private static JSONObject makeBook(int n,String rev)throws JSONException{
  JSONArray rows=new JSONArray();
  for(int k=1;k<=n;k++){
   JSONObject p=new JSONObject().put("id",String.format(Locale.ROOT,"%032x",k)).put("name","Mock entry "+k).put("date",k%2==0?"2000-02-29":"2001-01-31");
   if(k==2)p.put("alert",new JSONObject().put("ahead",1).put("time","08:30"));
   rows.put(p);
  }
  return new JSONObject().put("version",1).put("people",rows).put("rev",rev);
 }
 private static JSONObject change(int count,String target,String expected)throws JSONException{
  return new JSONObject().put("expected",expected).put("next",makeBook(count,target)).put("replace",true);
 }
 private static final String THIRD="000000000000000000000000000000c3",FOURTH="000000000000000000000000000000d4";
 private static final String ACCEPTED=SECOND+"/"+FIRST+"/3";
 private void snapshot(JSONObject expected,String link,String epoch)throws Exception {
  JSONObject read=(JSONObject)invoke("open",new JSONObject());
  check(read.getJSONObject("book").toString().equals(expected.toString()),"roundtrip");
  check(read.optString("legacyAnchor","").equals(link),"wrong metadata");
  check(((String)invoke("widgetEpoch",null)).equals(epoch),"epoch");
  JSONObject options=read.getJSONObject("options");
  check(options.length()==3 && options.getString("language").equals("ar") &&
    options.getString("theme").equals("dark") && options.getString("tone").equals("green"),"settings");
  check(store.getReadableDatabase().isDatabaseIntegrityOk(),"db check");
 }
 private JSONObject confirmation(int n,String rev,String prior,String basis)throws JSONException{
  return change(n,rev,prior).put("replace",false).put("legacyBasis",basis);
 }
 private void setup(Context context,int n)throws Exception{
  Isolated c=new Isolated(context,"bound64-"+android.os.Process.myPid()+"-"+n,true);
  startDb(c);
  invoke("open",new JSONObject().put("legacy",makeBook(3,FIRST)));
  for(String[] p:new String[][]{{"language","ar"},{"theme","dark"},{"tone","green"}})
   invoke("preference",new JSONObject().put("key",p[0]).put("value",p[1]));
  snapshot(makeBook(3,FIRST),"","");
 }
 // Match the two post-commit representations that a live renderer and
 // a newly started renderer may see, without touching a real web profile.
 private static String ticket(String rev,String raw)throws Exception {
  StringBuilder h=new StringBuilder(rev+"/");
  for(byte x:java.security.MessageDigest.getInstance("SHA-256").digest(raw.getBytes("UTF-8")))
   h.append(String.format(Locale.ROOT,"%02x",x&255));
  return h.toString();
 }
 private static JSONObject subset(JSONObject book)throws JSONException{
  JSONObject value=new JSONObject(book.toString());
  JSONArray rows=value.getJSONArray("people");
  rows.remove(2);rows.remove(0);
  return value;
 }
 private boolean can(String token)throws Exception{
  Method verify=api.getDeclaredMethod("canRepair",String.class);verify.setAccessible(true);
  return Boolean.TRUE.equals(verify.invoke(store,token));
 }
 private void continuity(Context ctx,long code)throws Exception {
  int passed=0,denied=0,failedMask=0;
  for(int i=0;i<17;i++){
   setup(ctx,200+i);
   boolean partial=i==1||i==11,remove=i==3||i==10;
   JSONObject origin=makeBook(3,FIRST);
   String raw=(partial?subset(origin):origin).toString();
   JSONObject w=change(3,SECOND,FIRST).put("replace",false).put("legacyPrevious",raw);
   JSONObject current=w.getJSONObject("next");
   JSONArray people=current.getJSONArray("people");
   people.getJSONObject(1).put("name","B");
   if(remove)people.remove(2);
   check(SECOND.equals(invoke("commit",w)),"first edit");
   store.close();snapshot(current,"","");
   check(can(ticket(SECOND,raw)),"first eligible");
   JSONObject target=new JSONObject(current.toString()).put("rev",THIRD);
   JSONArray next=target.getJSONArray("people");
   String basis=SECOND+"/"+SECOND+"/"+people.length();
   JSONObject second=new JSONObject().put("expected",SECOND).put("next",target).put("replace",false);
   String visible=(partial?subset(current):current).toString();
   if(partial){
    next.getJSONObject(2).put("name","Non-migrated row");
    second.put("legacyPrevious",visible);
   }else second.put("legacyBasis",basis);
   if(i==2||i==6||i==7||i==9||i==12||i==15)next.put(makeBook(4,FIRST).getJSONArray("people").getJSONObject(3));
   if(i==3)next.put(origin.getJSONArray("people").getJSONObject(2));
   if(i==4)second.put("replace",true);
   if(i==5)second.put("legacyBasis",basis+"0");
   if(i==6||i==8||i==15){
    // Damage only the optional continuity proof. The old source receipt
    // can still authorize the previous revision, never an invented ID.
    ContentValues change=new ContentValues();
    change.put("v",i==15?ticket(SECOND,visible):"");
    store.getWritableDatabase().update("entries",change,"k=?",new String[]{"legacyIntact"});
    check(can(ticket(SECOND,raw)),"old proof must remain valid");
   }
   if(i==7)next.getJSONObject(0).put("name","changed prefix");
   if(i==9&&code>=64){
    store.getWritableDatabase().execSQL("CREATE TEMP TRIGGER fail_intact BEFORE INSERT ON entries WHEN NEW.k='legacyIntact' BEGIN SELECT RAISE(ABORT,'Test only'); END");
    boolean rejected=false;
    try{invoke("commit",second);}catch(SQLiteException|IllegalStateException ex){rejected=true;}
    check(rejected,"marker failure");
    store.close();snapshot(current,"","");
    check(can(ticket(SECOND,raw)),"rollback witness");
    result.putBoolean("metadataRollback",true);
   }
   if(i==11)second.put("legacyPrevious",visible.replace("08:30","08:31"));
   if(i==13)second.put("legacyPrevious",visible);
   if(i==14)second.put("legacyUnresolved",raw);
   if(i==16){
    second.remove("legacyBasis");second.put("legacyPrevious",visible);
    next.getJSONObject(0).put("name","C");
   }
   check(THIRD.equals(invoke("commit",second)),"follow up");
   store.close();
   JSONObject after=(JSONObject)invoke("open",new JSONObject());
   check(after.getJSONObject("book").toString().equals(target.toString())&&after.getJSONObject("options").length()==3,"book and options");
   check(!can(ticket(SECOND,raw)),"stale ticket");
   boolean expected=i==0||i==1||i==2||i==8||i==9||i==10||i==12||i==16;
   boolean eligible=can(ticket(THIRD,raw));
   if(!expected){
    check(!eligible&&!after.has("legacyRepair")&&!after.has("legacyFallback"),"untrusted");
    denied++;
   }else{
    boolean both=i==1||i==16;
    boolean correct=eligible&&can(ticket(THIRD,visible))==both;
    if(i==12||i==16){
     JSONObject last=new JSONObject(target.toString()).put("rev",FOURTH);
     String boundary=THIRD+"/"+(i==12?SECOND:THIRD)+"/3";
     JSONObject again=new JSONObject().put("expected",THIRD).put("next",last).put("legacyBasis",boundary);
     if(i==12)last.getJSONArray("people").put(makeBook(5,FIRST).getJSONArray("people").getJSONObject(4));
     check(FOURTH.equals(invoke("commit",again)),"next save");store.close();
     snapshot(last,FOURTH+boundary.substring(32),"");
     correct&=can(ticket(FOURTH,raw))&&!can(ticket(THIRD,raw))&&can(ticket(FOURTH,visible))==both;
    }
    if(correct)passed++;else failedMask|=1<<i;
   }
   check(store.getReadableDatabase().isDatabaseIntegrityOk(),"intact");
   store.close();
  }
  result.putInt("positiveContinuity",passed);
  result.putInt("negativeContinuity",denied);
  result.putInt("lostEvidenceMask",failedMask);
 }
 // A confirmed deletion can leave an empty subset only in the live
 // renderer. Distinguish it from missing proof and an unavailable read.
 private void edgeCases(Context c)throws Exception{
  int matched=0,blocked=0,mask=0;
  for(int i=0;i<14;i++){
   setup(c,300+i);
   boolean empty=i<10;
   JSONObject initial=makeBook(3,FIRST);
   String raw=(empty?subset(initial):initial).toString();
   JSONObject first=change(i==13?4:3,SECOND,FIRST).put("replace",false).put("legacyPrevious",raw);
   JSONArray rows=first.getJSONObject("next").getJSONArray("people");
   if(empty)rows.remove(1);
   else{
    rows.getJSONObject(0).put("name","B");
    if(i==11)rows.remove(2);
   }
   check(SECOND.equals(invoke("commit",first)),"first write");
   store.close();
   snapshot(first.getJSONObject("next"),"","");
   check(can(ticket(SECOND,raw)),"first proof");
   JSONObject target=new JSONObject(first.getJSONObject("next").toString()).put("rev",THIRD);
   JSONArray people=target.getJSONArray("people");
   people.getJSONObject(0).put("name","C");
   JSONObject change=new JSONObject().put("next",target).put("expected",SECOND).put("replace",false);
   if(empty){
    JSONObject visible=new JSONObject().put("version",1).put("rev",SECOND).put("people",new JSONArray());
    if(i==2)visible.put("rev",FIRST);
    if(i==3)visible.put("unknown",1);
    if(i!=1)change.put("legacyPrevious",visible.toString());
    if(i==4)change.put("legacyPrevious",visible.toString()+" ");
    if(i==5)change.put("legacyPrevious",visible);
    if(i==6)people.put(initial.getJSONArray("people").getJSONObject(1));
    if(i==7)change.put("replace",true);
    if(i==8)change.put("legacyBasis",SECOND+"/"+SECOND+"/0");
    if(i==9)change.put("legacyUnresolved",raw);
   }else{
    if(i==12)people.remove(2);
    if(i==13)people.remove(3);
    change.put("legacyUnresolved",raw);
   }
   check(THIRD.equals(invoke("commit",change)),"second write");
   store.close();
   JSONObject loaded=(JSONObject)invoke("open",new JSONObject());
   check(loaded.getJSONObject("book").toString().equals(target.toString())&&!can(ticket(SECOND,raw)),"second read");
   if(!empty){
    check(can(ticket(THIRD,raw)),"matched original");
    JSONObject more=new JSONObject(target.toString()).put("rev",FOURTH);
    int size=people.length();
    more.getJSONArray("people").put(makeBook(size+1,FIRST).getJSONArray("people").getJSONObject(size));
    JSONObject append=new JSONObject().put("expected",THIRD).put("next",more).put("legacyBasis",THIRD+"/"+THIRD+"/"+size);
    check(FOURTH.equals(invoke("commit",append)),"append");
    store.close();
    snapshot(more,FOURTH+"/"+THIRD+"/"+size,"");
    loaded=(JSONObject)invoke("open",new JSONObject());
    check(!can(ticket(THIRD,raw)),"expired after append");
   }
   String expect=ticket(empty?THIRD:FOURTH,raw);
   if(i==0||i==10||i==13){
    if(can(expect)&&expect.equals(loaded.optString("legacyRepair",""))&&!loaded.has("legacyFallback"))matched++;
    else mask|=1<<i;
   }else{
    check(!can(expect)&&!loaded.has("legacyRepair")&&!loaded.has("legacyFallback"),"invalid carry");
    blocked++;
   }
   check(store.getReadableDatabase().isDatabaseIntegrityOk(),"healthy");store.close();
  }
  result.putInt("edgeMatched",matched);
  result.putInt("edgeBlocked",blocked);
  result.putInt("edgeFailures",mask);
 }
 @Override public void onCreate(Bundle x){super.onCreate(x);start();}
 @Override public void onStart(){
  try{
   Context ctx=getTargetContext();
   long code=ctx.getPackageManager().getPackageInfo(APP,0).getLongVersionCode();
   check(ctx.getPackageName().equals(APP)&&(code==63||code==64||code==65||code==66||code==67||code==68||code==69||code==71),"target");
   result.putLong("version",code);
   check("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE),"emulator only");
   int invalid=0,staged=0;
   for(int i=0;i<6;i++){
    setup(ctx,i);
    JSONObject write=change(3,SECOND,FIRST).put("replace",false);
    JSONObject b=write.getJSONObject("next");
    JSONObject person=b.getJSONArray("people").getJSONObject(1);
    switch(i){
     case 0:person.getJSONObject("alert").put("ahead","1");break;
     case 1:person.getJSONObject("alert").put("ahead",1.25);break;
     case 2:b.put("version","1");break;
     case 3:b.put("version",1.25);break;
     case 4:write.put("replace","true");break;
     case 5:write.put("expected",new JSONArray().put(FIRST));break;
    }
    try{invoke("commit",write);}
    catch(JSONException|IllegalStateException rejected){
      store.close();snapshot(makeBook(3,FIRST),"","");invalid++;
    }
    store.close();
   }
   result.putInt("badTypesBlocked",invalid);
   for(int i=0;i<2;i++){
    setup(ctx,10+i);
    String original=makeBook(3,FIRST).toString();
    JSONObject write=change(4,SECOND,FIRST).put("replace",false).put("legacyPrevious",original);
    JSONObject next=write.getJSONObject("next");
    JSONArray rows=next.getJSONArray("people");
    if(i==0)rows.getJSONObject(1).put("name","Edited");else rows.remove(1);
    check(SECOND.equals(invoke("commit",write)),"stored");store.close();
    snapshot(next,"","");
    JSONObject loaded=(JSONObject)invoke("open",new JSONObject());
    String proof=loaded.optString("legacyRepair","");
    byte[] source=java.security.MessageDigest.getInstance("SHA-256").digest(original.getBytes("UTF-8"));
    StringBuilder hex=new StringBuilder();
    for(byte c:source)hex.append(String.format(Locale.ROOT,"%02x",c&255));
    if(proof.equals(SECOND+"/"+hex))staged++;
    store.close();
   }
   result.putInt("afterReopen",staged);
   {
    int negative=0;
    for(int i=0;i<9;i++){
     setup(ctx,20+i);
     JSONObject origin=makeBook(3,FIRST);
     JSONObject write=change(3,SECOND,FIRST).put("replace",false);
     write.getJSONObject("next").getJSONArray("people").getJSONObject(1).put("name","Edited");
     JSONArray people=origin.getJSONArray("people");
     switch(i){
      case 0:people.getJSONObject(1).put("name","unknown");break;
      case 1:people.getJSONObject(1).getJSONObject("alert").put("time","08:31");break;
      case 2:people.getJSONObject(1).getJSONObject("alert").put("ahead","1");break;
      case 3:origin.put("rev",FOURTH);people.remove(2);break;
      case 4:people.put(0,people.getJSONObject(1));break;
      case 5:origin.put("opaque","x");break;
      case 6:write.put("replace",true);break;
      case 7:people.getJSONObject(0).put("date","2004-03-01");break;
      case 8:people.getJSONObject(1).getJSONObject("alert").put("hidden","S");break;
     }
     write.put("legacyPrevious",origin.toString());
     check(SECOND.equals(invoke("commit",write)),"edit preserved");store.close();
     JSONObject loaded=(JSONObject)invoke("open",new JSONObject());
     if(!loaded.has("legacyRepair"))negative++;
     store.close();
    }
    result.putInt("untrustedIgnored",negative);
    setup(ctx,46);
    JSONObject z=change(3,SECOND,FIRST).put("replace",false).put("legacyPrevious",makeBook(3,FIRST).toString());
    z.getJSONObject("next").getJSONArray("people").getJSONObject(0).put("name","Edited");
    SQLiteDatabase db=store.getWritableDatabase();
    db.execSQL("CREATE TEMP TRIGGER fail_recovery BEFORE INSERT ON entries WHEN NEW.k='legacyRepair' BEGIN SELECT RAISE(ABORT,'Test only'); END");
    boolean failed=false;
    try{invoke("commit",z);}catch(SQLiteException|IllegalStateException intended){failed=true;}
    check(failed,"metadata failure");store.close();snapshot(makeBook(3,FIRST),"","");
    check(SECOND.equals(invoke("commit",z)),"retry");
    JSONObject loaded=(JSONObject)invoke("open",new JSONObject());
    check(loaded.has("legacyRepair"),"proof");
    String approval=loaded.getString("legacyRepair");
    Method m=api.getDeclaredMethod("canRepair",String.class);m.setAccessible(true);
    check(Boolean.TRUE.equals(m.invoke(store,approval)),"current");
    check(Boolean.FALSE.equals(m.invoke(store,approval+"0")),"tampered");
    ContentValues changed=new ContentValues();
    changed.put("v",makeBook(3,SECOND).toString());
    check(store.getWritableDatabase().update("entries",changed,"k=?",new String[]{"people"})==1,"control");
    check(Boolean.FALSE.equals(m.invoke(store,approval)),"stale data under same revision");
    check(!((JSONObject)invoke("open",new JSONObject())).has("legacyRepair"),"proof invalidated");
    store.close();result.putBoolean("rollbackAndStale",true);
   }
   int offered=0,declined=0,staleBlocked=0;
   String old=makeBook(3,FIRST).toString();
   for(int test=0;test<18;test++){
    setup(ctx,60+test);
    JSONObject b=change(3,SECOND,FIRST).put("replace",false).put("legacyPrevious",old);
    JSONObject current=b.getJSONObject("next");
    JSONArray rows=current.getJSONArray("people");
    rows.getJSONObject(1).put("name","Changed once");
    if(test==1||test==11||test==14)rows.remove(1);
    check(SECOND.equals(invoke("commit",b)),"edit one");
    store.close();
    JSONObject prev=(JSONObject)invoke("open",new JSONObject());
    String one=prev.getString("legacyRepair");
    Method verify=api.getDeclaredMethod("canRepair",String.class);verify.setAccessible(true);
    check(Boolean.TRUE.equals(verify.invoke(store,one)),"earlier");
    JSONObject c=change(3,THIRD,SECOND).put("replace",false).put("legacyUnresolved",old);
    JSONObject last=c.getJSONObject("next");
    JSONArray editing=last.getJSONArray("people");
    editing.getJSONObject(1).put("name","Edited again");
    editing.getJSONObject(0).put("name","Second edit");
    switch(test){
     case 1: editing.remove(1);break;
     case 2: editing.remove(2);break;
     case 3: editing.put(makeBook(4,FIRST).getJSONArray("people").getJSONObject(3));break;
     case 4: c.put("legacyUnresolved",old.replace("08:30","09:30"));break;
     case 5: c.put("replace",true);break;
     case 6: c.put("legacyBasis","");break;
     case 7: c.put("legacyPrevious",old);break;
     case 8: c.put("legacyUnresolved",old+" ");break;
     case 9: c.put("legacyUnresolved",new JSONObject(old));break;
     case 10: c.put("legacyUnresolved",old.replace(FIRST,FOURTH));break;
     case 11: break; // returning a deleted id must not inherit the old consent
     case 12: last.put("other","untested");break;
     case 13: editing.getJSONObject(0).put("future",1);break;
     case 14: case 15: case 16: case 17:
      c.remove("legacyUnresolved");c.put("legacyPrevious",current.toString());
      if(test==17)editing.put(makeBook(4,FOURTH).getJSONArray("people").getJSONObject(3));
      if(test==16&&code>=62){
       store.getWritableDatabase().execSQL("CREATE TEMP TRIGGER failed_window BEFORE INSERT ON entries WHEN NEW.k='legacyFallback' BEGIN SELECT RAISE(ABORT,'Test only'); END");
       boolean failed=false;
       try{invoke("commit",c);}catch(SQLiteException|IllegalStateException e){failed=true;}
       check(failed,"second proof failure");
       store.close();snapshot(current,"","");
       check(Boolean.TRUE.equals(verify.invoke(store,one)),"rollback witness");
       result.putBoolean("pairRollback",true);
      }
      break;
    }
    check(THIRD.equals(invoke("commit",c)),"edit two");
    store.close();
    JSONObject after=(JSONObject)invoke("open",new JSONObject());
    check(after.getJSONObject("book").toString().equals(last.toString()),"newest");
    check(Boolean.FALSE.equals(verify.invoke(store,one)),"stale");
    staleBlocked++;
    String primary=after.optString("legacyRepair",""),older=after.optString("legacyFallback","");
    boolean actual=Boolean.TRUE.equals(verify.invoke(store,THIRD+one.substring(32)));
    if(test<=3){
     if(primary.equals(THIRD+one.substring(32))&&older.isEmpty()&&actual)offered++;
     if(test==0&&actual){
      JSONObject d=change(3,FOURTH,THIRD).put("replace",false).put("legacyUnresolved",old);
      d.getJSONObject("next").getJSONArray("people").getJSONObject(1).put("name","Another edit");
      check(FOURTH.equals(invoke("commit",d)),"edit three");store.close();
      JSONObject finalState=(JSONObject)invoke("open",new JSONObject());
      check((FOURTH+one.substring(32)).equals(finalState.optString("legacyRepair")),"third receipt");
      check(Boolean.FALSE.equals(verify.invoke(store,primary)),"stale after three");
      result.putBoolean("threeEdits",true);
     }
    }else if(test==15||test==16){
     if(older.equals(THIRD+one.substring(32))&&actual&&primary.length()==97&&!primary.equals(older)&&Boolean.TRUE.equals(verify.invoke(store,primary)))offered++;
     if(actual){
      ContentValues changed=new ContentValues();changed.put("v",makeBook(3,THIRD).toString());
      check(store.getWritableDatabase().update("entries",changed,"k=?",new String[]{"people"})==1,"control");
      check(Boolean.FALSE.equals(verify.invoke(store,older))&&Boolean.FALSE.equals(verify.invoke(store,primary)),"content");
      result.putBoolean("pairRevoked",true);
     }
    }else{
     if(!actual&&older.isEmpty()&&((test==14||test==17)?primary.length()==97:primary.isEmpty()))declined++;
    }
    check(store.getReadableDatabase().isDatabaseIntegrityOk(),"integrity");
    store.close();
   }
   result.putInt("recoveryMatches",offered);
   result.putInt("refusedBoundaries",declined);
   result.putInt("staleRejected",staleBlocked);
   continuity(ctx,code);
   if(code==64||code==65||code==66||code==67||code==68||code==69||code==71){
    edgeCases(ctx);
    check(invalid==6&&staged==2&&result.getInt("untrustedIgnored")==9&&result.getBoolean("rollbackAndStale"),"contract");
    check(offered==6&&declined==12&&staleBlocked==18&&result.getBoolean("pairRollback")&&
      result.getBoolean("threeEdits")&&result.getBoolean("pairRevoked"),"recovery");
    check(result.getInt("positiveContinuity")==8&&result.getInt("negativeContinuity")==9&&
      result.getInt("lostEvidenceMask")==0&&result.getBoolean("metadataRollback"),"continuity");
    check(result.getInt("edgeMatched")==3&&result.getInt("edgeBlocked")==11&&result.getInt("edgeFailures")==0,"edge cases");
   }
   finish(Activity.RESULT_OK,result);
  }catch(Throwable err){
   result.putString("exception",err.getClass().getSimpleName());
   for(StackTraceElement e:err.getStackTrace())if(e.getClassName().equals(getClass().getName()))result.putInt("line",e.getLineNumber());
   finish(Activity.RESULT_CANCELED,result);
  }
 }
}
