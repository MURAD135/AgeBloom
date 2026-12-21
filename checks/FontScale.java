package io.github.murad135.agebloom;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.res.Configuration;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebView;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Standalone instrumentation for a dedicated synthetic preview with a modern WebView.
 * Exercises the Activity callback directly. Never changes system settings or reads a field.
 * Also test a real system font change and screen reader gestures on a disposable device.
 */
public final class FontScale extends Instrumentation {
    private static final String PREVIEW = "io.github.murad135.agebloom.preview";

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    private static WebView browser(View root) {
        if (root instanceof WebView) return (WebView) root;
        if (root instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) root;
            for (int i = 0; i < group.getChildCount(); i++) {
                WebView child = browser(group.getChildAt(i));
                if (child != null) return child;
            }
        }
        return null;
    }

    @Override public void onStart() {
        Bundle report = new Bundle();
        int status = Activity.RESULT_CANCELED;
        try {
            if (!PREVIEW.equals(getTargetContext().getPackageName())) throw new IllegalStateException();
            Intent launch = new Intent().setClassName(PREVIEW, "io.github.murad135.agebloom.BloomActivity")
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            Activity activity = startActivitySync(launch);
            ActivityInfo info = getTargetContext().getPackageManager().getActivityInfo(launch.getComponent(), 0);
            boolean declared = (info.configChanges & ActivityInfo.CONFIG_FONT_SCALE) != 0;
            report.putBoolean("handlesFontScale", declared);
            AtomicReference<WebView> attached = new AtomicReference<>();
            long until = SystemClock.elapsedRealtime() + 10000;
            while (attached.get() == null && SystemClock.elapsedRealtime() < until) {
                runOnMainSync(() -> {
                    View root = activity.findViewById(android.R.id.content);
                    WebView page = browser(root);
                    if (page != null && page.isAttachedToWindow() && page.isShown()
                            && activity.hasWindowFocus() && root.getAlpha() == 1f
                            && root.getImportantForAccessibility() == View.IMPORTANT_FOR_ACCESSIBILITY_AUTO) {
                        attached.set(page);
                    }
                });
                if (attached.get() == null) SystemClock.sleep(32);
            }
            if (attached.get() == null) throw new IllegalStateException();
            AtomicReference<RuntimeException> failure = new AtomicReference<>();
            runOnMainSync(() -> {
                Configuration original = new Configuration(activity.getResources().getConfiguration());
                try {
                    WebView page = attached.get();
                    int[] expected = {115, 85, 150, 200, 100};
                    float[] scales = {1.15f, 0.85f, 1.5f, 2f, 1f};
                    if (original.fontScale != 1f || page.getSettings().getTextZoom() != 100)
                        throw new IllegalStateException();
                    int correct = 0;
                    for (int i = 0; i < scales.length; i++) {
                        Configuration next = new Configuration(original);
                        next.fontScale = scales[i];
                        activity.onConfigurationChanged(next);
                        int zoom = page.getSettings().getTextZoom();
                        report.putInt("percent" + i, zoom);
                        if (zoom == expected[i] && page.isAttachedToWindow()
                                && page == browser(activity.findViewById(android.R.id.content))) correct++;
                    }
                    report.putInt("retainedAndScaled", correct);
                } catch (RuntimeException e) {
                    failure.set(e);
                } finally {
                    try {
                        activity.onConfigurationChanged(original);
                    } catch (RuntimeException e) {
                        failure.set(e);
                    }
                }
            });
            if (failure.get() != null) throw failure.get();
            if (declared && report.getInt("retainedAndScaled") == 5) status = Activity.RESULT_OK;
        } catch (Exception e) {
            report.putString("failure", e.getClass().getSimpleName());
        }
        finish(status, report);
    }
}
