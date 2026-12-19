package io.github.murad135.agebloom;

/** A contact belongs to the frame that was visible at finger-down.
 * Only a frame from the most recent uncover can admit new contacts.
 * All calls use Android's uptime time base and run on the UI thread. */
final class FrameGate {
    private int generation;
    private long shownAfter=Long.MAX_VALUE;

    void cover(){
        generation++;
        shownAfter=Long.MAX_VALUE;
    }
    int begin(){
        cover();
        return generation;
    }
    boolean submitted(int ticket,long uptime){
        if(ticket!=generation||shownAfter!=Long.MAX_VALUE)return false;
        shownAfter=uptime;
        return true;
    }
    boolean accepts(long downTime){
        return downTime>shownAfter;
    }
}
