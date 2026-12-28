package io.github.murad135.agebloom;

/** The CSS layout viewport at default scale rounds up to a whole dp.
 * A browser may need one final partial device pixel. Never expand a view
 * into an inset and never pad by an entire grid cell or more. */
public final class ViewportCases {
    static int checks;
    static void check(boolean value){
        if(!value)throw new AssertionError("viewport case "+checks);
        checks++;
    }
    public static void main(String[] args){
        check(PageWidth.edge(1788,440)==1);
        check(PageWidth.edge(1080,440)==0);
        check(PageWidth.edge(0,440)==0);
        check(PageWidth.edge(400,0)==0);
        for(int dpi=120;dpi<=800;dpi+=5){
            double scale=dpi/160.0;
            for(int width=120;width<=4200;width++){
                int guard=PageWidth.edge(width,dpi);
                int available=width-guard;
                check(available>0&&guard>=0&&guard<Math.ceil(scale));
                double extent=Math.ceil(available/scale-1e-8)*scale;
                check(extent<=available+1.0000001);
                if(Math.ceil(width/scale-1e-8)*scale<=width+1.0000001)check(guard==0);
                check(PageWidth.edge(available,dpi)==0);
            }
        }
        System.out.println("PASS "+checks+" viewport checks");
    }
}
