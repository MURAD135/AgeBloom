# AgeBloom · عُمري

**إنشاء وتطوير مراد عدنان خيون** · **Created & Developed by Murad Adnan Khayoon**

[جرّب عُمري مباشرة · Open AgeBloom](https://murad135.github.io/AgeBloom/) · [خصوصية الويب · Web privacy](https://murad135.github.io/AgeBloom/privacy.html)

نسخة الويب التجريبية **0.9.3-beta21**، البناء **41**. افتح الرابط في Safari أو متصفح حديث يدعم JavaScript. لا تحتاج إلى تنزيل ملفات أو إنشاء حساب.

## التشغيل بالعربية

اختر «جرّب مثالًا» أو أدخل تاريخ الميلاد الميلادي والوقت إن كان معلومًا. ينقلك «احسب عمري» إلى النتيجة. يمكنك أيضًا اختيار «كتابة التاريخ» وإدخال اليوم والشهر والسنة بالأرقام.

يعتمد الحساب على تاريخ الجهاز وتوقيته المحليين. عند ترك الوقت فارغًا يبدأ التقدير عند منتصف الليل أو أول وقت متاح. قد تختلف التحويلات التاريخية وتقويم أم القرى عن المراجع الأخرى والرؤية المحلية.

لا يرسل التطبيق مدخلات الحاسبة إلى خادم. الحساب السريع مؤقت، أما التفضيلات والأشخاص الذين تحفظهم فيبقون في تخزين المتصفح دون تشفير إضافي. قد تصل إليها صفحات أخرى على المضيف نفسه. استخدم بيانات افتراضية للتجربة. يتلقى GitHub طلبات تحميل الموقع.

## Use the web preview

Open the link above in a modern JavaScript-enabled browser. No account or installation is needed. For a local copy, extract the ZIP and open [index.html](index.html) in a browser. File previews may disable scripts.

- 17 languages including Arabic, Sorani Kurdish, English, Turkish and French.
- Calendar age, live elapsed seconds, birthday countdown, thousand-day milestones and age on a chosen date.
- Gregorian, Umm al-Qura, Chinese and Solar Hijri date displays using browser calendar data. Availability and historical conversions depend on the browser.

Age and birthdays use local Gregorian dates. Short months clamp to their last day. February 29 birthdays fall on February 28 in ordinary years. A missing time defaults to local midnight or the first time available. Elapsed time can differ from calendar days across daylight saving changes.

Quick calculations are temporary. The app does not send calculator entries to a server. Preferences and people you choose to save remain in browser storage without additional encryption and may be accessible to other pages on the same origin. Use synthetic dates for testing. GitHub receives site requests.

## Pages build

The site uses the static Pages output from [build 41](https://github.com/MURAD135/AgeBloom/tree/ab2ed778a1e9652af983281bddc936d724cca2a3). In a separate checkout of that revision, set the narrow form input size in `web/shell.html` to 16px and label the web notice in `distribution/templates/PolicyWeb.html` as “مسودة إشعار الخصوصية” and “Draft privacy notice”. Run `python assemble.py` and `python distribution/build_web.py dist/site`. Only the three files in `dist/site/Pages` belong in the web package. This is a web preview. The application script is unchanged.

## Browser tests

With Python and a virtual environment, run the following from the project directory.

```sh
python -m pip install playwright
python -m playwright install chromium
python test_agebloom.py
```

The checks cover language switching, layout, scrolling, date arithmetic, calendar conversions, invalid input, live updates, reset and unexpected network requests.
