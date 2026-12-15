# AgeBloom · عُمري

A browser-based age calculator by **Murad Adnan Khayoon · مراد عدنان خيون**.

## التشغيل بالعربية

نزّل المشروع من **Code → Download ZIP** وفك الضغط، ثم افتح ملف **index.html** في متصفح حديث يدعم JavaScript. قد لا يعمل التطبيق في معاينة الملفات على الهاتف.

أدخل تاريخ الميلاد الميلادي والوقت إن كان معلومًا، أو اختر «جرّب مثالًا». تظهر النتيجة تلقائيًا وينقلك زر الحساب إليها. يمكنك تبديل اللغة من أعلى الصفحة ومقارنة تاريخ الميلاد واليوم وعيد الميلاد القادم بأربعة تقويمات.

يُفترض منتصف الليل عند ترك الوقت فارغًا. يعتمد الحساب على توقيت الجهاز، وقد يختلف تقويم أم القرى عن الرؤية المحلية. يعمل الملف محليًا ولا يرسل تاريخ الميلاد أو يخزّنه.

## Run locally

Download and extract the ZIP, then open [index.html](index.html) in a modern browser with JavaScript enabled. No build, account or runtime dependencies are required. File previews may disable scripts.

- Arabic, Sorani Kurdish, English, Turkish and French.
- Calendar age, live elapsed seconds, birthday countdown, thousand-day milestones and age on a chosen date.
- Gregorian, Umm al-Qura, Chinese and Solar Hijri date displays using browser calendar data. Availability and historical conversions depend on the browser.

Age and birthdays use local Gregorian dates. Short months clamp to their last day. February 29 birthdays fall on February 28 in ordinary years. The time defaults to local midnight. Elapsed days are complete 24-hour periods, so they can differ from calendar days across daylight saving changes. The standalone app does not persist or transmit birth dates.

## Browser tests

With Python and a virtual environment, run the following from the project directory.

```sh
python -m pip install playwright
python -m playwright install chromium
python test_agebloom.py
```

The checks cover language switching, layout, scrolling, date arithmetic, calendar conversions, invalid input, live updates, reset and unexpected network requests.
