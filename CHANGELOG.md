# AgeBloom changes

Created & Developed by Murad Adnan Khayoon · إنشاء وتطوير مراد عدنان خيون

## 0.9.3-beta51 · build 71 · Android preview

- يجمّع التطبيق المواعيد المتزامنة في إشعار عام بعددها. يمكن تعديل موعد أو إلغاؤه دون إلغاء بقية المجموعة.
- Simultaneous reminders share a notification with a count. The app keeps track of group membership on this device to adjust the count when a schedule changes.
- الإشعارات تقريبية وتخضع لإعدادات Android. فحوص الذاكرة وسرعة التشغيل بعد الاستخدام الطويل مفتوحة.
- Notifications remain approximate and subject to Android settings. Sustained memory use and startup after extended use still require qualification.
- The standalone JVM check in `checks/ReminderBatchCases.java` runs against `ReminderBatch` in the app's Java package.

## 0.9.3-beta49 · build 69 · Android preview

- أصبحت أمثلة الأرقام في الحقول أوضح في الوضع الداكن مع إبقاء القيم المدخلة بخط أثقل.
- Numeric hints follow the active theme and remain visually distinct from entered values.
- عند تكبير الخط على الشاشات الضيقة يبقى عدد أيام التذكير ظاهرًا. يجمع منتقي Android خياري اليوم والسبعة أيام تحت عنوان يوضح أنهما قبل الموعد.
- تتوقف إعادة كتابة العدادات المخفية عند الرجوع إلى «أشخاص» أو «المدة» في اليوم نفسه. تُحدَّث الأرقام عند فتح الحاسبة ويُعاد التحقق من اليوم والمنطقة الزمنية عند العودة.
- The native reminder picker groups the two advance options. The field label carries the shared context so the selected number of days has more room at large text sizes.
- Returning to People or Duration within the same local day and time zone skips hidden counter writes. The visible clock uses wall time at the second boundary. Date and time zone changes still refresh the calculation.

## 0.9.3-beta46 · build 66 · Android preview

- يمكن إلغاء تذكير محفوظ دون منح إذن الإشعارات. يبقى وقت التذكير الأصلي محفوظًا إذا عدّلت الاسم فقط. تتحدث الخيارات بعد تأكيد أول حفظ إذا تغيّر الإذن أثناء الكتابة.
- Existing reminders can be turned off without granting notification permission. While notifications are blocked, an edit can keep the saved schedule or turn it off. Adding or changing a schedule remains disabled. The editor refreshes when a new entry receives its ID.
- The Android privacy draft describes reminder choices, the limits of hiding a date on a detailed age card and the distinction between normal compatibility writes and user-approved repair.

## 0.9.3-beta45 · build 65 · Android preview

- يظهر تنبيه التقدير عند تحويل تواريخ ذي الحجة 1419 هـ وعرض العمر القمري المرتبط بها. عند تعذر تمثيل يوم 30 في جدول الجهاز، يعرض التطبيق طريقة إدخال التاريخ الميلادي الوارد في الوثيقة. لا يغيّر التطبيق التاريخ المحفوظ أو يختار يومًا بديلًا.
- Umm al-Qura issues [3740](https://saudiarchive.org/ar/documents/3748/pages/61579) and [3741](https://saudiarchive.org/ar/documents/3749/pages/61586) pair 23 and 30 Dhu al-Hijjah 1419 with 9 and 16 April 1999. The dates imply 18 March through 16 April. The estimate marker covers this interval and the device’s version of the month. These two observations do not establish a general historical calendar. Check the Gregorian preview against your own record.
- A short-month explanation requires a verified 29-day span on the device. Earlier date ranges, conversion checks and saved records are unchanged. Historical reference selection and release qualification remain open.

## 0.9.3-beta44 · build 64 · Android preview

- تتحقق الواجهة من ترتيب سجلات النسخة القديمة كما تفعل قاعدة البيانات، وتترك النسخة غير المطابقة دون تعديل.
- يمكن أن يستمر عرض خيار إصلاح النسخة القديمة بعد إعادة الحفظ أو تغيير صف خارجها أو إضافة مؤكدة لا تعيد استعمال معرّف قديم. لا تنتقل الموافقة بين مراجعتين. تبقى الكتابة عند الإصلاح مرتبطة بتأكيد المستخدم ونسخة موثّقة.
- Recovery evidence now survives verified follow-up saves, including ordinary appends when every source ID has been retained. A changed order, an unverified revision or a full replacement cannot inherit an earlier approval. This does not guarantee persistence in a damaged WebView profile.

## 0.9.3-beta43 · build 63 · Android preview

- عند إدخال اليوم الثلاثين من شهر تاريخي، يشرح التطبيق سبب الرفض في 17 لغة إذا أكّد جدول الجهاز أن الشهر 29 يومًا. يبقى الإدخال والتاريخ المحفوظ كما هما. يمكن استخدام «كتابة التاريخ» لإدخال الميلادي من الوثيقة نفسها.
- توضّح رسالة النسخة القديمة بالبرتغالية طريقة التحقق من الحفظ. راجعنا صيغة المخاطبة في التنبيهات اليونانية والتركية.
- When the device confirms a 29-day month in the historical review range, an unavailable day 30 now includes instructions for entering the printed Gregorian date. No dates are inferred or changed. Historical disagreements and persistence in a previously affected WebView profile remain under review.

## 0.9.3-beta42 · build 62 · Android preview

- يحتفظ الدفتر بإثبات يربط نسخة سابقة بمحتوى الدفتر بعد تعديل آخر. لا يخزّن الإثبات أسماء أو تواريخ. يتطلب تحديث النسخة القديمة تطابقًا وموافقة، ويظل التنبيه قائمًا عند تعذّر التحقق. لا يتغير تنسيق ملف التصدير.
- يعيد العدّاد الحي استخدام عناصر النص ويحدّث الوحدات والنسبة عندما تتغيّر. تظل القيم محسوبة من الوقت الحالي بعد العودة أو تغيّر الوقت المحلي.
- A verified older copy can still be reviewed after a follow-up edit. The app checks its exact contents and the current database before an explicit update. Storage durability after repeated interruptions is still under review.
- The live clock reuses its text nodes and localized day labels. Resuming calculates elapsed time from the current clock.

## 0.9.3-beta41 · build 61 · Android preview

- بعد تحديث نسخة قديمة يوضّح التطبيق أن الدفتر محفوظ وأن إعادة الفتح مطلوبة لفحص النسخة. يظهر التحذير مجددًا عند رجوع نسخة أقدم. لم يُعالج ذلك بالانتظار أو بإزالة البيانات. ظهرت حالة عدم ثبات التحديث في اختبار هاتف Android 16، وتبقى قيد التحقق.
- Added a localized status for a provisional WebView compatibility update and space around its confirmation control. A separate regression checks a stale response after restart and a refused write. The previous 76 test groups remain unchanged. No production release.

## 0.9.3-beta40 · build 60 · Android preview

- حدّث التطبيق نصوص التقاويم في مواضعها وأعاد استخدام الحسابات أثناء التنقل. قلّت قراءات إعدادات المظهر وتكرار قراءة النسخة القديمة عند بدء التشغيل.
- يُرفض الحفظ الأصلي إذا كان نوع حقل التذكير أو الإصدار غير صالح. يحتفظ الدفتر عند انقطاع تعديل أو حذف موثّق بدليل مطابقة في المعاملة نفسها. بعد الفتح يمكن للمستخدم تحديث النسخة السابقة إذا تحققت مطابقتها. لا يكتب التطبيق فيها عند الفتح ولا يمحو نسخة متعارضة.
- تتبع بداية الشهر الصيني التاسع في 2057 قاعدة التقويم المدني المعلنة في هونغ كونغ. تظهر إشارة تقديرية للفترات القريبة من منتصف الليل وللتحويل الهجري في 1356–1411 هـ. لم تتغير تواريخ الميلاد المحفوظة.
- Reuse the three displayed calendar dates and update existing text nodes. Start loading the local document while building the cover. Keep the original readiness and input gates.
- Check the native schema and revalidate both copies before a user-initiated update of previously verified legacy records. The export format and application permissions are unchanged.
- Display historical and uncertain dates as estimates. For the civil month starting 28 September 2057, follow the published [Hong Kong Observatory convention](https://www.hko.gov.hk/en/gts/time/conversion.htm). Future new moons near midnight remain estimates.
- Internal preview only. Device power, prolonged operation, speech, external review, calendar policy and distribution sign-off remain open.

## 0.9.3-beta39 · build 59 · Android preview

- عند إضافة أشخاص جدد إلى دفتر سبق ترحيله، يحفظ التطبيق رقمي المراجعة وعدد الصفوف التي تحقّق منها داخل معاملة SQLite. لا ينسخ أسماء المستوردين أو تواريخهم إلى مخزن التوافق. يبقى التحذير عند وجود تعارض أو غياب الدليل على مجموعة جزئية قديمة.
- أصبحت قراءة إعدادات الواجهة ومراجعة الأدوات وبيانات التوافق في استعلام واحد. لا يستبدل التطبيق بيانات عند فتح الدفتر.
- Preserve a verified, unchanged prefix across an interrupted append. Recheck all fields in order, including reminders. Old mismatches remain protected. Avoid serializing the Android book for a browser-only write.
- Read the display options and revision metadata together. Keep the exported backup format and installed package identifiers unchanged.

## 0.9.3-beta38 · build 58 · Android preview

- يترك التطبيق تحديد التركيز عند البدء للنظام. عند التنقل بلوحة المفاتيح، تظهر حدود التركيز حول عنوان معاينة النسخة الاحتياطية مع مسافة إضافية على الشاشات القصيرة.
- Leave initial input focus to Android. Keep space for the keyboard focus indicator on the backup review title and lists when scrolling inside the dialog.
- يشمل التحقق من قارئ الشاشة موضع المؤشر بعد الحساب. يبقى الاختبار السمعي على هاتف حقيقي مطلوبًا قبل اعتماد الإصدار.
- Verify the screen reader's cursor after a calculation. Spoken output still needs review on a physical phone.

## 0.9.3-beta37 · build 57 · Android preview

- عند ظهور لوحة المفاتيح في الوضع الأفقي يمكن أن تظهر تعليمات النسخ الاحتياطي إلى جانب الحقل والأزرار. اتّسع زر «إلغاء» في معاينة البيانات. يمكن التمرير عند تكبير النص.
- تتحرّك الخانات الفارغة مع اختلاف بداية الشهر. تبقى أرقام الأيام المشتركة في مواضعها من ترتيب القراءة.
- Reuse day cells across months and center their contents with flex layout. Check every common day, month length and heading across the 17 locales.
- Use the available width for short landscape backup dialogs, retain wrapping and scrolling, and give the standalone cancel action a full row in review and confirmation.
- Android source, cryptography, permissions and backup format are unchanged from build 56. An older WebView copy can still differ from the active database after a merge. Internal review only.

## 0.9.3-beta36 · build 56 · Android preview

- أُعيد استخدام عناصر التقويم عند التبديل بين التواريخ، وتُمسح النتائج التي لم تعد صالحة. رُوجع تركيز لوحة المفاتيح وعرض الصفحة بجوار شريط النظام.
- تعرض معاينة النسخ الاحتياطي الأسماء والاختلافات على صفحات. على Android تُفرّغ خانة عبارة المرور قبل فتح منتقي الملفات، وتُمسح المعاينة الخاصة عند الانتقال إلى الخلفية.
- Reuse calendar cells and the three displayed date sets, release stale result text and scope formatters to the selected language. Give WebView input focus on creation and keep the last fractional column clear of a side inset.
- Clear temporary byte buffers after Web Crypto operations. The Android file request retains a single non-extractable key locally. Limit mounted rows in the preview while retaining the full validated selection. Keep the v1 file format, SQLite schema, package IDs and permissions.
- Exclude the WebView from content capture on API 30 and above and filter touches through overlays. The local database remains in app-private storage without additional app-level encryption. This is an internal development build.

## 0.9.3-beta35 · build 55 · Android preview

- تُرسم حافة بطاقة عيد الميلاد دون جمع حدّ سميك مع حدود أرفع داخل الزوايا المستديرة. بقي موضع المحتوى والتدرج واتجاه النص، وتُستعمل حدود فعلية حين يفرض النظام ألوانه.
- The birthday panel now uses a uniform rounded border with a solid four-pixel offset at the leading edge. A matching logical margin preserves the content box. High-contrast mode retains the full-width border.
- Added regression coverage for the accent side and colour, the outer edge, content positions and page overflow. JavaScript, native logic, translations, storage, encryption, permissions and packaging identities are unchanged.
- Internal preview only. Outstanding physical-device, long-session, keyboard, calendar and independent review requirements still apply.

## 0.9.3-beta34 · build 54 · Android preview

- حدّثنا العداد ليعيد حساب حدود السنة عند الحاجة، مع استمرار عرض الثواني. تبدأ البطاقة بمساحة رسم فارغة وتُمسح عند إغلاقها. يسهل الوصول إلى إغلاق نافذة «حول» على الشاشات القصيرة.
- يتحقق حساب الفترات الهجرية من أول يوم للشهر ومن التحويل العكسي. يظل البحث الكامل متاحًا إذا لم يمكن تأكيد البداية المقترحة، ويظل اختلاف الجداول التاريخية قائمًا.
- Live totals reuse the current civil-day calculation. Calendar and language changes invalidate the current values. Hijri periods verify month starts near known dates and preserve the full inverse search and round-trip checks.
- The optional card allocates its bitmap on demand. Dismissal resets the bitmap and input choices. About keeps its Close action within reach. Added regression checks for repeated ticks, calendar work, card reset and compact dialogs.
- Internal test build. No change to the native database, encrypted backup format, permission set or package identifiers. Device performance, historical dates and accessibility still need qualification.

## 0.9.3-beta33 · build 53 · Android preview

- تظهر رسائل التخزين باللغة الحالية بعد استعادة تفضيلات التطبيق. تتحدث الرسائل المفتوحة عند تبديل اللغة مع بقاء تحذيرات التوافق والمزامنة.
- Storage notices follow the restored display language and update on language changes. The warning remains visible when an older storage copy cannot be verified.
- The new regression test exercises all 289 language pairs. This change preserves the backup format, matching rules, application IDs, Android permissions, and calendar calculations.

## 0.9.3-beta32 · build 52 · Android preview

- تراعي أزرار التصدير والاستيراد والإلغاء في النافذة القصيرة عرض الكلمات، وتنتقل إلى سطر إضافي عند الحاجة. بقي ترتيب الانتقال بلوحة المفاتيح كما هو، دون تصغير الخط أو مساحة اللمس.
- Short backup dialogs let words determine the space each action needs. Buttons can move to a new line while keeping text size, minimum touch area and focus order.
- Added double-size text and activation checks in all 17 languages. Existing checks, calculations, storage, Android permissions and signing settings are unchanged.

## 0.9.3-beta31 · build 51 · Android preview

- في نافذة النسخة الاحتياطية على الهاتف القصير تجتمع أزرار التصدير والاستيراد والإلغاء في صف واحد فوق لوحة المفاتيح، حتى عند ظهور تنبيه طول عبارة المرور. يبقى التمرير متاحًا عند تضييق المساحة أو تكبير الخط.
- بقيت أحجام الخط وأهداف اللمس كما هي، وتظل مراجعة السجلات وتأكيد الاستعادة في ترتيبهما السابق. لم تتغيّر البيانات أو صيغتها أو الحسابات أو الأذونات.
- The compact backup dialog groups export, import and cancel above the keyboard. It keeps the passphrase guidance visible, with scrolling available on smaller or enlarged layouts.
- Text size, tap targets, record review and restore confirmation order are preserved. Calculation, data format and permissions remain unchanged.

## 0.9.3-beta30 · build 50 · Android preview

- يظهر المقابل الميلادي تحت حقول التاريخ الهجري مباشرة. يظل تنبيه اختلاف الرؤية ظاهرًا، ويمكنك التمرير إلى شرح مرجع أم القرى. بقي شرح التقاويم الأربعة في صفحة النتائج.
- تتوقف المعاينة عند حذف رقم. تميّز الرسائل في اللغات الـ17 بين التاريخ غير الصحيح وتاريخ الميلاد المستقبلي، وتترك لك مجالًا لإكمال السنة.
- يظهر العمر فور الحساب. يطلب التطبيق إشارة جاهزية الرسم من WebView عبر القناة المحلية قبل نقل التركيز. تحمل الرسالة رقمًا متسلسلًا فقط، ويُلغي التمرير أو تغيير الاختيار الطلب القديم.
- Gregorian previews appear next to the Hijri fields. The local sighting warning remains by the action. Scroll for the full calendar guidance.
- Incomplete Hijri entries clear the previous preview. Future birthdays and invalid dates get distinct guidance in all 17 languages.
- The Android page waits for the rendering acknowledgement before handing off focus. Scrolling and subsequent input take priority. Calendar tables, data formats and permissions are unchanged.

## 0.9.3-beta29 · build 49 · Android preview

- يظهر العمر بتدرّج لوني من دون تحريك العنوان رأسيًا. تحتفظ النتيجة بمكانها عند اختيار تقليل الحركة.
- تنتقل الصفحة إلى النتيجة فور الحساب. يتحقق Android من ثبات موضع القراءة قبل نقل التركيز. إذا بدأت التمرير أو عدت إلى التحرير، يبقى اختيارك الجديد هو المعتمد.
- The age heading fades in at a fixed position. Reduced motion still shows the result without animation.
- The page scrolls to the result immediately. The embedded page rechecks the reading position before handing off focus. Further input, scrolling or navigation cancels the handoff. No changes to calendar methods, permissions or record formats.

## 0.9.3-beta28 · build 48 · Android preview

- يظهر العمر أو فرق العمر فور الحساب. ينتقل التركيز بعد تنشيط الزر وإتاحة رسم النتيجة. إذا بدأت بالتمرير أو التحرير أو فتحت نافذة أخرى، تحافظ الصفحة على موضعك.
- تبقى الحاسبة والتقويمات والمحطات في مسار تمرير واحد. لم تتغير طرق الحساب أو بيانات الأشخاص أو الصلاحيات.
- Android positions the result immediately and lets the button activation finish before moving focus. New navigation, input or a dialog cancels the pending move. This applies to age and age difference.
- The calendar methods, stored records, permissions and scrolling layout are unchanged. This is an internal preview.

## 0.9.3-beta27 · build 47 · Android preview

- تظهر النتيجة في موضع القراءة قبل أن ينتقل إليها تركيز لوحة المفاتيح أو قارئ الشاشة. يشمل ذلك العمر وفرق العمر.
- عندما تقلّ المساحة المتاحة بسبب لوحة المفاتيح، تتقارب عناصر نافذة النسخة المشفّرة لتسهيل الوصول إلى حقل الإدخال والتصدير والاستيراد والإلغاء. بقي حجم الأزرار والخط كما هو.
- The page positions the age or age gap before focusing its heading. The focus event can refer to the result at its final reading position.
- The encrypted backup dialog uses tighter spacing on short screens. Text size, touch targets, date calculations, file formats and permissions are unchanged.

## 0.9.3-beta26 · build 46 · Android preview

- على الشاشات عالية الكثافة تُرسم البتلات الاثنتا عشرة بخط بيضاوي مباشر. يظل سُمك الخط بعد التحجيم 1.25 بكسل CSS، وتبقى حقول التاريخ وزر الحساب والنتيجة في مواضعها.
- يستمر عرض العمر في صفحة واحدة يمكن تمريرها. لم تتغيّر الحسابات أو السجلات أو الأذونات. هذا بناء اختبار داخلي.
- On dense displays the twelve petals use the SVG ellipse stroke at its natural scale. The final stroke stays 1.25 CSS pixels wide. The input controls, results, calculations, storage and permissions are unchanged.
- This Android preview supersedes build 45, which was held back after slow first-result measurements on the Android 17 test phone.

## 0.9.3-beta25 · build 45 · Android preview

- حافظت البطاقة على زهرتها ذات البتلات الاثنتي عشرة. أصبحت الزهرة رسمًا متجهيًا ثابتًا داخل الصفحة عند البناء، ولا تعترض لمس الحقول أو تنقّل قارئ الشاشة.
- يُبقي هذا التغيير حساب العمر والتقويمات والتذكيرات وقاعدة البيانات والأذونات كما هي.
- The calculator keeps its twelve-petal motif. It is now an inline vector drawn from the bundled page, without constructing rotated borders at startup.
- The ornament has no external resources and stays outside pointer and accessibility navigation. Calculation, storage, reminders and permissions are unchanged.

## 0.9.3-beta24 · build 44 · Android preview

- في الهاتف الضيق عند تكبير الخط، تظهر أيقونات التنقل إلى جانب التسميات ويجتمع خيارا اللغة والمظهر في عمود. يوفر ذلك مساحة للتاريخ وزر الحساب عند الرجوع من النتيجة.
- لم يتغير حجم الخط أو ترتيب التنقل أو أي من طرق الإدخال. قد تتطلب الترجمات الأطول تمريرًا رأسيًا.
- On narrow phones with enlarged text, the navigation icons sit beside their labels and the appearance and language controls stack. Returning to the calculation leaves more room for the date and action.
- Font sizes, focus order, calculation logic, Android permissions and storage stay unchanged. Some longer translations still require vertical scrolling.

## 0.9.3-beta23 · build 43 · Android preview

- عند تكبير الخط، تتقدّم حقول الميلاد وزر الحساب على الإرشاد إذا ضاق العمود. تظل جميع خيارات الإدخال متاحة.
- بعد تدوير الهاتف، يبقى العمر كاملًا في حدود الشاشة حين يتّسع لها. يمكنك مواصلة قراءة التفاصيل دون أن تسحبك الصفحة إلى أول النتيجة.
- On a narrow column with enlarged type, the birth date and primary action come before the hint. The remaining options stay available.
- When the date and age cannot fit together, the focused age gets priority. Resizing while reading lower sections preserves your place.
- No change to date calculations, storage, permissions, or package IDs. This is a local Android preview.

## 0.9.3-beta22 · build 42 · Android preview

- Enter the date and optional time directly. The calendar picker, Hijri entry and typed date remain available below the main action. Navigation wraps around long translated labels and enlarged text.
- Scroll through Gregorian and Hijri age, the next birthday and age, countdown, totals, calendars, milestones and upcoming birthdays. The three date selectors still change the featured month. The month and calculation notes initially expand with a result, and you can collapse them.
- The birthday countdown measures time remaining to the instant. The upcoming birthdays list separately shows the difference between local calendar dates. The same date can be one calendar day away with less than 24 hours remaining.
- The Android package IDs, data format, calendar algorithms and permissions are unchanged. This local preview does not update the public website.
- يظهر حقل الميلاد والوقت قبل طرق الإدخال البديلة. تتوزع أدوات التنقل بحسب مساحة النص، وتبقى المقارنة والمدة والأشخاص متاحة.
- مرّر من العمر إلى موعد الميلاد والعدّادات والتقويمات والمحطات دون تبديل التبويب. تبقى أزرار اختيار التاريخ لاختصار الوصول إلى الشهر المطلوب.
- يعرض العدّ التنازلي المدة حتى لحظة الميلاد القادمة. يبيّن جدول الأعياد الفرق بين التاريخين بالأيام التقويمية. قد يكون الموعد غدًا وتبقى ساعات فقط.

## 0.9.3-beta21 · build 41 · development

- Keep scrolling inside an open dialog when you reach its top or bottom. The page behind the dialog should stay where you left it. Support for the backdrop and short dialogs varies by browser and WebView version.
- Check both About buttons, both scroll directions, the backdrop, keyboard dismissal, focus and normal scrolling after closing. Keep the previous font change and full recreation tests separate.
- عند بلوغ بداية نافذة مفتوحة أو نهايتها يبقى التمرير داخلها في المحركات الداعمة. يختلف التعامل مع النوافذ القصيرة والخلفية باختلاف المتصفح وإصدار WebView.
- شملت الاختبارات فتح نافذة المعلومات من أعلى الصفحة وأسفلها، والرجوع بالزر ولوحة المفاتيح، والتأكد من عودة التمرير بعد الإغلاق. تبقى فحوص تغيير حجم الخط وإعادة إنشاء الشاشة مستقلة.

## 0.9.3-beta20 · build 40 · development

- Changing Android's font size now resizes the text inside the current WebView. This keeps the People screen and its search field in place. The native fallback still uses Android's text scaling.
- Check text zoom and page retention separately from full activity recreation. On the Android 16 tablet emulator, a full recreation sometimes left visible controls out of the screen reader's navigation. Keep that case open for verification on other devices and WebView versions.
- عند تغيير حجم خط Android يتغير حجم النص داخل الصفحة المفتوحة. يبقى تبويب الأشخاص وحقل البحث متاحين دون إعادة إنشاء الشاشة لهذا التغيير. يستخدم الوضع الأساسي مقياس النص في النظام.
- يبقى اختبار إعادة إنشاء الشاشة بالكامل مستقلًا عن تغيير الخط. غابت بعض عناصر الواجهة المرئية عن تنقّل قارئ الشاشة في محاكي تابلت Android 16 بعد إعادة إنشاء الشاشة. يلزم التحقق على أجهزة وإصدارات أخرى من WebView.

## 0.9.3-beta19 · build 39 · development

- Return focus to the button that opened About. If you move on immediately, closing About no longer redirects the next keystroke or takes focus from the answer.
- Test both About buttons and both ways of closing the dialog in 17 languages on narrow and wide screens.
- عند إغلاق نافذة «حول التطبيق» يعود التركيز إلى الزر الذي فتحها. إذا انتقلت فورًا إلى زر آخر أو أجريت حسابًا، يبقى التركيز على اختيارك الجديد.
- يشمل الاختبار زرّي فتح النافذة وإغلاقها بزر الإغلاق أو بالرجوع في 17 لغة على شاشات ضيقة وعريضة.

## 0.9.3-beta18 · build 38 · development

- Move focus to the answer on every explicit calculation, even when a screen reader activates the button twice without changing the date. Keep calendar and projection updates from interrupting the answer. Direct requests for those values still announce changes.
- On Android, return from the scrolled results to the calculation button. Closing either date dialog returns focus to its own button. Confirming a date still moves to the result or to a missing field.
- Exercise both calculators, the calendar tabs, projections, date dialogs and validation in 17 languages at three viewport sizes.
- عند تكرار الحساب ينتقل التركيز إلى النتيجة حتى لو بقي التاريخ نفسه. تبقى تفاصيل التقويم والعمر في تاريخ آخر متاحة للقراءة عند طلبها.
- في أندرويد يعيد زر الرجوع التركيز من النتائج إلى زر الحساب عند تمرير الصفحة. ويعيد إلغاء إدخال التاريخ الميلادي أو الهجري التركيز إلى الزر الذي فتح النافذة.

## 0.9.3-beta17 · build 37 · development

- Keep the focused text field in view when the available height of a dialog changes, including when rotating a phone with the keyboard open. Reposition the dialog contents without refocusing the control or reading the entry.
- Test the encrypted backup, Gregorian and Hijri date editors and optional card name in all 17 languages, including closing a dialog during a resize.
- عند تدوير الهاتف مع ظهور لوحة المفاتيح يضبط التطبيق التمرير داخل نافذة الإدخال ليبقى الحقل المحدد ظاهرًا. لا يعيد اختيار الحقل ولا يقرأ محتواه لضبط التمرير.
- يشمل الاختبار نافذة النسخة المشفّرة والتاريخين الميلادي والهجري واسم بطاقة العمر الاختياري باللغات الـ17، وإغلاق النافذة في أثناء تغيّر أبعادها.

## 0.9.3-beta16 · build 36 · development

- Check the full backup passphrase before export or import. Older input fields could silently shorten a long entry. All 17 languages now show both limits. The file format and the existing 12–256 UTF-16 code unit range are unchanged.
- Use a localized day unit for equal birth dates, consistent with the duration calculator. On Android, choose the countdown wording for the actual number of days and keep the Sorani label on devices with incomplete translations.
- يراجع التطبيق عبارة المرور كاملة قبل التصدير أو الاستيراد، ويوضّح الحدين في اللغات الـ17. كان الحقل القديم قد يقتطع جزءًا من عبارة طويلة دون تنبيه. بقي تنسيق الملف ونطاق الطول من 12 إلى 256 وحدة UTF-16 كما هما.
- عند تطابق تاريخَي الميلاد تظهر صيغة الصفر نفسها المستخدمة لحساب المدة. تراعي أداة Android عدد الأيام المتبقية عند عرض الوحدة وتحافظ على التسمية السورانية.

## 0.9.3-beta15 · build 35 · development

- On Android, send the final People list position when scrolling ends, so a screen recreated right away can return to the same place. Keep the delayed check for older WebViews, without sending a duplicate position.
- This position stays in memory for screen recreation in the same process. It does not survive a process restart.
- عند انتهاء التمرير في قائمة الأشخاص على Android يرسل التطبيق موضع القائمة فورًا لتسهيل الرجوع إليه إذا أُعيد إنشاء الشاشة مباشرة. يبقى التحقق المؤجل للمحركات الأقدم، ولا يتكرر إرسال الموضع نفسه.
- يُحتفظ بالموضع في الذاكرة عند إعادة إنشاء الشاشة ضمن العملية نفسها، وينتهي الاحتفاظ به عند إغلاق العملية.

## 0.9.3-beta14 · build 34 · development

- Keep required date fields quiet on first focus and after reset. Native date validation still applies when a person enters a date or submits the form.
- Add coverage for screen reader state, date limits, rejected submissions, corrections, saved entries and removal of a linked record.
- Stop scheduling Android scroll updates on the web. Flush a pending Android position on hide, and ignore delayed scrolls while the page is hidden or the book is unavailable.
- عند التركيز لأول مرة على حقل تاريخ الميلاد الفارغ أو بعد إعادة الضبط، يظل الحقل إلزاميًا دون إعلان خطأ مبكر. يستمر التحقق من حدود التاريخ عند الإدخال أو طلب الحساب والحفظ.
- عند مغادرة التطبيق تُستكمل آخر إشارة تمرير معلّقة في Android. لم يعد تمرير الصفحة المخفية يشغّل مؤقّتًا لتحديث الموضع، وأُوقف هذا المؤقّت في الويب.

## 0.9.3-beta13 · build 33 · development

- Keep each day on one line in the month grid when text is enlarged. Let the grid move below the calendar details on a tablet when the two panels need more space.
- Use distinct weekday headings in all 17 languages, including Sorani when the system lacks Sorani calendar labels. Let the age counters reflow before a group of digits breaks.
- Added regression checks for weekday alignment, leap day, selected dates and the six age counters. The age and calendar calculations are unchanged.
- عند تكبير النص تبقى أرقام الأيام متصلة وتظهر عناوين أيام الأسبوع باختصارات متمايزة. ينتقل تقويم الشهر أسفل التواريخ إذا ضاق العرض، وتتسع بطاقات الإحصاءات للأعداد الكبيرة.

## 0.9.3-beta12 · build 32 · development

- Let the header, date controls and progress text wrap as the user increases text size. Preserve the whole brand and percentage at narrow widths, and give date and time inputs more space.
- Added a regression test for text-only enlargement and updated the Android build guide for the Gradle 8.14.9 security fixes.
- عند تكبير الخط تتوزع عناصر العنوان والحقول وفق المساحة المتاحة، وتبقى النسبة كاملة. أضفنا فحصًا لتكبير النص وحدّثنا دليل بناء Android.

Calendar conversions still depend on the available tables. The [Hong Kong Observatory](https://www.hko.gov.hk/en/gts/time/conversion.htm) flags a new moon near midnight on 28 September 2057. The tested engines and that table differ on the lunar dates from 28 September through 27 October 2057. Check the relevant historical source before using a calendar conversion for official records.

## 0.9.3-beta11 · build 31 · development

- The date editor clears its previous error once the corrected date is valid. The date stays in the editor until you confirm. Cancelling keeps the previous date.
- Added a regression check for the 17 languages and the system language setting, including Arabic and Persian digits, century leap years, keyboard focus and edits to the second date.
- يختفي تنبيه التاريخ السابق عند تصحيح التاريخ بالكامل. تظل الأرقام في نافذة التحرير حتى تعتمدها، ويمكنك الإلغاء للاحتفاظ بالتاريخ السابق.

## 0.9.3-beta10 · build 30 · development

- Keep the title and date button in view when the Android basic calculator opens on a short display. The support address remains selectable and keyboard navigation still reaches it.
- Added a screen hierarchy check for initial placement and keyboard focus in the English basic calculator. See the usage notes in `checks/basic_focus.py`.
- تبقى بداية الحاسبة ظاهرة عند فتح الوضع الأساسي في شاشة أفقية قصيرة. يظل بريد الدعم قابلًا للتحديد، ويمكن الانتقال إليه بلوحة المفاتيح.

This development update retains the calendar, data storage and release limitations below.

## 0.9.3-beta09 · build 29 · development

- Added Android source, local reminders, widgets, a protected transfer flow and a Gregorian fallback for devices without a recent WebView.
- Separated civil date arithmetic from elapsed time. Explained assumptions for unknown birth times and repeated local times. Corrected anniversary calculations near skipped dates.
- Added a result-first confirmation path, accessible year progress, phone and tablet layouts, and localized recovery controls in all 17 languages.
- Added recovery when the web renderer exits or the packaged main page cannot be opened. A new gesture is required after the hidden view becomes available. Unsaved input is discarded on recovery.
- Reduced redundant background updates and made saved entries, widget choices and transfer confirmations depend on the current revision. Exports omit reminders and widget preferences.
- Added local tools to prepare static Pages and offline PWA packages with separate privacy drafts. They do not deploy to a hosting service.

### Known limits

The age calculation follows the local civil calendar and a stated convention for leap-day birthdays. Non-Gregorian conversions can vary by data source and observation. A known future Chinese calendar discrepancy remains for 28 September 2057. Check original records for historical dates.

Exported backup files are encrypted. The app does not add its own encryption layer to the on-device database or browser storage. Keep backups separate from passphrases. Device power, long-term stability, assistive technology, store materials and policy approval require separate release checks.

هذا إصدار تجريبي للتطوير. تبقى التحويلات غير الميلادية إرشادية، وتضيع المدخلات غير المحفوظة عند تعطل العارض. راجع [طريقة التشغيل](README.md) و[نطاق الفحوص](checks/README.md) قبل التجربة.
