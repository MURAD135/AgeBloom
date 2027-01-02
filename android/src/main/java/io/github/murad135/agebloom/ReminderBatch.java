package io.github.murad135.agebloom;

import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

/** Decide membership only. Dates, names and notification content never enter this calculation. */
final class ReminderBatch {
    private ReminderBatch() {}
    // Keep ample headroom for platform summaries without relying on a device-specific quota.
    private static final int SINGLE_LIMIT=8;

    /** Empty means no group is needed. Only pass members of a currently active notification. */
    static Set<String> group(Set<String> due,Set<String> singles,Set<String> prior,Set<String> live){
        if(due.isEmpty() || (due.size()==1 && singles.size()<SINGLE_LIMIT
                && Collections.disjoint(prior,due)))return Collections.emptySet();
        Set<String> result=new HashSet<>(due);
        result.addAll(prior);
        result.addAll(singles);
        result.retainAll(live);
        return result;
    }

    static Set<String> remaining(Set<String> members,Set<String> removed){
        Set<String> keep=new HashSet<>(members);
        keep.removeAll(removed);
        return keep;
    }
}
