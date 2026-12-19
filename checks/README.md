# Checking AgeBloom

Created & Developed by Murad Adnan Khayoon · إنشاء وتطوير مراد عدنان خيون

Use a spare profile and synthetic records. No production key or service connection is needed.

## Browser and local storage

Regenerate `index.html` with `python assemble.py`. After installing Playwright and its Chromium browser in your development environment, run `python checks/run_browser.py`. The runner starts a new process per group, respects the existing timeouts and returns an error if any group fails. Use the optional `CHROMIUM_PATH` environment variable to select another compatible Chromium executable.

Run `python test_rebuild.py path/to/preview.apk path/to/release.aab` to compare both embedded documents with a fresh local assembly. This does not verify a signature or exercise a device.

## Android logic on the JVM

Build the preview, then compile the two checks against its Java output. In PowerShell with a JDK on the path and ANDROID_HOME set, run from the root.

```powershell
$compiled = 'android/build/intermediates/javac/preview/compilePreviewJavaWithJavac/classes'
$cp = "$compiled;$env:ANDROID_HOME/platforms/android-36/android.jar"
New-Item -ItemType Directory -Force -Path dist/jvm | Out-Null
javac -cp $cp -d dist/jvm checks/DateChecks.java checks/GateCases.java
java -cp "dist/jvm;$cp" io.github.murad135.agebloom.DateChecks
java -cp "dist/jvm;$cp" io.github.murad135.agebloom.GateCases
```

DateChecks checks the original day anchor in a shorter month, the first valid time after a clock gap, the earlier offset in an overlap, reminder eligibility and previously delivered years. GateCases checks stale callbacks and gestures across hidden and uncovered frames. These checks do not replace device tests.

## Web packaging and offline updates

Use `python distribution/build_web.py dist/candidate` in a new output directory. For these three checks set `CHROMIUM_PATH` to an installed Chrome or Edge executable. Use two different local PWA archives, each made with this packaging format. Use a fresh test output directory and profile for every run. The test servers only bind to loopback.

```sh
python distribution/pwa/test_offline.py previous.zip dist/candidate/offline/AgeBloom-PWA.zip dist/offline-test
python distribution/pwa/test_update_edges.py previous.zip dist/candidate/offline/AgeBloom-PWA.zip
python distribution/pwa/test_reopen.py dist/candidate/offline/AgeBloom-PWA.zip dist/reopen-profile
```

## Before a public release

Check the exact packages on phones and tablets in both orientations. Include older WebView, clock changes, large lists, multi-window focus, accessibility, low storage and interrupted transfers. After a saved test entry, verify a renderer restart retains committed data without restoring a passphrase or replaying an operation. A tap on a covered pane should first reveal it. Activate a visible control with a new gesture.

Keep the cold activity and first visible result times separate. Preserve all attempts against the two-second criterion. Measure battery and heat on physical hardware. Run a continuous one-hour endurance test and then a separate six-hour test when the rendering or lifecycle code changes. Never infer a production pass from the presence of a development branch.
