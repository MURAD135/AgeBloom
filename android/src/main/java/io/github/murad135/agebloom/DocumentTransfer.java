package io.github.murad135.agebloom;

import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.net.Uri;
import android.os.CancellationSignal;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Base64;
import java.io.*;
import java.lang.ref.WeakReference;
import java.util.concurrent.*;

/** One SAF transaction. The picker and the provider have different lifetimes.
 * No path is accepted. Never persist an imported file, a card or a passphrase. */
final class DocumentTransfer {
    private static final int LIMIT=1024*1024;
    private static final Handler MAIN=new Handler(Looper.getMainLooper());
    private static ThreadPoolExecutor worker(String name){
        return new ThreadPoolExecutor(0,1,10,TimeUnit.SECONDS,new SynchronousQueue<>(),
            action->new Thread(action,name));
    }
    // A provider that ignores cancellation must not spawn unbounded workers.
    private static final ExecutorService IO=worker("AgeBloom document");
    private static final ExecutorService CLOSE=worker("AgeBloom cancellation");
    private final WeakReference<BloomActivity> owner;
    private final CancellationSignal cancellation=new CancellationSignal();
    private final Context context;
    final String request,kind,revision;
    final int code;
    private byte[] content;
    private volatile boolean cancelled;
    private volatile Closeable stream;
    private volatile long deadline;
    private final Runnable timeout=()->finish("error",true);
    DocumentTransfer(BloomActivity activity,int code,String request,String kind,String revision,byte[] data){
        owner=new WeakReference<>(activity);
        context=activity.getApplicationContext();
        this.code=code;this.request=request;this.kind=kind;this.revision=revision;content=data;
    }
    // Main thread. The caller still checks that this is its active request.
    void finish(String type,Object value){
        BloomActivity activity=owner.get();
        if(cancelled||activity==null)return;
        if(deadline!=0&&(SystemClock.elapsedRealtime()>=deadline||!current())){
            type="error";value=true;
        }
        activity.documentResult(this,type,value);
    }
    void cancel(){
        cancelled=true;
        MAIN.removeCallbacks(timeout);
        content=null;
        owner.clear();
        if(deadline==0)return;
        try{
            CLOSE.execute(()->{
                try{cancellation.cancel();}catch(RuntimeException ignored){}
                try{Closeable active=stream;if(active!=null)active.close();}catch(Exception ignored){}
            });
        }catch(RejectedExecutionException busy){/* response already invalidated */}
    }
    private boolean current(){
        return revision==null||LocalBook.get(context).current(revision);
    }
    private void check()throws IOException{
        if(cancelled||SystemClock.elapsedRealtime()>=deadline||!current())throw new IOException();
    }
    private AssetFileDescriptor open(Uri uri,String mode)throws IOException{
        check();
        AssetFileDescriptor file=context.getContentResolver().openAssetFileDescriptor(uri,mode,cancellation);
        if(file==null)throw new IOException();
        return file;
    }
    private byte[] read(Uri uri,byte[] compare)throws IOException{
        ByteArrayOutputStream imported=compare==null?new ByteArrayOutputStream():null;
        try(AssetFileDescriptor file=open(uri,"r");InputStream in=file.createInputStream()){
            stream=in;
            byte[] buf=new byte[8192];int total=0;
            while(true){
                check();
                int n=in.read(buf);
                if(n==-1)break;
                if(n==0||total+n>(compare==null?LIMIT:compare.length))throw new IOException();
                if(compare==null)imported.write(buf,0,n);
                else for(int i=0;i<n;i++)if(buf[i]!=compare[total+i])throw new IOException();
                total+=n;
            }
            if(compare!=null&&total!=compare.length)throw new IOException();
        }finally{stream=null;}
        check();
        return imported==null?null:imported.toByteArray();
    }
    void start(Uri uri){
        if(deadline!=0||cancelled)return;
        final byte[] bytes=content;
        content=null;
        deadline=SystemClock.elapsedRealtime()+45000;
        MAIN.postDelayed(timeout,45000);
        try{IO.execute(()->{
            try{
                if("open".equals(kind)){
                    String data=Base64.encodeToString(read(uri,null),Base64.NO_WRAP);
                    MAIN.post(()->finish("data",data));
                }else{
                    if(bytes==null)throw new IOException();
                    try(AssetFileDescriptor file=open(uri,"wt");OutputStream out=file.createOutputStream()){
                        stream=out;
                        check();
                        out.write(bytes);
                    }finally{stream=null;}
                    // Closing the stream alone cannot confirm persistence.
                    // Verify both a portable backup and a saved card.
                    read(uri,bytes);
                    check();
                    MAIN.post(()->finish("saved",true));
                }
            }catch(Exception failure){MAIN.post(()->finish("error",true));}
        });}catch(RejectedExecutionException busy){finish("error",true);}
    }
}
