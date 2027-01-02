# AgeBloom · عُمري

**إنشاء وتطوير مراد عدنان خيون** · **Created & Developed by Murad Adnan Khayoon**

هذا فرع تطوير لمعاينة Android **0.9.3-beta51**، البناء 71. أدخل تاريخ الميلاد في الحقل الأول أو اختر «كتابة التاريخ» أو «الهجري القمري». بعد التأكيد يظهر العمر، ويمكنك التمرير إلى عيد الميلاد والإحصائيات والتقويمات ومحطات العمر. تعمل الحاسبة دون حساب أو اتصال بالإنترنت. في حقل التاريخ الهجري، راجع المقابل الميلادي قبل التأكيد. تظهر علامة التقدير أيضًا لشهر ذي الحجة 1419 هـ بسبب اختلاف رُصد في الوثائق المطبوعة. إذا كان يوم 30 من شهر تاريخي خارج جدول الجهاز، ألغِ الإدخال واختر «كتابة التاريخ» لإدخال الميلادي المطبوع في وثيقتك إن وُجد. في نافذة النسخة الاحتياطية تتوزع الأزرار بحسب طول التسمية والمساحة المتاحة. عند تكبير الخط يمكن التمرير داخل النافذة. تظهر تنبيهات التخزين بلغة واجهة التطبيق حتى بعد إعادة الفتح أو تغيير اللغة.

إذا أوقفت إشعارات التطبيق في Android، يبقى التذكير في سجل الشخص. يمكنك إلغاؤه دون منح الإذن. افتح «أشخاص» ثم عدّل الشخص، واختر «متوقف» من حقل التذكير واضغط «حفظ». يمكنك التراجع باختيار الموعد السابق قبل الحفظ. تعديل الاسم وحده يحافظ على الموعد. إذا اخترت يومًا أو سبعة أيام قبل الموعد، تظهر عبارة التقديم في عنوان الحقل ويبقى عدد الأيام ظاهرًا في القائمة.

Build 71 is an Android test build. Start with your birth date, confirm it and scroll down for your age, next birthday, totals, calendar dates and timeline. The calendar buttons let you bring a particular date to the top. The live countdown uses elapsed time while the list of future birthdays uses calendar days. This branch also includes the embedded page source and offline packaging tools. See [changes and limitations](CHANGELOG.md). In Hijri entry, wait for the Gregorian preview and confirm it before using the date. The estimate marker includes Dhu al-Hijjah 1419 AH because printed dates can differ. If the calendar cannot represent day 30 of a historical month, cancel and choose “Type a date” to enter the Gregorian date from your record, if available. On a short screen, backup actions expand to fit their labels and move to another row when needed. You can scroll inside the dialog with larger text. Storage warnings use the current interface language after reopening the app or changing languages.

When Android notifications are blocked, existing reminders stay in the book. To remove one without granting permission, edit the person in People, choose Off and select Save. Choose the saved schedule again to undo this before saving. Changing the name alone keeps the reminder. For reminders one or seven days in advance, the field label shows that the reminder is early and the selected item shows the number of days.

عند اجتماع عدّة تذكيرات قد يجمعها التطبيق في إشعار واحد يعرض العدد فقط إلى جانب النص العام. تبقى إعدادات كل شخص مستقلة. لإلغاء موعد واحد عدّل ذلك الشخص واحفظ «متوقف». إغلاق الإشعار لا يلغي تذكيرات السنوات المقبلة.

AgeBloom can combine reminders that fall due together in one notification. It shows a count with generic text. To cancel one schedule, edit that person and save Off. Dismissing a notification leaves future annual reminders enabled.

في البناء 64 يجب أن تظهر الصفوف القديمة بنفس ترتيب الدفتر، حتى إذا كانت جزءًا منه. عند حفظ تغيير آخر لا يمس هذه الصفوف، يمكن أن يبقى خيار تحديث النسخة القديمة متاحًا بعد التحقق من أصلها. لا تُحدّث نسخة مجهولة ولا تعتبر ظهور الزر دليلًا على دوام الحفظ.

The recovery check preserves the order of rows in a partial legacy copy. An unchanged save can keep the recovery option available when the earlier source and current revision still match. Check your current records and keep a tested encrypted export before any update.

إذا عدّلت الدفتر قبل حلّ تنبيه النسخة القديمة، يحاول التطبيق التحقق من أن النسخة تخص تعديلًا موثّقًا. لا يغيّرها عند الفتح. راجع دفتر الأشخاص أولًا واحتفظ بملف تصدير مشفّر مجرّب. إذا عاد التنبيه بعد تأكيد التحديث فلا تكرّر المحاولة أو تحذف بيانات التطبيق.

If you edit the main address book again after an interruption, the app can still recognise a verified earlier copy. Opening the app never overwrites it. Review People and keep a tested encrypted export. If the warning returns after you confirm the update, preserve your data and avoid repeated retries or clearing app storage.

إذا انقطع تحديث سجل قديم، يحتفظ التطبيق بالسجل المعتمد في SQLite. لا تُحدّث نسخة التوافق إلا بعد مراجعة السجل الحالي. يظهر خيار التحديث عند التحقق من أن النسخة مطابقة تمامًا لما سبق التعديل أو الحذف. لا ينسخ التطبيق سجلات جديدة إلى WebView. عند غياب الخيار احتفظ بالنسختين وتجنب حذف البيانات أو تكرار الاستيراد.

After an interrupted edit, review the current entries first. The optional recovery control updates only a verified old WebView copy. A mismatch without proof keeps its warning. An encrypted export does not encrypt the live database.

عند تعديل سجلات من تثبيت قديم، قد يستمر وجود نسخة أقدم في WebView بعد الإغلاق. لا تعتمد على القراءة في الجلسة المفتوحة. إذا عاد التنبيه بعد إعادة التشغيل، فلا تستبدل الأصل ولا تحذف بيانات التطبيق. صدّر نسخة مشفّرة من الدفتر الحالي وتحقق من قراءتها في بيئة منفصلة. قد يكون اسم أو تاريخ قديم باقياً في النسخة المحلية السابقة.

An older WebView copy can survive an apparently successful update. If the warning returns on a fresh start, keep your existing data, make a separate encrypted export of the current records and verify that it opens on a test device. Names and dates can still be present in the older local copy.

عند استيراد نسخة احتياطية على Android، تُعرض الأسماء والاختلافات على صفحات من 25 سجلًا. راجع القائمتين قبل دمج البيانات أو استبدالها. تُفرّغ خانة عبارة المرور قبل اختيار الملف، وتُمسح المعاينة عند نقل التطبيق إلى الخلفية. يمكنك اختيار الملف مجددًا إذا انقطعت العملية. لا ترسل الملف أو عبارة المرور إلى الدعم. إذا ظهر تنبيه نسخة توافق قديمة، احتفظ بنسختك المشفّرة وراجع السجلات ولا تمسح بيانات التطبيق.

Android backup previews show up to 25 rows per page in each list. Review the names and conflicts before merging or replacing. The passphrase field is cleared before file selection. Moving the app into the background clears the preview. Select the file again if interrupted. Keep the file and passphrase private. If an older-copy warning appears, keep a verified encrypted backup and check the records before making further changes.

يُنشئ التطبيق صورة البطاقة عند طلبها ويُصفّر مساحة رسمها عند إغلاقها. تبقى الملفات التي تختار حفظها أو مشاركتها خارج التطبيق تحت تحكمك. قد يختلف التاريخ الهجري التاريخي عن وثائقك، وقد يختلف بدء الشهر الصيني التاسع لعام 2057 بيوم بين المراجع. راجع التاريخ الميلادي عند الحاجة إلى مرجع رسمي.

The live counter reuses civil-day boundaries until an input, language, date or time zone changes. A card gets a drawing surface when opened. Closing it clears the surface. Files you have saved or shared separately are unaffected. Calendar conversions remain estimates. In particular, historical Umm al-Qura tables can differ, and Chinese month nine in 2057 has a disputed start date.

في Android يمكن تغيير حجم الخط مع بقاء شاشة الأشخاص مفتوحة. يحافظ هذا البناء على موضع الصفحة عند التمرير داخل النوافذ في المحركات الداعمة. لا يزال التحقق من قارئ الشاشة بعد إعادة إنشاء النشاط لأسباب أخرى مفتوحًا. لا تستخدم بيانات حقيقية في اختبارات التطوير.

## التشغيل بالعربية

نزّل المشروع من **Code → Download ZIP** وفك الضغط، ثم افتح ملف **index.html** في متصفح حديث يدعم JavaScript. قد لا يعمل التطبيق في معاينة الملفات على الهاتف.

أدخل تاريخ الميلاد الميلادي والوقت إن كان معلومًا، أو اختر «جرّب مثالًا». تظهر النتيجة تلقائيًا وينقلك زر الحساب إليها. يمكنك تبديل اللغة من أعلى الصفحة ومقارنة تاريخ الميلاد واليوم وعيد الميلاد القادم بأربعة تقويمات.

عند ترك الوقت فارغًا تُقدّر المدة انطلاقًا من منتصف الليل المحلي. قد تنقل قواعد الساعة هذا الوقت إلى أول وقت متاح، ويوضح التطبيق الوقت المستخدم والتوقيت المتكرر. يختلف اليوم التقويمي أحيانًا عن 24 ساعة منقضية. تعتمد التحويلات غير الميلادية على بيانات التقويم المتاحة وقد تختلف عن الجداول التاريخية والرؤية المحلية. راجع التاريخ الميلادي قبل اعتماده.

الحساب السريع محلي ومؤقت. يحفظ قسم «أشخاص» ما تختار حفظه. لا يضيف التطبيق طبقة تشفير خاصة إلى قاعدة البيانات المحلية. يُشفّر ملف النقل بعبارة مرور ولا ينقل التذكيرات أو إعدادات الأدوات. احتفظ بنسخة مشفّرة متحققة وعبارتها في مكانين منفصلين قبل تغيير الجهاز أو مسح بياناته. راجع الصورة قبل مشاركتها.

استخدم عبارة مرور من 12 إلى 256 حرفًا للنسخة المشفّرة. تُحسب بعض الرموز حرفين. يرفض هذا البناء العبارة خارج النطاق قبل النقل. إذا تعذّر فتح نسخة قديمة، احتفظ بالأصل وبالجهاز الذي أُنشئت عليه. اختبر الاستعادة في ملف اختبار منفصل قبل استبدال دفتر قائم.

## Run locally

Download and extract the ZIP, then open [index.html](index.html) in a modern browser with JavaScript enabled. No build, account or runtime dependencies are required. File previews may disable scripts.

- 17 languages including Arabic, Sorani Kurdish, English, Turkish and French.
- Calendar age, live elapsed seconds, birthday countdown, thousand-day milestones and age on a chosen date.
- Gregorian, Umm al-Qura, Chinese and Solar Hijri date displays using browser calendar data. Availability and historical conversions depend on the browser.

Age and birthdays use local Gregorian dates. Short months clamp to their last day. February 29 birthdays fall on February 28 in ordinary years. If no birth time is entered, elapsed time is estimated from local midnight, adjusted for any skipped time. The earlier occurrence is used for a repeated hour. Elapsed days are complete 24-hour periods, so they can differ from civil days across daylight saving changes. Treat other calendar dates as guidance and check historical documents before saving.

Quick calculations are local and temporary. People stores names and dates locally when you choose to save them. Only the exported backup file is passphrase-encrypted. It excludes reminders and widget choices. Check shared images for personal details.

Use a passphrase of 12 to 256 characters for the backup file. Some symbols count as two characters. This build checks the complete entry before starting the transfer. If you cannot open an old backup, keep the original file and the source device intact. Test recovery in a separate profile before replacing a book.

## Build from the source

The root `index.html` can be opened directly. After editing `web/`, regenerate it from the project root with Python 3.11 or later. The assembler validates all 17 catalogs and produces the inline script digest. The local distribution command creates a **new** directory and refuses to overwrite an earlier package.

```sh
python assemble.py
python distribution/build_web.py dist/build-30
```

Use either the `Pages` contents or the `offline/PWA` contents at a dedicated secure origin. These commands only prepare files locally. The offline version needs one successful visit online. A file opened directly cannot exercise the service worker. An origin shares storage across paths. Review the generated privacy drafts before any deployment. [Web template](distribution/templates/PolicyWeb.html) · [Android template](distribution/templates/PolicyAndroid.html).

The verified Android build uses JDK 17, Gradle 8.14.9, Android SDK 36, Build Tools 35.0.0 and Android Gradle Plugin 8.9.2. Use a maintained, compatible Gradle distribution. Verify its [official checksum](https://gradle.org/release-checksums/) before running it. This project was rechecked with the [8.14.9 security update](https://docs.gradle.org/8.14.9/release-notes.html). Run from the project root with the Android SDK configured.

لإعادة بناء Android استخدم إصدار صيانة مدعومًا من Gradle وتحقّق من بصمة أرشيفه الرسمية. أُعيد التحقق باستخدام الإصدار 8.14.9. إعداد المعاينة خاص بالاختبار. لا تضع مفاتيح توقيع أو بيانات حقيقية في المشروع.

```sh
gradle -p android assemblePreview bundleRelease lintPreview lintRelease
```

The preview uses the Android development signing configuration and a separate application ID. The release bundle has no production signing configuration. No keys, passwords, test profiles, local SDK paths or compiled packages belong in this repository. A different certificate cannot upgrade a prior installation. Keep the previous device data and use a separate test profile if needed.

## Browser tests

With Python and a virtual environment, run the following from the project directory.

```sh
python -m pip install playwright
python -m playwright install chromium
python checks/run_browser.py
```

The test runner uses an isolated browser profile and enables Chromium sandboxing. To use a locally installed Chrome or Edge set `CHROMIUM_PATH` to the executable. The checks include language switching, layout, scrolling, date arithmetic, calendar conversions, invalid input, live updates, encrypted transfer, storage conflicts, privacy, recovery resources and unexpected network requests. Use synthetic records only.

Additional JVM checks in `checks/` use the compiled preview classes and the SDK's `android.jar`. [Validation notes](checks/README.md) describe the separate test paths and their limits.

For the home-screen countdown, compile `checks/WidgetDays.java` as separate test-only Android instrumentation against the preview classes. Target `io.github.murad135.agebloom.preview` on an isolated emulator with the same development certificate. Run the instrumentation class `io.github.murad135.agebloom.WidgetDays` and check for 6,239 values with zero errors. The harness checks the installed formatter. Check the actual launcher and widget visibility separately.

## الدعم · Support

murad.support@gmail.com · لا ترسل تواريخ ميلاد أو نسخًا احتياطية أو عبارات مرور. Please omit personal records, backups and passphrases from reports.

### Android font changes

`checks/FontScale.java` is a separate test-only instrumentation class. Target `io.github.murad135.agebloom.preview` in a disposable profile using the development certificate, a recent WebView and the normal 100% system font size. The class exercises the activity callback with 115%, 85%, 150%, 200% and 100%. Check `handlesFontScale=true`, `retainedAndScaled=5` and the success result. The test does not change system settings.

Also use the system font control while People is open. Check that the text actually changes, Search stays reachable by touch exploration, the next swipe reaches the first record and the list returns to its previous position. Check a full activity recreation independently. Verify that covered content remains inaccessible before the next frame and that saved records and reminders do not change.
