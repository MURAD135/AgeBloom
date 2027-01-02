package io.github.murad135.agebloom;

import java.util.*;

/** Account for every eligible person exactly once without retaining dismissed or edited notices. */
public final class ReminderBatchCases {
    private static int cases;
    private static void check(boolean ok){
        if(!ok)throw new AssertionError("batch check "+cases);
        cases++;
    }
    private static Set<String> ids(int start,int n){
        Set<String> s=new HashSet<>();
        for(int i=0;i<n;i++)s.add("id"+(start+i));
        return Collections.unmodifiableSet(s);
    }
    public static void main(String[] args){
        Set<String> none=Collections.emptySet(),one=ids(0,1),all=ids(0,1000);
        check(ReminderBatch.group(none,all,all,all).isEmpty());
        check(ReminderBatch.group(one,none,none,all).isEmpty());
        check(ReminderBatch.group(one,ids(1,7),none,all).isEmpty());
        check(ReminderBatch.group(one,ids(1,8),none,all).equals(ids(0,9)));
        check(ReminderBatch.group(one,none,one,all).equals(one));
        check(ReminderBatch.group(one,none,ids(1,64),all).isEmpty());
        for(int n:new int[]{2,3,8,20,49,50,51,52,64,1000}){
            Set<String> due=ids(0,n);
            check(ReminderBatch.group(due,none,none,all).equals(due));
            check(ReminderBatch.group(due,one,due,all).equals(due));
            check(ReminderBatch.group(due,ids(1000,5),ids(1500,18),all).equals(due));
            check(ReminderBatch.remaining(due,one).equals(ids(1,n-1)));
            check(ReminderBatch.remaining(due,due).isEmpty());
            check(ReminderBatch.remaining(due,ids(n,1)).equals(due));
        }
        // Two groups overlap and some old schedules no longer exist.
        check(ReminderBatch.group(ids(0,3),ids(2,5),ids(3,8),ids(0,8)).equals(ids(0,8)));
        // No active notification means the prior membership must stay dismissed.
        check(ReminderBatch.group(ids(0,2),none,none,all).equals(ids(0,2)));
        // Exhaust every small combination. Never mutate the supplied snapshots.
        for(int i=0;i<16;i++)for(int j=0;j<16;j++)for(int k=0;k<16;k++)for(int m=0;m<16;m++){
            Set<String> live=mask(i),due=mask(j&i),singles=mask(k),prior=mask(m);
            Set<String> group=ReminderBatch.group(due,singles,prior,live);
            Set<String> held=ReminderBatch.remaining(prior,singles);
            boolean batch=due.size()>1 || !Collections.disjoint(due,prior);
            for(String id:mask(15)){
                check(group.contains(id)==(batch&&live.contains(id)&&(prior.contains(id)||singles.contains(id)||due.contains(id))));
                check(held.contains(id)==(prior.contains(id)&&!singles.contains(id)));
            }
        }
        System.out.println("ReminderBatchCases PASS "+cases);
    }
    private static Set<String> mask(int bits){
        Set<String> a=new HashSet<>();
        for(int i=0;i<4;i++)if((bits&(1<<i))!=0)a.add("id"+i);
        return Collections.unmodifiableSet(a);
    }
}
