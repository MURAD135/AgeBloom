package io.github.murad135.agebloom;
import java.time.*;
import java.util.*;
import java.time.temporal.*;
/** Pure JVM boundary checks of the actual two Java calculations, no UI objects instantiated. */
public final class DateChecks {
  static long ageCases,clockCases,windowCases;
  static LocalDate anchor(LocalDate date,int months){
    YearMonth m=YearMonth.from(date).plusMonths(months);
    return m.atDay(Math.min(date.getDayOfMonth(),m.lengthOfMonth()));
  }
  static void check(boolean test){if(!test)throw new AssertionError();}
  static void period(LocalDate from,LocalDate to){
    long[] p=BasicAge.between(from,to);
    int k=Math.toIntExact(p[0]*12+p[1]);
    check(p[0]>=0&&p[1]>=0&&p[1]<12&&p[2]>=0);
    check(anchor(from,k).plusDays(p[2]).equals(to)&&anchor(from,k+1).isAfter(to));
    ageCases++;
  }
  static void occurrence(LocalDate birth,int year,int lead,LocalTime time,String name){
    ZoneId zone=ZoneId.of(name);
    ZonedDateTime actual=ReminderPlan.at(birth,year,lead,time,zone);
    YearMonth current=YearMonth.of(year,birth.getMonth());
    LocalDate day=current.atDay(Math.min(current.lengthOfMonth(),birth.getDayOfMonth())).minusDays(lead);
    LocalDateTime local=LocalDateTime.of(day,time);
    List<ZoneOffset> offsets=zone.getRules().getValidOffsets(local);
    if(offsets.isEmpty()){
      var gap=zone.getRules().getTransition(local);
      check(gap!=null&&gap.isGap()&&actual.toLocalDateTime().equals(local.plusSeconds(gap.getDuration().getSeconds())));
    }else check(actual.toLocalDateTime().equals(local)&&actual.getOffset().equals(offsets.get(0)));
    clockCases++;
    check(!ReminderPlan.eligible(actual,actual.minusNanos(1),year,year,year-1));
    check(ReminderPlan.eligible(actual,actual,year,year,year-1));
    check(ReminderPlan.eligible(actual,actual.plusHours(6).minusNanos(1),year,year,year-1));
    check(!ReminderPlan.eligible(actual,actual.plusHours(6),year,year,year-1));
    check(!ReminderPlan.eligible(actual,actual.plusSeconds(2),year,year,year));
    check(!ReminderPlan.eligible(actual,actual.plusSeconds(2),year,year+1,year-1));
    windowCases+=6;
  }
  public static void main(String[] ignored){
    SplittableRandom r=new SplittableRandom(17122026);
    for(int y=1800;y<=2100;y++)for(int m=1;m<=12;m++){
      LocalDate end=YearMonth.of(y,m).atEndOfMonth();
      for(int i=0;i<4;i++)for(int d:new int[]{0,1,27,28,29,30,31,59,60,364,365,366,1460,1461,36524,36525,59999,r.nextInt(60000)})
        period(end.minusDays(i),end.minusDays(i).plusDays(d));
    }
    for(String zone:new String[]{"Asia/Baghdad","Europe/Berlin","America/New_York","Pacific/Apia","Australia/Lord_Howe","Asia/Kathmandu"}){
      for(int y=2000;y<=2100;y++)for(LocalDate birth:new LocalDate[]{LocalDate.of(2000,2,29),LocalDate.of(1997,1,1),LocalDate.of(1997,3,1),LocalDate.of(1900,12,31)})
        for(int d:new int[]{0,1,7})for(LocalTime t:new LocalTime[]{LocalTime.MIDNIGHT,LocalTime.of(1,30),LocalTime.of(2,30),LocalTime.of(23,59)})occurrence(birth,y,d,t,zone);
    }
    occurrence(LocalDate.of(2000,3,9),2025,0,LocalTime.of(2,30),"America/New_York");
    occurrence(LocalDate.of(2000,11,2),2025,0,LocalTime.of(1,30),"America/New_York");
    occurrence(LocalDate.of(2000,12,30),2011,0,LocalTime.NOON,"Pacific/Apia");
    occurrence(LocalDate.of(2000,10,5),2025,0,LocalTime.of(2,10),"Australia/Lord_Howe");
    System.out.printf(Locale.US,"PASS BasicAge=%d ReminderPlan=%d eligibility=%d JVM=%s%n",ageCases,clockCases,windowCases,System.getProperty("java.version"));
  }
}
