# AgeBloom · عُمري

**إنشاء وتطوير مراد عدنان خيون** · **Created & Developed by Murad Adnan Khayoon**

[جرّب عُمري مباشرة · Open AgeBloom](https://murad135.github.io/AgeBloom/) · [خصوصية الويب · Web privacy](https://murad135.github.io/AgeBloom/privacy.html)

نسخة الويب التجريبية **0.9.3-beta21**، البناء **41**. افتح الرابط في Safari أو متصفح حديث يدعم JavaScript. لا تحتاج إلى تنزيل ملفات أو إنشاء حساب.

يحتوي الفرع `main` على الموقع الجاهز واختبار المتصفح. للتشغيل محليًا، اختر **Code → Download ZIP**، ثم فكّ الضغط وافتح [index.html](index.html) في المتصفح. لا تحتاج إلى Python أو إلى بناء المشروع. لإعادة البناء من [مصدر البناء 41](https://github.com/MURAD135/AgeBloom/tree/ab2ed778a1e9652af983281bddc936d724cca2a3)، اتبع الخطوات الاختيارية أدناه.

## التشغيل بالعربية

اختر «جرّب مثالًا» أو أدخل تاريخ الميلاد الميلادي والوقت إن كان معلومًا. ينقلك «احسب عمري» إلى النتيجة. يمكنك أيضًا اختيار «كتابة التاريخ» وإدخال اليوم والشهر والسنة بالأرقام.

يعتمد الحساب على تاريخ الجهاز وتوقيته المحليين. عند ترك الوقت فارغًا يبدأ التقدير عند منتصف الليل أو أول وقت متاح. قد تختلف التحويلات التاريخية وتقويم أم القرى عن المراجع الأخرى والرؤية المحلية.

لا يرسل التطبيق مدخلات الحاسبة إلى خادم. الحساب السريع مؤقت، أما التفضيلات والأشخاص الذين تحفظهم فيبقون في تخزين المتصفح دون تشفير إضافي. قد تصل إليها صفحات أخرى على المضيف نفسه. استخدم بيانات افتراضية للتجربة. يتلقى GitHub طلبات تحميل الموقع.

## Use the web preview

Open the link above in a modern JavaScript-enabled browser. No account or installation is needed. The `main` branch contains the ready-to-use site and its browser test. To run it locally, choose **Code → Download ZIP** on `main`, extract the archive and open [index.html](index.html) in your browser. No build or Python installation is required. File previews may disable scripts.

- 17 languages including Arabic, Sorani Kurdish, English, Turkish and French.
- Calendar age, live elapsed seconds, birthday countdown, thousand-day milestones and age on a chosen date.
- Gregorian, Umm al-Qura, Chinese and Solar Hijri date displays using browser calendar data. Availability and historical conversions depend on the browser.

Age and birthdays use local Gregorian dates. Short months clamp to their last day. February 29 birthdays fall on February 28 in ordinary years. A missing time defaults to local midnight or the first time available. Elapsed time can differ from calendar days across daylight saving changes.

Quick calculations are temporary. The app does not send calculator entries to a server. Preferences and people you choose to save remain in browser storage without additional encryption and may be accessible to other pages on the same origin. Use synthetic dates for testing. GitHub receives site requests.

## Browser tests on `main`

To test the published version, run [test_agebloom.py](test_agebloom.py) from the root of `main` in an activated Python virtual environment.

```sh
python -m pip install playwright
python -m playwright install chromium
python test_agebloom.py
```

The checks cover language switching, layout, scrolling, date arithmetic, calendar conversions, invalid input, live updates, reset and unexpected network requests.

## إعادة بناء الموقع من المصدر · Optional rebuild from source

أدوات البناء غير موجودة في `main`. استخدم نسخة منفصلة من [مراجعة المصدر `ab2ed77`](https://github.com/MURAD135/AgeBloom/tree/ab2ed778a1e9652af983281bddc936d724cca2a3) مع Python 3.11 أو أحدث. طبّق التعديلين أدناه على حجم خط حقول الإدخال في الشاشات الضيقة وعنوان مسودة الخصوصية باللغتين، ثم شغّل أمرَي البناء من جذر نسخة المصدر. ستجد ملفات الموقع الثلاثة في `dist/site/Pages/`.

The build tools live in the [build 41 source snapshot](https://github.com/MURAD135/AgeBloom/tree/ab2ed778a1e9652af983281bddc936d724cca2a3), outside `main`. To reproduce the published preview with Python 3.11 or newer, open a terminal in a folder where `AgeBloom-source` does not already exist.

```sh
git clone https://github.com/MURAD135/AgeBloom.git AgeBloom-source
cd AgeBloom-source
git switch --detach ab2ed778a1e9652af983281bddc936d724cca2a3
```

Apply these two changes in that checkout before building.

1. In [web/shell.html](https://github.com/MURAD135/AgeBloom/blob/ab2ed778a1e9652af983281bddc936d724cca2a3/web/shell.html#L106), change `font-size:15px` to `font-size:16px` in the narrow-screen rule `#form input{padding-inline:4px;font-size:15px}`.
2. In [distribution/templates/PolicyWeb.html](https://github.com/MURAD135/AgeBloom/blob/ab2ed778a1e9652af983281bddc936d724cca2a3/distribution/templates/PolicyWeb.html), replace `مسودة للمراجعة الداخلية` with `مسودة إشعار الخصوصية` and `Internal review draft` with `Draft privacy notice`.

Run both commands from the source root. The output directory `dist/site` must be new.

```sh
python assemble.py
python distribution/build_web.py dist/site
```

The three files under `dist/site/Pages/` should match [index.html](index.html), [privacy.html](privacy.html) and `.nojekyll` on `main`. The build also creates a separate offline package.
