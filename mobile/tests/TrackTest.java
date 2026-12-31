package com.ruic.musicdock;

import java.util.*;
import org.json.*;

public class TrackTest {
    public static void main(String[] args) throws Exception {
        TreeMap<Integer,String> lrc=Track.lines("[offset:120]\n[00:01.2][00:03:50]海风\n[00:01.20]Wind");
        check(lrc.size()==2 && lrc.containsKey(3380) && "海风 / Wind".equals(lrc.get(1080)));
        JSONArray net=new JSONArray("[{\"id\":58,\"name\":\"潮汐\",\"artists\":[{\"name\":\"甲\"},{\"name\":\"乙\"}],\"duration\":61200}]");
        Track t=Sources.parse(0,net,true).get(0);
        check(t.duration==61 && t.artist.equals("甲 / 乙") && t.key().equals(Track.decode(t.encode()).key()));
        JSONArray kw=new JSONArray("[{'MUSICRID':'MUSIC_42','SONGNAME':'Piano','ARTIST':'歌手'}]");
        check(Sources.parse(1,kw,true).get(0).id.equals("42"));
        JSONArray cc=new JSONArray("[{'upload_id':1,'files':[{'file_name':'a.mp3','download_url':'https://example.org/a.mp3'},{'file_name':'a.flac','download_url':'https://example.org/a.flac'}]}]");
        check(Sources.parse(4,cc,true).get(0).quality.equals("FLAC"));
        check(Sources.parse(4,cc,false).get(0).quality.equals("MP3"));
        Track fav=new Track(1,"42","Piano","歌手",180,"https://example.org/cover.jpg","https://example.org/a.mp3","MP3");
        java.util.List<Track> restored=Favorites.decode(Favorites.encode(Arrays.asList(fav,fav,t)));
        check(restored.size()==2&&restored.get(0).key().equals(fav.key())&&restored.get(0).title.equals("Piano")
            &&restored.get(0).link.equals("https://example.org/a.mp3")&&restored.get(0).cover.equals("https://example.org/cover.jpg")
            &&restored.get(0).quality.equals("MP3")&&restored.get(0).duration==180&&restored.get(1).key().equals(t.key()));
        check(Favorites.decode("").isEmpty()&&Favorites.decode("not json").isEmpty()&&Favorites.decode("[\\\"broken\\\"]").isEmpty());
        try{Sources.secure("file:///tmp/song");throw new AssertionError();}catch(java.io.IOException expected){}
        System.out.println("MusicDock Java core tests passed");
    }
    static void check(boolean ok){if(!ok)throw new AssertionError();}
}
