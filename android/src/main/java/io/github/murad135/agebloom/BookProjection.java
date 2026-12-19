package io.github.murad135.agebloom;

import java.util.HashMap;
import java.util.Iterator;
import org.json.*;

/** Rebuild derived data from the authoritative book. Preferences only select display options. */
final class BookProjection {
    private BookProjection(){}
    // Only these fields are needed to reconstruct the visible widget.
    private static JSONObject choice(JSONObject item)throws JSONException{
        if(item==null||!item.has("id"))return new JSONObject();
        return new JSONObject().put("id",item.getString("id"))
            .put("showName",item.optBoolean("showName")).put("age",item.optBoolean("age"));
    }
    static JSONObject compact(JSONObject live)throws JSONException{
        JSONObject saved=new JSONObject();
        for(String key:new String[]{"choiceVersion","widgetEpoch","labels","dark","lang","rev"})
            if(live.has(key))saved.put(key,live.get(key));
        JSONObject widgets=live.optJSONObject("widgets");
        if(widgets!=null){
            JSONObject map=new JSONObject();
            for(Iterator<String> it=widgets.keys();it.hasNext();){
                String key=it.next();
                map.put(key,choice(widgets.optJSONObject(key)));
            }
            saved.put("widgets",map);
        }else if(live.has("widget"))saved.put("widget",choice(live.optJSONObject("widget")));
        return saved;
    }
    static void hideNames(JSONObject state)throws JSONException{
        if(state.optJSONObject("widget")!=null)state.getJSONObject("widget").put("showName",false).remove("name");
        JSONObject widgets=state.optJSONObject("widgets");
        if(widgets==null)return;
        for(Iterator<String> it=widgets.keys();it.hasNext();){
            JSONObject item=widgets.optJSONObject(it.next());
            if(item!=null&&item.has("id"))item.put("showName",false).remove("name");
        }
    }
    static JSONObject apply(JSONObject state,JSONObject book,String epoch)throws JSONException{
        state.remove("plans");
        HashMap<String,JSONObject> index=new HashMap<>();
        JSONArray people=book.getJSONArray("people"),alerts=new JSONArray();
        for(int i=0;i<people.length();i++){
            JSONObject p=people.getJSONObject(i);
            String id=p.getString("id");index.put(id,p);
            JSONObject a=p.optJSONObject("alert");
            if(a!=null)alerts.put(new JSONObject().put("id",id).put("date",p.getString("date"))
                .put("ahead",a.getInt("ahead")).put("time",a.getString("time")));
        }
        JSONObject widgets=state.optJSONObject("widgets");
        if(!epoch.equals(state.optString("widgetEpoch",""))){
            widgets=new JSONObject();state.remove("widget");
        }
        if(widgets!=null){
            Iterator<String> keys=widgets.keys();
            while(keys.hasNext()){
                String key=keys.next();
                widgets.put(key,resolve(widgets.optJSONObject(key),index));
            }
            state.put("widgets",widgets);state.remove("widget");
        }else if(state.has("widget")){
            state.put("widget",resolve(state.optJSONObject("widget"),index));
        }
        return state.put("widgetEpoch",epoch).put("rev",book.getString("rev")).put("alerts",alerts);
    }
    private static JSONObject resolve(JSONObject choice,HashMap<String,JSONObject> index)throws JSONException{
        JSONObject person=choice==null?null:index.get(choice.optString("id"));
        if(person==null)return new JSONObject();
        boolean visible=choice.optBoolean("showName");
        return new JSONObject().put("id",person.getString("id")).put("date",person.getString("date"))
            .put("age",choice.optBoolean("age")).put("showName",visible)
            .put("name",visible?person.getString("name"):"");
    }
}
