package io.github.murad135.agebloom;
public final class GateCases {
    static int n;
    static void expect(boolean ok){if(!ok)throw new AssertionError("case "+n);n++;}
    public static void main(String[] args){
        FrameGate g=new FrameGate();
        expect(!g.accepts(100));
        int first=g.begin();
        expect(!g.accepts(123));
        g.cover();
        expect(!g.submitted(first,500));
        expect(!g.accepts(501));
        int live=g.begin();
        expect(live!=first);
        expect(g.submitted(live,1000));
        expect(!g.submitted(live,1002));
        expect(!g.accepts(900));
        expect(!g.accepts(1000));
        expect(g.accepts(1001));
        g.submitted(first,500);
        expect(!g.accepts(750));
        for(int i=0;i<10000;i++){
            long when=3000L+10000L*i;
            expect(g.accepts(when-1));
            g.cover();expect(!g.accepts(when));
            int a=g.begin(),b=g.begin();
            expect(!g.submitted(a,when+1));
            expect(!g.accepts(when+3));
            expect(g.submitted(b,when+30));
            expect(!g.accepts(when-1));
            expect(!g.accepts(when+21));
            expect(!g.accepts(when+30));
            expect(g.accepts(when+31));
            expect(!g.submitted(a,when+3000));
            expect(g.accepts(when+3001));
        }
        System.out.println("PASS frame generation, covered contacts, exact boundary and re-entry "+n);
    }
}
