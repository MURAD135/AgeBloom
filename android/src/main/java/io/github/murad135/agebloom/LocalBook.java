package io.github.murad135.agebloom;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import org.json.JSONObject;
import org.json.JSONArray;
import org.json.JSONException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.HashSet;
import java.time.LocalDate;
import java.time.LocalTime;

/** One writer for all Activities. Acknowledgements follow commit and a fresh read. */
final class LocalBook extends SQLiteOpenHelper {
    static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static LocalBook instance;
    private volatile String revision;
    private volatile String widgetEpoch;
    // IO-thread only. Never contains names, dates, contact IDs or reminder values.
    private String legacyAnchor;
    String legacyAnchor(){return legacyAnchor;}
    // Only read immediately after commit on IO. Opaque equality checks, never row contents.
    private String lastRepair,lastFallback;
    String committedRepair(){return lastRepair;}
    String committedFallback(){return lastFallback;}
    static final class MigrationRequired extends JSONException {
        MigrationRequired(){super("Uninitialized");}
    }
    String widgetEpoch(){return widgetEpoch;}
    boolean current(String rev){return rev.equals(revision);}
    String revision(){return revision;}
    static synchronized LocalBook get(Context c){
        if(instance==null)instance=new LocalBook(c.getApplicationContext());
        return instance;
    }
    private final java.io.File marker, database;
    private LocalBook(Context c){
        // The platform's default recovery may delete the only copy. Stop instead.
        super(c,"agebloom-local.db",null,1,damaged->{
            try{damaged.close();}catch(RuntimeException ignored){}
            throw new android.database.sqlite.SQLiteDatabaseCorruptException("Read suspended");
        });
        database=c.getDatabasePath("agebloom-local.db");
        marker=new java.io.File(c.getNoBackupFilesDir(),"book.initialized");
    }
    private SQLiteDatabase checkedDatabase(){
        if(marker.exists()&&(!database.isFile()||database.length()==0))
            throw new IllegalStateException("Missing local data");
        return getWritableDatabase();
    }
    private void markInitialized(){
        try{
            if(!marker.isFile()&&!marker.createNewFile())throw new java.io.IOException();
        }catch(java.io.IOException failure){throw new IllegalStateException("Storage unavailable",failure);}
    }
    void prepare(){checkedDatabase();}
    @Override public void onConfigure(SQLiteDatabase db){
        db.execSQL("PRAGMA synchronous=FULL");
    }
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE entries (k TEXT PRIMARY KEY NOT NULL,v TEXT NOT NULL)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){
        throw new IllegalStateException("Unsupported data version");
    }
    private String read(SQLiteDatabase db,String key){
        try(Cursor cursor=db.query("entries",new String[]{"v"},"k=?",new String[]{key},null,null,null)){
            return cursor.moveToFirst()?cursor.getString(0):null;
        }
    }
    private void persist(SQLiteDatabase db,String key,String value){
        ContentValues row=new ContentValues();row.put("k",key);row.put("v",value);
        if(db.insertWithOnConflict("entries",null,row,SQLiteDatabase.CONFLICT_REPLACE)==-1)
            throw new IllegalStateException("Storage unavailable");
    }
    private static final java.util.regex.Pattern ID=java.util.regex.Pattern.compile("[0-9a-f]{32}");
    private static final java.util.regex.Pattern TIME=java.util.regex.Pattern.compile("[0-9]{2}:[0-9]{2}");
    private static final java.util.regex.Pattern UNSAFE=java.util.regex.Pattern.compile("[\\x00-\\x1f\\u202a-\\u202e]");
    private static void check(JSONObject book)throws JSONException{
        JSONArray people=book.getJSONArray("people");
        if(!(book.get("version") instanceof Integer)||book.getInt("version")!=1||people.length()>1000||
            !(book.get("rev") instanceof String)||!book.getString("rev").matches("([a-f0-9]{32})?"))
            throw new JSONException("schema");
        HashSet<String> ids=new HashSet<>();

        for(int i=0;i<people.length();i++){
            JSONObject p=people.getJSONObject(i);
            String id=p.getString("id"),name=p.getString("name");
            LocalDate date=LocalDate.parse(p.getString("date"));
            if(!(p.get("id") instanceof String)||!(p.get("name") instanceof String)||!(p.get("date") instanceof String)
              ||UNSAFE.matcher(name).find()||!ID.matcher(id).matches()||!ids.add(id)||name.trim().isEmpty()||name.length()>48||
              date.getYear()<1800||date.getYear()>9999||!date.toString().equals(p.getString("date")))throw new JSONException("entry");
            if(p.has("alert")){
                JSONObject alert=p.getJSONObject("alert");
                if(!(alert.get("ahead") instanceof Integer))throw new JSONException("lead");
                int ahead=alert.getInt("ahead");
                if(ahead!=0&&ahead!=1&&ahead!=7)throw new JSONException("lead");
                if(!(alert.get("time") instanceof String)||!TIME.matcher(alert.getString("time")).matches())throw new JSONException("time");
                LocalTime.parse(alert.getString("time"));
            }
        }
    }
    private static void checkNewDates(JSONObject book,JSONObject prior)throws JSONException{
        String latest=LocalDate.now(java.time.ZoneOffset.ofHours(14)).toString();
        java.util.Map<String,String> unchanged=new java.util.HashMap<>();
        if(prior!=null){
            JSONArray rows=prior.getJSONArray("people");
            for(int i=0;i<rows.length();i++){
                JSONObject p=rows.getJSONObject(i);unchanged.put(p.getString("id"),p.getString("date"));
            }
        }
        JSONArray rows=book.getJSONArray("people");
        for(int i=0;i<rows.length();i++){
            JSONObject p=rows.getJSONObject(i);String date=p.getString("date");
            if(date.compareTo(latest)>0&&!date.equals(unchanged.get(p.getString("id"))))throw new JSONException("future");
        }
    }

    // Only call on IO. Never authorize an alarm or a widget from a stale preference.
    JSONObject project(JSONObject presentation)throws JSONException{
        SQLiteDatabase db=checkedDatabase();
        String encoded=read(db,"people");
        if(encoded==null)throw new JSONException("uninitialized");
        JSONObject book=new JSONObject(encoded);check(book);
        String epoch=read(db,"widgetEpoch");
        return BookProjection.apply(presentation,book,epoch==null?"":epoch);
    }
    private static final String[] OPTIONS={"language","theme","tone"};
    // Recovery must not initialize a missing book or touch any rows for people.
    // This runs on IO only when no settings have arrived from the web page.
    String[] existingAppearance(){
        if(!marker.isFile()||!database.isFile()||database.length()==0)return null;
        try(SQLiteDatabase db=SQLiteDatabase.openDatabase(database.getPath(),null,
                SQLiteDatabase.OPEN_READONLY|SQLiteDatabase.NO_LOCALIZED_COLLATORS,
                damaged->{throw new android.database.sqlite.SQLiteDatabaseCorruptException("Read suspended");})){
            return new String[]{read(db,"language"),read(db,"theme")};
        }
    }
    // Presentation stores choices, never another readable address book. All
    // access is serialized with book writes on IO, including receiver work.
    String presentation(){return read(checkedDatabase(),"presentation");}
    void savePresentation(String encoded){
        SQLiteDatabase db=checkedDatabase();
        persist(db,"presentation",encoded);
        if(!encoded.equals(read(db,"presentation")))throw new IllegalStateException("Settings readback");
    }
    JSONObject open(JSONObject data)throws JSONException{
        SQLiteDatabase db=checkedDatabase();
        String bytes=read(db,"people");
        if(bytes==null){
            if(marker.exists())throw new IllegalStateException("Missing book");
            // Only initialize from a fully validated legacy book, never from a failed read.
            if(!data.has("legacy"))throw new MigrationRequired();
            JSONObject old=data.getJSONObject("legacy");
            check(old);
            bytes=old.toString();
            db.beginTransaction();
            try{
                if(read(db,"people")!=null)throw new IllegalStateException("Already initialized");
                persist(db,"people",bytes);
                db.setTransactionSuccessful();
            }finally{db.endTransaction();}
            if(!bytes.equals(read(db,"people")))throw new IllegalStateException("Readback failed");
        }
        JSONObject book=new JSONObject(bytes);check(book);markInitialized();
        // Keep compatibility metadata out of display options. Do not fetch
        // the potentially large presentation or book a second time.
        JSONObject options=new JSONObject();
        String epoch="",anchor=null,recovery=null,alternate=null;
        try(Cursor cursor=db.rawQuery("SELECT k,v FROM entries WHERE k IN ('widgetEpoch','legacyAnchor','legacyRepair','legacyFallback','language','theme','tone')",null)){
            while(cursor.moveToNext()){
                String key=cursor.getString(0),value=cursor.getString(1);
                if("widgetEpoch".equals(key))epoch=value;
                else if("legacyAnchor".equals(key))anchor=value;
                else if("legacyRepair".equals(key))recovery=value;
                else if("legacyFallback".equals(key))alternate=value;
                else options.put(key,value);
            }
        }
        widgetEpoch=epoch;legacyAnchor=anchor;
        revision=book.getString("rev");
        String ticket=repairTicket(recovery,bytes,revision);
        return new JSONObject().put("book",book).put("options",options).put("legacyAnchor",anchor)
                .put("legacyRepair",ticket).put("legacyFallback",fallbackTicket(alternate,recovery,ticket));
    }
    void preference(JSONObject data)throws JSONException{
        String key=data.getString("key"),value=data.getString("value");
        if(!java.util.Arrays.asList(OPTIONS).contains(key)||!value.matches("[a-z]{2,10}"))throw new JSONException("setting");
        persist(checkedDatabase(),key,value);
    }
    // The page first verifies the legacy bytes against its current snapshot.
    // Accept a boundary only if SQLite independently observes the same
    // ordered rows across this transaction. A shorter prefix must already
    // have a certificate for the generation we are replacing.
    private static final java.util.regex.Pattern BASIS=java.util.regex.Pattern.compile(
        "(?:[0-9a-f]{32})?/(?:[0-9a-f]{32})?/(?:0|[1-9][0-9]{0,2}|1000)");
    private static String certify(JSONObject data,JSONObject before,JSONObject next,String previous)throws JSONException{
        Object candidate=data.opt("legacyBasis");
        if(data.optBoolean("replace")||!(candidate instanceof String)||before.length()!=3||next.length()!=3)return "";
        String basis=(String)candidate;
        if(basis.length()>70||!BASIS.matcher(basis).matches())return "";
        int slash=basis.indexOf('/');
        if(!before.getString("rev").equals(basis.substring(0,slash)))return "";
        int count=Integer.parseInt(basis.substring(basis.lastIndexOf('/')+1));
        JSONArray a=before.getJSONArray("people"),b=next.getJSONArray("people");
        if(count>a.length()||count>b.length()||(count<a.length()&&!basis.equals(previous)))return "";
        for(int i=0;i<count;i++){
            JSONObject p=a.getJSONObject(i),q=b.getJSONObject(i);
            if(p.length()!=(p.has("alert")?4:3)||q.length()!=p.length()||
               (p.has("alert")&&p.getJSONObject("alert").length()!=2)||
               !p.toString().equals(q.toString()))return "";
        }
        return next.getString("rev")+basis.substring(slash);
    }
    // The ordinary copy may lag behind a committed edit when the process
    // shuts down. Keep a current receipt and, only after two directly
    // verified edits, one additional source digest in the same transaction.
    // Digests are for byte equality, not encryption or authentication.
    private static String hash(String text){
        try{
            java.security.MessageDigest digest=java.security.MessageDigest.getInstance("SHA-256");
            byte[] bytes=digest.digest(text.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            StringBuilder result=new StringBuilder(64);
            for(byte b:bytes)result.append(Character.forDigit((b&255)>>>4,16)).append(Character.forDigit(b&15,16));
            return result.toString();
        }catch(java.security.NoSuchAlgorithmException e){throw new IllegalStateException("Digest unavailable",e);}
    }
    private static final java.util.regex.Pattern DIGEST=java.util.regex.Pattern.compile("[a-f0-9]{64}");
    private static String repairTicket(String receipt,String current,String rev){
        if(receipt==null||receipt.length()!=162||current==null||rev==null||rev.length()!=32||
            !receipt.startsWith(rev+"/")||receipt.charAt(97)!='/'||
            !DIGEST.matcher(receipt.substring(33,97)).matches()||
            !receipt.substring(98).equals(hash(current)))return null;
        return receipt.substring(0,97);
    }
    private static String fallbackTicket(String alternate,String receipt,String ticket){
        if(ticket==null||alternate==null||alternate.length()!=227||!alternate.startsWith(receipt+"/"))return null;
        String earlier=alternate.substring(163);
        if(!DIGEST.matcher(earlier).matches()||ticket.endsWith(earlier))return null;
        return ticket.substring(0,33)+earlier;
    }
    boolean canRepair(String ticket){
        if(ticket==null||ticket.length()!=97)return false;
        SQLiteDatabase db=checkedDatabase();
        String recovery=read(db,"legacyRepair");
        String primary=repairTicket(recovery,read(db,"people"),revision);
        return ticket.equals(primary)||ticket.equals(fallbackTicket(read(db,"legacyFallback"),recovery,primary));
    }
    private static boolean knownFields(JSONObject book)throws JSONException{
        if(book.length()!=3)return false;
        JSONArray people=book.getJSONArray("people");
        for(int i=0;i<people.length();i++){
            JSONObject p=people.getJSONObject(i);
            if(p.length()!=(p.has("alert")?4:3)||p.has("alert")&&p.getJSONObject("alert").length()!=2)return false;
        }
        return true;
    }
    // If the user edited again while a warning was outstanding, only a
    // byte-exact previously certified copy is eligible. Do not let an ID
    // that disappeared and was subsequently imported re-enter the cache.
    // When its bytes are no longer visible, disallow any growth in IDs.
    private static boolean noReusedIds(JSONObject before,JSONObject next,JSONObject source)throws JSONException{
        HashSet<String> active=new HashSet<>(),old=new HashSet<>();
        JSONArray existing=before.getJSONArray("people"),target=next.getJSONArray("people");
        for(int i=0;i<existing.length();i++)active.add(existing.getJSONObject(i).getString("id"));
        if(source!=null){
            JSONArray rows=source.getJSONArray("people");
            for(int i=0;i<rows.length();i++)old.add(rows.getJSONObject(i).getString("id"));
        }
        for(int i=0;i<target.length();i++){
            String id=target.getJSONObject(i).getString("id");
            if(!active.contains(id)&&(source==null||old.contains(id)))return false;
        }
        return true;
    }
    private static JSONObject carriedSource(String raw,String digest,JSONObject before,JSONObject next,
                                             String ticket,String fallback){
        if(digest==null||ticket==null)return null;
        if(!ticket.endsWith("/"+digest)&&(fallback==null||!fallback.endsWith("/"+digest)))return null;
        try{
            JSONObject old=new JSONObject(raw);
            check(old);
            if(!knownFields(old)||!noReusedIds(before,next,old))return null;
            return old;
        }catch(JSONException|java.time.DateTimeException invalid){return null;}
    }
    // Accept only the exact empty representation written by writeLegacySubset.
    // A missing key, a read failure or another revision proves nothing.
    private static boolean confirmedEmpty(JSONObject data,String revision){
        if(revision.length()!=32||data.has("legacyBasis")||data.has("legacyUnresolved"))return false;
        return ("{\"version\":1,\"rev\":\""+revision+"\",\"people\":[]}").equals(data.opt("legacyPrevious"));
    }
    private static String receipt(JSONObject data,JSONObject before,JSONObject next,String encoded,String previous){
        Object input=data.opt("legacyPrevious");
        if(!(input instanceof String)||data.optBoolean("replace")||data.has("legacyBasis")||data.has("legacyUnresolved")||
            before.length()!=3||next.length()!=3)return "";
        String raw=(String)input;
        if(raw.isEmpty()||raw.length()>500000)return "";
        try{
            JSONObject source=new JSONObject(raw);
            check(source);
            if(source.length()!=3)return "";
            JSONArray old=source.getJSONArray("people"),a=before.getJSONArray("people"),b=next.getJSONArray("people");
            if(old.length()==0||old.length()>a.length())return "";
            String from=source.getString("rev"),to=before.getString("rev");
            boolean same=from.equals(to);
            if(!same&&old.length()!=a.length()&&!(to+"/"+from+"/"+old.length()).equals(previous))return "";
            // A cache from the same generation may contain an ordered subset.
            // For a different generation require the entire certified prefix.
            java.util.Map<String,String> target=new java.util.HashMap<>();
            for(int i=0;i<b.length();i++){
                JSONObject row=b.getJSONObject(i);
                target.put(row.getString("id"),row.toString());
            }
            boolean changed=false;
            int pos=0;
            for(int i=0;i<old.length();i++){
                JSONObject row=old.getJSONObject(i);
                if(row.length()!=(row.has("alert")?4:3)||(row.has("alert")&&row.getJSONObject("alert").length()!=2))return "";
                String id=row.getString("id");
                if(same)while(pos<a.length()&&!a.getJSONObject(pos).getString("id").equals(id))pos++;
                String canonical=row.toString();
                if(pos>=a.length()||!canonical.equals(a.getJSONObject(pos++).toString()))return "";
                if(!canonical.equals(target.get(id)))changed=true;
            }
            // Even an untouched subset gets a different revision when a
            // row outside it is edited. Without this receipt neither the
            // old subset nor the previous source could be proved on restart.
            return changed||old.length()<a.length()?next.getString("rev")+"/"+hash(raw)+"/"+hash(encoded):"";
        }catch(JSONException|java.time.DateTimeException invalid){return "";}
    }
    private static boolean pureAppend(JSONObject before,JSONObject next)throws JSONException{
        JSONArray a=before.getJSONArray("people"),b=next.getJSONArray("people");
        if(b.length()<=a.length())return false;
        for(int i=0;i<a.length();i++)
            if(!a.getJSONObject(i).toString().equals(b.getJSONObject(i).toString()))return false;
        return true;
    }
    // Optional transaction metadata, scoped to the primary receipt only.
    // All its source IDs still existed after the last commit. Absence or
    // damage disables carry across appends. No names or ID list are kept.
    private static String intactStamp(String proof){return hash("intact/1/"+proof);}
    String commit(JSONObject data)throws JSONException{
        if(!(data.opt("expected") instanceof String)||(data.has("replace")&&!(data.get("replace") instanceof Boolean)))
            throw new JSONException("Invalid operation");
        SQLiteDatabase db=checkedDatabase();
        JSONObject next=data.getJSONObject("next");check(next);
        String bytes=next.toString(),expected=data.getString("expected");
        if(next.getString("rev").length()!=32||next.getString("rev").equals(expected))throw new JSONException("revision");
        String anchor,repair,fallback="",intact;
        db.beginTransaction();
        try{
            String encoded=read(db,"people");
            JSONObject before=encoded==null?null:new JSONObject(encoded);
            if(before==null||!before.getString("rev").equals(expected))
                throw new IllegalStateException("Stale revision");
            check(before);
            checkNewDates(next,data.optBoolean("replace")?null:before);
            String previous=read(db,"legacyAnchor");
            String oldReceipt=read(db,"legacyRepair"),oldWindow=read(db,"legacyFallback");
            String oldIntact=read(db,"legacyIntact");
            anchor=data.has("legacyUnresolved")?"":certify(data,before,next,previous);
            repair=receipt(data,before,next,bytes,previous);
            if(!repair.isEmpty()&&(!knownFields(before)||!knownFields(next)))repair="";
            // A new receipt was matched row by row to 'before'. Reversing
            // the set test also proves no older ID disappeared in 'next'.
            boolean allRetained=!repair.isEmpty()&&noReusedIds(next,before,null);
            if(oldReceipt!=null&&!oldReceipt.isEmpty()&&!data.optBoolean("replace")
                    &&knownFields(before)&&knownFields(next)){
                String pending=repairTicket(oldReceipt,encoded,expected);
                if(pending!=null){
                    String older=fallbackTicket(oldWindow,oldReceipt,pending);
                    if(!data.has("legacyBasis")&&data.opt("legacyUnresolved") instanceof String&&!data.has("legacyPrevious")){
                        String raw=data.getString("legacyUnresolved");
                        String digest=raw.isEmpty()||raw.length()>500000?null:hash(raw);
                        JSONObject source=carriedSource(raw,digest,before,next,pending,older);
                        if(source!=null){
                            repair=next.getString("rev")+"/"+digest+"/"+hash(bytes);
                            // The selected source may be the fallback. Do not
                            // infer its ID set from the primary receipt.
                            allRetained=noReusedIds(next,source,null);
                        }
                    }else{
                        boolean noGrowth=noReusedIds(before,next,null);
                        boolean intactBefore=oldIntact!=null&&oldIntact.equals(intactStamp(oldReceipt));
                        // An append cannot reuse a source ID if every such
                        // ID is still present and the whole prefix is intact.
                        boolean append=!noGrowth&&intactBefore&&pureAppend(before,next);
                        boolean anchored=!anchor.isEmpty()&&!data.has("legacyPrevious");
                        if((anchored&&(noGrowth||append))||(noGrowth&&confirmedEmpty(data,expected))){
                            repair=next.getString("rev")+"/"+pending.substring(33)+"/"+hash(bytes);
                            allRetained=anchored&&intactBefore&&(append||noReusedIds(next,before,null));
                            // The optional stamp cannot certify the older slot.
                            if(noGrowth&&older!=null)fallback=repair+"/"+older.substring(33);
                        }else if(!repair.isEmpty()&&!repair.substring(33,97).equals(pending.substring(33))
                                &&(noGrowth||append)){
                            fallback=repair+"/"+pending.substring(33);
                        }
                    }
                }
            }
            intact=allRetained?intactStamp(repair):"";
            persist(db,"people",bytes);
            if(previous!=null||!anchor.isEmpty())persist(db,"legacyAnchor",anchor);
            if(!repair.isEmpty()||oldReceipt!=null)persist(db,"legacyRepair",repair);
            if(!fallback.isEmpty()||oldWindow!=null)persist(db,"legacyFallback",fallback);
            if(!intact.isEmpty()||oldIntact!=null)persist(db,"legacyIntact",intact);
            // A replacement must never inherit consent from a previous book with matching IDs.
            if(data.optBoolean("replace"))persist(db,"widgetEpoch",next.getString("rev"));
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
        if(!bytes.equals(read(db,"people"))||!anchor.equals(java.util.Objects.toString(read(db,"legacyAnchor"),""))||
            !repair.equals(java.util.Objects.toString(read(db,"legacyRepair"),""))||
            !fallback.equals(java.util.Objects.toString(read(db,"legacyFallback"),""))||
            !intact.equals(java.util.Objects.toString(read(db,"legacyIntact"),"")))
            throw new IllegalStateException("Readback failed");
        legacyAnchor=anchor;
        lastRepair=repair.isEmpty()?null:repair.substring(0,97);
        lastFallback=fallbackTicket(fallback,repair,lastRepair);
        if(data.optBoolean("replace"))widgetEpoch=next.getString("rev");
        revision=next.getString("rev");return revision;
    }
}
