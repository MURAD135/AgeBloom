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
    private static final java.util.regex.Pattern UNSAFE=java.util.regex.Pattern.compile("[\\x00-\\x1f\\u202a-\\u202e]");
    private static void check(JSONObject book)throws JSONException{
        JSONArray people=book.getJSONArray("people");
        if(book.getInt("version")!=1||people.length()>1000||!book.getString("rev").matches("([a-f0-9]{32})?"))
            throw new JSONException("schema");
        HashSet<String> ids=new HashSet<>();

        for(int i=0;i<people.length();i++){
            JSONObject p=people.getJSONObject(i);
            String id=p.getString("id"),name=p.getString("name");
            LocalDate date=LocalDate.parse(p.getString("date"));
            if(!(p.get("id") instanceof String)||!(p.get("name") instanceof String)
              ||UNSAFE.matcher(name).find()||!ID.matcher(id).matches()||!ids.add(id)||name.trim().isEmpty()||name.length()>48||
              date.getYear()<1800||date.getYear()>9999||!date.toString().equals(p.getString("date")))throw new JSONException("entry");
            if(p.has("alert")){
                JSONObject alert=p.getJSONObject("alert");
                int ahead=alert.getInt("ahead");
                if(ahead!=0&&ahead!=1&&ahead!=7)throw new JSONException("lead");
                if(!alert.getString("time").matches("[0-9]{2}:[0-9]{2}"))throw new JSONException("time");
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
        String saved=read(db,"widgetEpoch");
        widgetEpoch=saved==null?"":saved;
        revision=book.getString("rev");
        JSONObject options=new JSONObject();
        for(String key:OPTIONS)options.put(key,read(db,key));
        return new JSONObject().put("book",book).put("options",options);
    }
    void preference(JSONObject data)throws JSONException{
        String key=data.getString("key"),value=data.getString("value");
        if(!java.util.Arrays.asList(OPTIONS).contains(key)||!value.matches("[a-z]{2,10}"))throw new JSONException("setting");
        persist(checkedDatabase(),key,value);
    }
    String commit(JSONObject data)throws JSONException{
        SQLiteDatabase db=checkedDatabase();
        JSONObject next=data.getJSONObject("next");check(next);
        String bytes=next.toString(),expected=data.getString("expected");
        if(next.getString("rev").length()!=32||next.getString("rev").equals(expected))throw new JSONException("revision");
        db.beginTransaction();
        try{
            String before=read(db,"people");
            if(before==null||!new JSONObject(before).getString("rev").equals(expected))
                throw new IllegalStateException("Stale revision");
            checkNewDates(next,data.optBoolean("replace")?null:new JSONObject(before));
            persist(db,"people",bytes);
            // A replacement must never inherit consent from a previous book with matching IDs.
            if(data.optBoolean("replace"))persist(db,"widgetEpoch",next.getString("rev"));
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
        if(!bytes.equals(read(db,"people")))throw new IllegalStateException("Readback failed");
        if(data.optBoolean("replace"))widgetEpoch=next.getString("rev");
        revision=next.getString("rev");return revision;
    }
}
