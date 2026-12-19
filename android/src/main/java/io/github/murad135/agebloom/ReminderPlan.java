package io.github.murad135.agebloom;
import java.time.*;

/** One local occurrence per anniversary, including a short delay across midnight. */
final class ReminderPlan {
    static ZonedDateTime at(LocalDate birth,int year,int lead,LocalTime clock,ZoneId zone){
        return birth.withYear(year).minusDays(lead).atTime(clock).atZone(zone);
    }
    static boolean eligible(ZonedDateTime at,ZonedDateTime now,int year,int planned,int delivered){
        return planned==year && delivered<year && !now.isBefore(at)
                && Duration.between(at,now).compareTo(Duration.ofHours(6))<0;
    }
}
