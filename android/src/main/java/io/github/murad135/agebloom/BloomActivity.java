package io.github.murad135.agebloom;

import android.app.Activity;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.ViewTreeObserver;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.window.OnBackInvokedDispatcher;
import java.io.IOException;
import android.content.*;
import android.webkit.WebMessage;
import android.webkit.WebMessagePort;
import android.net.Uri;
import android.util.Base64;
import org.json.JSONObject;

public final class BloomActivity extends Activity {
    private WebView page;
    private BasicAge basic;
    private View loading;
    private final FrameGate frames=new FrameGate();
    private boolean pageDrawn,admitting,forwardedDown;
    private String uiLanguage="system",uiTheme="system";
    private boolean recovery,settingsKnown;
    private volatile boolean mainAssetFailed;
    private int nativeNightMode;
    private float fontScale;
    private void appearance(String key,String value){
        if(value==null)return;
        if("language".equals(key)&&value.matches("ar|ckb|de|en|es|fr|it|nl|pt|tr|pl|cs|el|sv|ro|uk|ru|system"))
            uiLanguage=value;
        if("theme".equals(key)&&value.matches("dark|light|system"))uiTheme=value;
    }
    // Retained only across a configuration recreation in this process.
    private JSONObject position,restore;
    private boolean ready,resumed;
    @Override public Object onRetainNonConfigurationInstance(){return position;}
    private WebMessagePort channel;
    private DocumentTransfer document;
    private int nextPicker=100;
    private boolean interrupted;
    private String preparedBook,preparedRevision;

    private void prepareBook(Context context){
        LocalBook.IO.execute(()->{
            try{
                LocalBook store=LocalBook.get(context);
                // Missing books require a validated legacy payload. This never creates a book.
                JSONObject loaded=store.open(new JSONObject());
                preparedBook=new JSONObject().put("type","book").put("payload",loaded).toString();
                preparedRevision=loaded.getJSONObject("book").getString("rev");
            }catch(Exception unavailable){preparedBook=null;}
        });
    }
    private static final String ORIGIN="https://appassets.androidplatform.net/";

    private String seenRevision,writingRevision,previousChoices;
    private int statusSerial;
    private Boolean wasEnabled;
    private boolean retryBackground,permissionPending;

    // Read the widget snapshot exactly once, on the same queue as user edits.
    // Never send the presentation JSON or the stored reminder IDs to WebView.
    private void refreshStatus(boolean force){
        if(!ready||channel==null)return;
        final int serial=++statusSerial;
        final Context context=getApplicationContext();
        final Boolean last=wasEnabled;
        final boolean retry=retryBackground;
        LocalBook.IO.execute(()->{
            try{
                boolean enabled=BloomSchedule.enabled(context);
                boolean resync=retry||last!=null&&last!=enabled;
                boolean synced=!resync||BloomSchedule.recover(context);
                JSONObject state=BloomSchedule.state(context);
                String version=state.optString("choiceVersion","");
                JSONObject slots=BloomWidget.slots(context,state);
                String stamp=version+":"+slots.toString();
                runOnUiThread(()->{
                    if(serial!=statusSerial||channel==null||!ready)return;
                    if(resync)backgroundResult(synced);
                    if(force||permissionPending||wasEnabled==null||enabled!=wasEnabled)reply("permission",enabled);
                    permissionPending=false;
                    wasEnabled=enabled;
                    if(force||retry||!stamp.equals(previousChoices)){
                        previousChoices=stamp;reply("choiceVersion",version);reply("slots",slots);
                    }
                    if(interrupted){interrupted=false;reply("interrupted",true);}
                    if(restore!=null){reply("restorePosition",restore);restore=null;}
                });
            }catch(Exception unavailable){
                runOnUiThread(()->{
                    if(channel==null||serial!=statusSerial)return;
                    wasEnabled=null;previousChoices=null;retryBackground=true;
                    reply("permission",false);reply("error",true);
                });
            }
        });
    }
    private void backgroundResult(boolean ok){
        retryBackground=!ok;
        reply("backgroundStatus",ok);
    }
    private void reply(String type,Object value){
        reply(type,value,null,null,null);
    }
    private void reply(String type,Object value,String anchor,String primary,String fallback){
        if(channel==null)return;
        try{channel.postMessage(new WebMessage(new JSONObject().put("type",type).put("payload",value)
                .put("legacyAnchor",anchor).put("legacyRepair",primary).put("legacyFallback",fallback).toString()));}
        catch(Exception ignored){}
    }
    // The packaged document can ask whether its latest state is drawable.
    // No user data or accessibility settings are needed for this exchange.
    private int answerFrame;
    private void awaitAnswerFrame(int sequence){
        final WebView view=page;
        final WebMessagePort port=channel;
        if(sequence<=0||view==null||port==null||!admitting||!resumed||!hasWindowFocus())return;
        answerFrame=sequence;
        try{
            view.postVisualStateCallback(sequence,new WebView.VisualStateCallback(){
                @Override public void onComplete(long id){
                    if(view!=page||channel!=port||answerFrame!=id||id!=sequence)return;
                    answerFrame=0;
                    if(admitting&&resumed&&hasWindowFocus()&&!isDestroyed()&&!isFinishing())
                        reply("answerFrame",sequence);
                }
            });
        }catch(IllegalStateException unavailable){
            answerFrame=0; // The document also tolerates a missing response.
        }
    }
    private void handle(WebMessage message){
        String op="",requestId="";
        try{
            String raw=message.getData();
            if(raw==null||raw.length()>3000000)return;
            JSONObject m=new JSONObject(raw);
            final String operation=m.getString("type");
            op=operation;requestId=m.optString("request","");
            if("cancelDocument".equals(op)){
                if(document!=null&&document.request.equals(requestId))stopDocument();
                return;
            }
            if("forgetPosition".equals(op)){
                position=restore=null;seenRevision=writingRevision=null;previousChoices=null;ready=false;statusSerial++;
                stopDocument();protectContent(hasWindowFocus());return;
            }
            if(!ready&&!"readBook".equals(operation))return;
            if("verifyLegacy".equals(operation)){
                final String token=m.getString("payload"),rev=m.getString("rev");
                if(!admitting||!resumed||!hasWindowFocus()||writingRevision!=null||!rev.equals(seenRevision)||
                    token.length()!=130||!token.matches("[a-f0-9]{32}/[a-f0-9]{64}/[a-f0-9]{32}")||
                    !token.startsWith(rev+"/"))return;
                final WebMessagePort port=channel;
                LocalBook.IO.execute(()->{
                    LocalBook store=LocalBook.get(getApplicationContext());
                    boolean allowed=false;
                    try{allowed=store.canRepair(token.substring(0,97));}
                    catch(RuntimeException unavailable){/* keep warning, never acknowledge on failure */}
                    final boolean verified=allowed;
                    runOnUiThread(()->{
                        if(channel!=port||!ready||!resumed||!admitting||!hasWindowFocus())return;
                        boolean same=writingRevision==null&&rev.equals(seenRevision)&&store.current(rev);
                        reply("legacyVerified",verified&&same?token:"");
                    });
                });
                return;
            }
            if("answerFrame".equals(operation)){
                Object ticket=m.opt("payload");
                if(raw.length()<=64&&m.length()==2&&ticket instanceof Integer)
                    awaitAnswerFrame((Integer)ticket);
                return;
            }
            if("readBook".equals(operation)||"writeBook".equals(operation)||"preference".equals(operation)){
                JSONObject body=m.getJSONObject("payload");
                if("preference".equals(operation))appearance(body.optString("key"),body.optString("value"));
                if("writeBook".equals(operation)){
                    if(writingRevision!=null)throw new IllegalStateException("Save pending");
                    writingRevision=body.getJSONObject("next").getString("rev");
                }
                LocalBook.IO.execute(()->{
                    try{
                        LocalBook store=LocalBook.get(getApplicationContext());
                        if("readBook".equals(operation)){
                            String loaded=preparedBook!=null&&store.current(preparedRevision)?preparedBook:
                                new JSONObject().put("type","book").put("payload",store.open(body)).toString();
                            preparedBook=null;preparedRevision=null;
                            runOnUiThread(()->{
                                if(channel==null)return;
                                try{channel.postMessage(new WebMessage(loaded));ready=true;}
                                catch(RuntimeException unavailable){reply("storageFailure",operation);}
                            });
                        }else if("writeBook".equals(operation)){
                            String revision=store.commit(body);
                            String anchor=store.legacyAnchor();
                            String primary=store.committedRepair(),fallback=store.committedFallback();
                            boolean synced=BloomSchedule.recover(getApplicationContext());
                            runOnUiThread(()->{
                                if(!revision.equals(writingRevision)||channel==null)return;
                                writingRevision=null;seenRevision=revision;
                                reply("committed",revision,anchor,primary,fallback);backgroundResult(synced);
                                protectContent(hasWindowFocus());
                            });
                        }else store.preference(body);
                    }catch(LocalBook.MigrationRequired missing){
                        runOnUiThread(()->reply("legacyNeeded",true));
                    }catch(Exception unavailable){
                        String request=body.optJSONObject("next")==null?"":body.optJSONObject("next").optString("rev");
                        runOnUiThread(()->{
                            if(channel==null)return;
                            if(request.equals(writingRevision))writingRevision=null;
                            try{channel.postMessage(new WebMessage(new JSONObject().put("type","storageFailure")
                                .put("payload",operation).put("request",request).toString()));}
                            catch(Exception ignored){}
                        });
                    }
                });
                return;
            }
            if(!ready)return;
            if("sync".equals(operation)){
                JSONObject data=m.getJSONObject("payload");
                LocalBook.IO.execute(()->{
                    boolean explicit=!data.isNull("change");
                    try{
                        boolean synced=BloomSchedule.receive(getApplicationContext(),data);
                        runOnUiThread(()->backgroundResult(synced));
                    }
                    catch(Exception unavailable){
                        runOnUiThread(()->{
                            previousChoices=null;retryBackground=true;
                            reply("error",true);
                        });
                    }
                    if(explicit)runOnUiThread(()->refreshStatus(true));
                });
                return;
            }
            if("position".equals(operation)){
                if(raw.length()<=2048)position=m.getJSONObject("payload");
                return;
            }
            if("status".equals(operation)){
                JSONObject styles=m.optJSONObject("payload");
                if(styles!=null){
                    appearance("language",styles.optString("language"));
                    appearance("theme",styles.optString("theme"));
                    settingsKnown=true;
                }
                if(m.has("rev"))seenRevision=m.getString("rev");
                protectContent(hasWindowFocus());
                refreshStatus(true);
                return;
            }
            boolean picker="open".equals(op)||"image".equals(op)||"file".equals(op);
            if(picker&&(!requestId.matches("[0-9a-f]{32}")||document!=null||nextPicker>65535))
                throw new IllegalStateException("Document unavailable");
            if(!hasWindowFocus()||!resumed)throw new IllegalStateException("Not in focus");
            if("request".equals(op)){
                if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=android.content.pm.PackageManager.PERMISSION_GRANTED)
                    requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},20);
                else startActivity(new Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                    .putExtra(android.provider.Settings.EXTRA_APP_PACKAGE,getPackageName()));
            }else if("pin".equals(op)){
                JSONObject selection=m.getJSONObject("payload");
                if(!LocalBook.get(this).current(selection.getString("rev")))throw new IllegalStateException("Stale selection");
                BloomWidget.pin(this,selection);
            }else if("open".equals(op)){
                String revision=m.getString("rev");
                if(!LocalBook.get(this).current(revision))throw new IllegalStateException("Changed");
                launchDocument(requestId,op,revision,null,new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*"));
            }else if("image".equals(op)||"file".equals(op)||"share".equals(op)){
                byte[] data=Base64.decode(m.getString("payload"),Base64.NO_WRAP);
                boolean file="file".equals(op);
                if(file&&!LocalBook.get(this).current(m.getString("rev")))throw new IllegalStateException("stale export");
                if(data.length<16||data.length>(file?1048576:2097152))throw new IOException();
                if(file?!new String(data,0,11,"US-ASCII").equals("AgeBloom/1\n"):
                    !(data[0]==(byte)137&&data[1]==80&&data[2]==78&&data[3]==71&&
                      data[4]==13&&data[5]==10&&data[6]==26&&data[7]==10))throw new IOException();
                if("share".equals(op)){
                    Intent share=new Intent(Intent.ACTION_SEND).setType("image/png")
                        .putExtra(Intent.EXTRA_STREAM,CardProvider.offer(this,data))
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(Intent.createChooser(share,null));
                }else{
                    launchDocument(requestId,op,file?m.getString("rev"):null,data,
                        new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(file?"application/octet-stream":"image/png")
                            .putExtra(Intent.EXTRA_TITLE,file?"AgeBloom.abloom":"AgeBloom.png"));
                }
            }
        }catch(Exception failure){
            if(!requestId.isEmpty())answer(requestId,op,"error",true);
            else reply("share".equals(op)?"shareError":"error",true);
        }
    }
    private void launchDocument(String request,String kind,String revision,byte[] bytes,Intent intent){
        document=new DocumentTransfer(this,nextPicker++,request,kind,revision,bytes);
        try{
            startActivityForResult(intent.addCategory(Intent.CATEGORY_OPENABLE)
                .putExtra(Intent.EXTRA_LOCAL_ONLY,true),document.code);
        }catch(RuntimeException failed){stopDocument();throw failed;}
    }
    private void stopDocument(){
        if(document!=null)document.cancel();
        document=null;
    }
    private void answer(String request,String kind,String type,Object payload){
        if(channel==null)return;
        try{channel.postMessage(new WebMessage(new JSONObject().put("request",request).put("kind",kind)
            .put("type",type).put("payload",payload).toString()));}
        catch(Exception unavailable){reply("error",true);}
    }
    void documentResult(DocumentTransfer task,String type,Object payload){
        if(document!=task)return;
        stopDocument();
        answer(task.request,task.kind,type,payload);
    }
    @Override protected void onSaveInstanceState(Bundle out){
        super.onSaveInstanceState(out);
        // Only the request sequence and interruption flag may survive recreation.
        out.putInt("nextPicker",nextPicker);
        out.putBoolean("wasPicking",document!=null||interrupted);
    }
    @Override protected void onActivityResult(int req,int result,Intent intent){
        super.onActivityResult(req,result,intent);
        DocumentTransfer task=document;
        if(task==null||task.code!=req)return;
        if(result!=RESULT_OK){task.finish("cancelled",true);return;}
        Uri uri=intent==null?null:intent.getData();
        if(uri==null||!"content".equals(uri.getScheme())||uri.getAuthority()==null
                ||(getPackageName()+".card").equals(uri.getAuthority())){
            task.finish("error",true);return;
        }
        task.start(uri);
    }
    @Override public void onRequestPermissionsResult(int id,String[] permissions,int[] grants){
        super.onRequestPermissionsResult(id,permissions,grants);
        if(id==20)refreshStatus(true);
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        fontScale=getResources().getConfiguration().fontScale;
        if(state!=null){
            nextPicker=state.getInt("nextPicker",100);
            interrupted=state.getBoolean("wasPicking",false);
        }
        if(Build.VERSION.SDK_INT>=33)setRecentsScreenshotEnabled(false);
        else getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        restore=position=(JSONObject)getLastNonConfigurationInstance();
        Context context=getApplicationContext();
        try{
            android.content.pm.PackageInfo provider=WebView.getCurrentWebViewPackage();
            if(provider!=null && provider.versionName!=null &&
                Integer.parseInt(provider.versionName.split("\\.")[0])>=100){
                prepareBook(context);page=new WebView(this);
            }
        }catch(RuntimeException unavailable){android.util.Log.w("AgeBloom","WebView unavailable");}
        if(page==null){showNative(false);return;}
        page.setSaveEnabled(false);
        page.setSaveFromParentEnabled(false);
        page.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        // View-level content capture opt-out starts at API 30. The
        // window is already FLAG_SECURE on older supported releases.
        if(Build.VERSION.SDK_INT>=30)
            page.setImportantForContentCapture(View.IMPORTANT_FOR_CONTENT_CAPTURE_NO_EXCLUDE_DESCENDANTS);
        page.setFilterTouchesWhenObscured(true);
        page.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        WebSettings settings = page.getSettings();
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccess(false);
        settings.setBlockNetworkLoads(true);
        settings.setGeolocationEnabled(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setDomStorageEnabled(true);
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);
        // Only the packaged, script-hashed page runs here. No network, file access or JS interface.
        settings.setJavaScriptEnabled(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        page.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView view,String url){
                if(mainAssetFailed||view!=page||channel!=null||!ORIGIN.equals(url))return;
                view.postVisualStateCallback(1,new WebView.VisualStateCallback(){
                    @Override public void onComplete(long id){
                        if(mainAssetFailed||view!=page||loading==null||isDestroyed()||isFinishing())return;
                        ViewGroup parent=(ViewGroup)loading.getParent();
                        if(parent!=null)parent.removeView(loading);
                        loading=null;
                        view.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);
                        pageDrawn=true;
                        protectContent(hasWindowFocus());
                    }
                });
                WebMessagePort[] pair=view.createWebMessageChannel();
                WebMessagePort bound=pair[0];channel=bound;
                channel.setWebMessageCallback(new WebMessagePort.WebMessageCallback(){
                    @Override public void onMessage(WebMessagePort source,WebMessage message){
                        if(bound==channel&&view==page)handle(message);
                    }
                });
                view.postWebMessage(new WebMessage("AgeBloom/1",new WebMessagePort[]{pair[1]}),Uri.parse(ORIGIN));
            }
            @Override public boolean onRenderProcessGone(WebView view,android.webkit.RenderProcessGoneDetail detail){
                if(view==page)recoverPage();
                return true;
            }
            @Override public void onReceivedError(WebView view,WebResourceRequest request,android.webkit.WebResourceError error){
                if(request.isForMainFrame()&&view==page)view.post(()->{
                    if(view==page&&!pageDrawn)recoverPage();
                });
            }
            @Override public boolean shouldOverrideUrlLoading(WebView w, WebResourceRequest request) {
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView w, WebResourceRequest request) {
                if(request.isForMainFrame() && "GET".equals(request.getMethod()) &&
                    ORIGIN.equals(request.getUrl().toString())){
                    try{
                        return new WebResourceResponse("text/html","UTF-8",context.getAssets().open("index.html"));
                    }catch(IOException unavailable){
                        // Returning an empty response may still produce a successful
                        // onPageFinished. Do not let it uncover a blank document.
                        mainAssetFailed=true;
                        runOnUiThread(()->{if(w==page)recoverPage();});
                    }
                }
                return new WebResourceResponse("text/plain", "UTF-8", null);
            }
        });
        // All request restrictions and callbacks are already installed.
        // Let the packaged document start streaming while the UI thread
        // builds the native cover. The visual and touch gates stay in place.
        page.loadUrl(ORIGIN);
        android.widget.FrameLayout root = new android.widget.FrameLayout(this){
            @Override protected void onMeasure(int widthSpec,int heightSpec){
                // Use the inset side for the last fractional pixel column.
                // Recompute on rotation, resizing and display changes. Do not
                // rescale the document, affect zoom, or move a full-width page.
                if(page!=null&&page.getParent()==this){
                    LayoutParams params=(LayoutParams)page.getLayoutParams();
                    int left=getPaddingLeft(),right=getPaddingRight();
                    int width=MeasureSpec.getSize(widthSpec)-left-right;
                    int guard=(left+right>0&&MeasureSpec.getMode(widthSpec)==MeasureSpec.EXACTLY)
                        ?PageWidth.edge(width,getResources().getDisplayMetrics().densityDpi):0;
                    params.leftMargin=left>right?guard:0;
                    params.rightMargin=right>=left?guard:0;
                }
                super.onMeasure(widthSpec,heightSpec);
            }
        };
        root.addView(page);
        loading=RenderScreen.loading(this);
        root.addView(loading);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                android.graphics.Insets safe = insets.getInsets(WindowInsets.Type.systemBars()
                    | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(safe.left,safe.top,safe.right,safe.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(root);
        // Leave initial input focus to Android. Requesting it here can
        // compete with a screen reader's virtual cursor before interaction.
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::navigateBack);
        }
    }

    private void navigateBack() {
        if(page==null||!pageDrawn){finish();return;}
        WebView current=page;
        current.evaluateJavascript("typeof bloomBack==='function' && bloomBack()", handled -> {
            if (current==page&&!"true".equals(handled)) finish();
        });
    }
    @Override public void onBackPressed() { if(page!=null)navigateBack();else finish(); }
    private void protectContent(boolean focused){
        boolean show=focused&&resumed;
        if(show&&ready&&seenRevision!=null){
            LocalBook store=LocalBook.get(this);
            if(!store.current(seenRevision)&&(writingRevision==null||!store.current(writingRevision))){
                show=false;
                reply("bookChanged",store.revision());
            }
        }
        View root=findViewById(android.R.id.content);
        if(root==null)return;
        float alpha=show?1f:0f;
        if(root.getAlpha()!=alpha)root.setAlpha(alpha);
        boolean allow=show&&pageDrawn;
        if(!allow||!admitting){
            if(root.getImportantForAccessibility()!=View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS)
                root.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        }
        if(allow==admitting)return;
        admitting=allow;
        if(!allow){answerFrame=0;frames.cover();return;}
        // A split-screen tap can give us focus *before* Android delivers the
        // original touch. Admit gestures begun after the uncovered frame only.
        final int ticket=frames.begin();
        Runnable open=()->{
            if(!admitting||!resumed||!hasWindowFocus()||isFinishing()||isDestroyed())return;
            // A screen reader can activate a node without a touch or key event.
            // Restore semantic access and pointer access at the same boundary.
            if(frames.submitted(ticket,android.os.SystemClock.uptimeMillis()))
                root.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);
        };
        ViewTreeObserver observer=root.getViewTreeObserver();
        if(Build.VERSION.SDK_INT>=29&&root.isHardwareAccelerated()){
            observer.registerFrameCommitCallback(open);
        }else{
            // Another pre-draw listener can cancel traversal. Only advance
            // after an actual draw. Android forbids removal inside onDraw.
            observer.addOnDrawListener(new ViewTreeObserver.OnDrawListener(){
                boolean scheduled;
                @Override public void onDraw(){
                    if(scheduled)return;
                    scheduled=true;
                    root.postOnAnimation(()->{
                        if(observer.isAlive())observer.removeOnDrawListener(this);
                        open.run();
                    });
                }
            });
        }
        root.postInvalidateOnAnimation();
    }
    @Override public boolean dispatchTouchEvent(MotionEvent e){
        int action=e.getActionMasked();
        boolean eligible=admitting&&frames.accepts(e.getDownTime());
        if(action==MotionEvent.ACTION_DOWN)forwardedDown=eligible;
        if(!forwardedDown)return true;
        if(!eligible){
            forwardedDown=false;
            MotionEvent stop=MotionEvent.obtain(e);
            stop.setAction(MotionEvent.ACTION_CANCEL);
            try{super.dispatchTouchEvent(stop);}finally{stop.recycle();}
            return true;
        }
        if(action==MotionEvent.ACTION_UP||action==MotionEvent.ACTION_CANCEL)forwardedDown=false;
        return super.dispatchTouchEvent(e);
    }
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        switch(e.getKeyCode()){
            case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_NUMPAD_ENTER:
            case KeyEvent.KEYCODE_SPACE:
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_BUTTON_A:
                if(!admitting||!frames.accepts(e.getDownTime()))return true;
        }
        return super.dispatchKeyEvent(e);
    }
    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        protectContent(focused);
        if(focused&&isInMultiWindowMode())refreshStatus(false);
    }
    @Override protected void onPause() {
        resumed=false;
        if(ready){
            statusSerial++;permissionPending=true;
            reply("permissionPending",true);
        }
        protectContent(false);
        if(page!=null)page.onPause();
        super.onPause();
    }
    @Override protected void onResume() {
        super.onResume();
        resumed=true;
        protectContent(hasWindowFocus());
        if(basic!=null){basic.refresh();return;}
        if(page!=null){page.onResume();refreshStatus(false);}
    }
    private void detachPage(){
        frames.cover();admitting=pageDrawn=ready=forwardedDown=false;
        statusSerial++;
        WebView old=page;page=null;loading=null;
        WebMessagePort port=channel;channel=null;
        if(old!=null)LocalBook.IO.execute(()->{preparedBook=preparedRevision=null;});
        position=restore=null;
        seenRevision=writingRevision=previousChoices=null;
        stopDocument();
        if(port!=null){
            try{port.close();}catch(RuntimeException alreadyGone){/* renderer may have closed the channel */}
        }
        if(old!=null){
            ViewGroup parent=(ViewGroup)old.getParent();
            if(parent!=null)parent.removeView(old);
            old.destroy();
        }
    }
    private void recoverPage(){
        interrupted|=document!=null;
        detachPage();
        if(isFinishing()||isDestroyed())return;
        // Never replay an edit, permission, picker, transfer or a share.
        showNative(true);
    }
    private int nightMode(){
        return getResources().getConfiguration().uiMode&android.content.res.Configuration.UI_MODE_NIGHT_MASK;
    }
    private void updateNative(){
        nativeNightMode=nightMode();
        frames.cover();
        admitting=false;
        if(recovery)RenderScreen.show(this,uiLanguage,uiTheme);
        else if(basic!=null)basic.applyAppearance(uiLanguage,uiTheme);
        else basic=new BasicAge(this,uiLanguage,uiTheme);
        pageDrawn=true;
        protectContent(hasWindowFocus());
    }
    private void showNative(boolean failed){
        recovery=failed;
        updateNative();
        if(settingsKnown)return;
        // Keep the native calculator available even when SQLite cannot be read.
        Context context=getApplicationContext();
        LocalBook.IO.execute(()->{
            final String[] existing;
            try{existing=LocalBook.get(context).existingAppearance();}
            catch(RuntimeException unavailable){return;}
            if(existing==null)return;
            runOnUiThread(()->{
                if(isFinishing()||isDestroyed()||page!=null||settingsKnown)return;
                String priorLanguage=uiLanguage,priorTheme=uiTheme;
                appearance("language",existing[0]);appearance("theme",existing[1]);
                if(!priorLanguage.equals(uiLanguage)||!priorTheme.equals(uiTheme))updateNative();
            });
        });
    }
    @Override public void onConfigurationChanged(android.content.res.Configuration config){
        super.onConfigurationChanged(config);
        if(fontScale!=config.fontScale && config.fontScale>0f && Float.isFinite(config.fontScale)){
            fontScale=config.fontScale;
            if(isFinishing()||isDestroyed())return;
            // Text in the fallback screens uses Android sp units. Let Android
            // inflate it with the updated metrics, as it did before.
            if(page==null){recreate();return;}
            // Retain the live document and its accessibility tree. Derive an
            // absolute zoom from the current scale, never from the previous zoom.
            WebSettings settings=page.getSettings();
            int percent=Math.max(1,(int)(fontScale*100f));
            if(settings.getTextZoom()!=percent)settings.setTextZoom(percent);
            page.invalidate();
        }
        if((basic!=null||recovery)&&"system".equals(uiTheme)&&nativeNightMode!=nightMode())
            updateNative();
    }
    @Override protected void onDestroy() {
        detachPage();
        super.onDestroy();
    }
}
