package io.github.murad135.agebloom;

import android.app.Instrumentation;
import android.os.Bundle;
import android.icu.util.VersionInfo;
import java.util.Locale;

/** Separate, test-only instrumentation for the installed preview. Never opens a book or an activity. */
public final class WidgetDays extends Instrumentation {
    private static final String[][] CASES = {
        // Language, local fallback, singular, two
        {"ar-IQ", "يوم", "يوم", "يومان"},
        {"ckb", "ڕۆژ", "1 ڕۆژ", "2 ڕۆژ"},
        {"cs-CZ", "Dny", "1 den", "2 dny"},
        {"de-DE", "Tage", "1 Tag", "2 Tage"},
        {"el-GR", "Ημέρες", "1 ημέρα", "2 ημέρες"},
        {"en", "days", "1 day", "2 days"},
        {"es-ES", "Días", "1 día", "2 días"},
        {"fr", "jours", "1 jour", "2 jours"},
        {"it-IT", "Giorni", "1 giorno", "2 giorni"},
        {"nl-NL", "Dagen", "1 dag", "2 dagen"},
        {"pl-PL", "Dni", "1 dzień", "2 dni"},
        {"pt-PT", "Dias", "1 dia", "2 dias"},
        {"ro-RO", "Zile", "1 zi", "2 zile"},
        {"ru-RU", "Дни", "1 день", "2 дня"},
        {"sv-SE", "Dagar", "1 dygn", "2 dygn"},
        {"tr", "gün", "1 gün", "2 gün"},
        {"uk-UA", "Дні", "1 день", "2 дні"}
    };

    // Allow local digits and nonbreaking spaces. Preserve letters and case.
    private static String comparable(String value) {
        StringBuilder out = new StringBuilder();
        for (char c : value.toCharArray()) {
            int digit = Character.digit(c, 10);
            if (digit >= 0) out.append(digit);
            else if (Character.isSpaceChar(c)) out.append(' ');
            else out.append(c);
        }
        return out.toString();
    }

    // Independent integer rules for the widget range. Expect exactly one spelling
    // per input and locale-data version, including at 0 and at century boundaries.
    private static String expected(String[] row, int n, int icu) {
        if (n == 1) return row[2];
        if (n == 2) return row[3];
        int last = n % 10, pair = n % 100;
        switch (row[0]) {
            case "ar-IQ":
                if (pair >= 3 && pair <= 10) return n + " أيام";
                return n + (pair >= 11 ? " يومًا" : " يوم");
            case "cs-CZ":
                if (n == 3 || n == 4) return n + " dny";
                // ICU's Czech duration/day/other changed between 69.1 and 70.1.
                return n + (icu < 70 ? " dní" : " dnů");
            case "fr":
                return n + (n == 0 ? " jour" : " jours");
            case "ro-RO":
                return n + (n > 0 && (pair == 0 || pair >= 20) ? " de zile" : " zile");
            case "ru-RU":
            case "uk-UA":
                boolean ru = "ru-RU".equals(row[0]);
                if (last == 1 && pair != 11) return n + " день";
                if (last >= 2 && last <= 4 && (pair < 12 || pair > 14))
                    return n + (ru ? " дня" : " дні");
                return n + (ru ? " дней" : " днів");
            default:
                return n + row[3].substring(1);
        }
    }

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        int icu = VersionInfo.ICU_VERSION.getMajor();
        result.putInt("icuMajor", icu);
        int count = 0, errors = 0;
        try {
            if (!"io.github.murad135.agebloom.preview".equals(getTargetContext().getPackageName()))
                throw new IllegalStateException();
            for (String[] row : CASES) {
                Locale locale = Locale.forLanguageTag(row[0]);
                for (int n = 0; n <= 366; n++) {
                    String text = comparable(BloomWidget.dayLabel(locale, n, row[1]));
                    count++;
                    boolean ok = expected(row, n, icu).equals(text);
                    if (!ok && ++errors <= 8) result.putString("unexpected" + errors, row[0] + "/" + n + "/" + text);
                }
            }
        } catch (Exception | LinkageError e) {
            result.putString("problem", e.getClass().getSimpleName());
            errors++;
        }
        result.putInt("values", count);
        result.putInt("examples", count);
        result.putInt("errors", errors);
        finish(count == 17 * 367 && errors == 0 ? -1 : 0, result);
    }
}
