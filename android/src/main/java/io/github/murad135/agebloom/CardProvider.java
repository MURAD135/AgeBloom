package io.github.murad135.agebloom;

import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.os.SystemClock;
import android.provider.OpenableColumns;
import java.io.*;
import java.util.UUID;

// One read-only, short-lived content URI. No paths supplied by callers.
public final class CardProvider extends ContentProvider {
    private static final long LIFETIME=300000L;
    private static byte[] bytes;
    private static Uri current;
    private static long expires;
    // Called under the provider lock. Handler time excludes deep sleep.
    private static boolean available(Uri u){
        if(current!=null&&SystemClock.elapsedRealtime()>=expires){current=null;bytes=null;}
        return current!=null&&current.equals(u);
    }
    static Uri offer(Context c,byte[] png){
        Uri id=Uri.parse("content://"+c.getPackageName()+".card/"+UUID.randomUUID());
        synchronized(CardProvider.class){current=id;bytes=png;expires=SystemClock.elapsedRealtime()+LIFETIME;}
        new android.os.Handler(c.getMainLooper()).postDelayed(()->{
            synchronized(CardProvider.class){if(id.equals(current)){current=null;bytes=null;}}
        },LIFETIME);
        return id;
    }
    public boolean onCreate(){return true;}
    public String getType(Uri u){return "image/png";}
    public Cursor query(Uri u,String[] cols,String selection,String[] args,String order){
        synchronized(CardProvider.class){
            if(!available(u))return null;
            if(cols==null)cols=new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE};
            MatrixCursor cursor=new MatrixCursor(cols);MatrixCursor.RowBuilder row=cursor.newRow();
            for(String k:cols)row.add(OpenableColumns.DISPLAY_NAME.equals(k)?"AgeBloom.png":OpenableColumns.SIZE.equals(k)?Integer.valueOf(bytes.length):null);
            return cursor;
        }
    }
    @Override public ParcelFileDescriptor openFile(Uri u,String mode)throws FileNotFoundException{
        final byte[] data;
        synchronized(CardProvider.class){if(!"r".equals(mode)||!available(u))throw new FileNotFoundException();data=bytes;}
        return openPipeHelper(u,"image/png",null,data,(output,uri,mime,opt,buf)->{
            try(OutputStream out=new ParcelFileDescriptor.AutoCloseOutputStream(output)){out.write(buf);}catch(IOException cancelled){}
        });
    }
    public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
    public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
    public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
}
