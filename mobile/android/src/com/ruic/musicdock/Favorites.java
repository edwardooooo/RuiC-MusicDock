package com.ruic.musicdock;

import java.util.*;
import org.json.*;

final class Favorites {
    private Favorites(){}
    static String encode(List<Track> items){
        JSONArray list=new JSONArray();
        for(Track t:items)list.put(t.encode());
        return list.toString();
    }
    static List<Track> decode(String text){
        List<Track> out=new ArrayList<>();
        if(text==null||text.trim().isEmpty())return out;
        try{
            JSONArray list=new JSONArray(text);
            Set<String> seen=new HashSet<>();
            for(int i=0;i<list.length();i++)try{
                Track t=Track.decode(list.getString(i));
                if(seen.add(t.key()))out.add(t);
            }catch(Exception ignored){}
        }catch(JSONException ignored){}
        return out;
    }
}
