package io.github.murad135.agebloom;

/** Reserve only a fractional CSS cell at a physical system bar or cutout.
 * WebView rounds its layout width up to whole dp at default scale. On a
 * fractional-density display that last cell can extend past the safe edge.
 * Keep normal single-pixel raster rounding and never round into a system bar.
 */
final class PageWidth {
    private PageWidth(){}
    static int edge(int pixels,int dpi){
        if(pixels<=0||dpi<=0)return 0;
        long units=160L*pixels;
        long fraction=units%dpi;
        if(fraction==0||dpi-fraction<=160||units<dpi)return 0;
        return (int)((fraction+159)/160);
    }
}
