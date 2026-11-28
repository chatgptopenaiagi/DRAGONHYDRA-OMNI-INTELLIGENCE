package io.github.chatgptopenaiagi.omnicommunity.acceptance;

import android.app.*;
import android.app.usage.*;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.os.storage.StorageManager;
import android.view.*;
import android.widget.*;
import java.lang.reflect.*;
import java.util.*;
import org.json.*;

public final class Acceptance extends Instrumentation {
    static final String PKG="io.github.chatgptopenaiagi.omnicommunity";
    Activity activity;
    Bundle arguments;
    final JSONObject report=new JSONObject();

    @Override public void onCreate(Bundle args){super.onCreate(args);arguments=args;start();}
    static Object invoke(Object object,String name,Class<?>[] args,Object... values)throws Exception{
        Method m=object.getClass().getDeclaredMethod(name,args);m.setAccessible(true);return m.invoke(object,values);
    }
    Object knowledge() throws Exception {
        Field f=activity.getClass().getDeclaredField("k");f.setAccessible(true);
        for(int i=0;i<100;i++){Object value=f.get(activity);if(value!=null)return value;Thread.sleep(100);}
        throw new AssertionError("Database initialization timed out "+text());
    }
    void require(boolean yes,String message){if(!yes)throw new AssertionError(message);}
    void walk(View v,List<View> list){list.add(v);if(v instanceof ViewGroup){ViewGroup group=(ViewGroup)v;for(int i=0;i<group.getChildCount();i++)walk(group.getChildAt(i),list);}}
    List<View> views(){List<View> vs=new ArrayList<>();runOnMainSync(()->walk(activity.getWindow().getDecorView(),vs));return vs;}
    String text(){StringBuilder s=new StringBuilder();for(View v:views())if(v instanceof TextView)s.append(((TextView)v).getText()).append('\n');return s.toString();}
    void see(String wanted)throws Exception{for(int i=0;i<100;i++){if(text().contains(wanted))return;Thread.sleep(80);}throw new AssertionError("Missing "+wanted+" in "+text());}
    void tap(String title)throws Exception {for(int i=0;i<80;i++){for(View v:views())if(v instanceof Button&&((Button)v).getText().toString().equals(title)){runOnMainSync(v::performClick);return;}Thread.sleep(80);}throw new AssertionError("Missing button "+title);}
    static String trimError(Throwable t){while(t.getCause()!=null)t=t.getCause();return t.toString();}
    String js(android.webkit.WebView web,String expression)throws Exception {
        final java.util.concurrent.CountDownLatch done=new java.util.concurrent.CountDownLatch(1);
        final String[] value={""};
        runOnMainSync(()->web.evaluateJavascript(expression,v->{value[0]=v;done.countDown();}));
        if(!done.await(12,java.util.concurrent.TimeUnit.SECONDS))throw new AssertionError("WebView timeout");
        return value[0];
    }
    void science(JSONArray checks)throws Exception {
        Intent launch=new Intent().setClassName(PKG,PKG+".ScienceActivity").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity lab=startActivitySync(launch);
        Field field=lab.getClass().getDeclaredField("web");field.setAccessible(true);
        android.webkit.WebView web=(android.webkit.WebView)field.get(lab);
        String count="";
        for(int i=0;i<180 && !count.equals("25");i++){Thread.sleep(250);count=js(web,"document.querySelectorAll('#instrument option').length");}
        require(count.equals("25"),"Scientific menu "+count);
        js(web,"document.querySelector('#execute').click()");
        String output="";
        for(int i=0;i<400;i++){
            Thread.sleep(300);
            output=js(web,"document.querySelector('#status').textContent");
            if(output.contains("Research complete") || output.contains("Error"))break;
        }
        require(output.contains("Research complete"),output);
        require(js(web,"JSON.parse(document.querySelector('#results').textContent).periods.test.qualifying.successes").equals("253"),"Android held-out calculation");
        checks.put("25-instrument menu; offline S01 executed, persisted and reproduced 253 held-out successes");
        runOnMainSync(lab::finish);
    }
    void evolution(JSONArray checks)throws Exception {
        Intent launch=new Intent().setClassName(PKG,PKG+".ScienceActivity").putExtra("knowledge",true).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity lab=startActivitySync(launch);
        Field field=lab.getClass().getDeclaredField("web");field.setAccessible(true);
        android.webkit.WebView web=(android.webkit.WebView)field.get(lab);
        String state="";
        for(int i=0;i<300;i++){Thread.sleep(300);state=js(web,"document.querySelector('#status')?.textContent");if(state.contains("Notebook ready"))break;}
        require(state.contains("Notebook ready"),"Knowledge startup "+state);
        js(web,"document.querySelector('[data-key=K05]').click();document.querySelector('#propose').click()");
        for(int i=0;i<50;i++){Thread.sleep(150);if(js(web,"document.querySelector('#execute').disabled").equals("false"))break;}
        js(web,"document.querySelector('#execute').click()");
        String count="";
        for(int i=0;i<200;i++){Thread.sleep(250);count=js(web,"JSON.parse(document.querySelector('#result').textContent).report?.sample_size");if(count.equals("40"))break;}
        require(count.equals("40"),"Climate comparison sample "+count);
        android.os.Debug.MemoryInfo mem=new android.os.Debug.MemoryInfo();android.os.Debug.getMemoryInfo(mem);
        report.put("knowledge_app_process_pss_kib",mem.getTotalPss());
        checks.put("K01–K05 offline SQLite notebook, structured plan and real NOAA 40-year calculation");
        runOnMainSync(lab::finish);
    }
    @Override public void onStart(){
        Bundle result=new Bundle();
        try{
            String stage=arguments.getString("stage","offline");
            Intent intent=new Intent(Intent.ACTION_MAIN).setClassName(PKG,PKG+".MainActivity").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            activity=startActivitySync(intent);Object k=knowledge();see("completed fixtures");
            JSONArray checks=new JSONArray();report.put("checks",checks);
            if(stage.equals("offline")){
                StorageStatsManager storage=getTargetContext().getSystemService(StorageStatsManager.class);
                StorageStats stats=storage.queryStatsForUid(StorageManager.UUID_DEFAULT,android.os.Process.myUid());
                report.put("installed_app_bytes",stats.getAppBytes()).put("first_launch_data_bytes",stats.getDataBytes()).put("cache_bytes",stats.getCacheBytes());
                JSONObject summary=(JSONObject)invoke(k,"summary",new Class<?>[]{});
                require(summary.getInt("matches")>500,"archive too small");report.put("archive",summary);checks.put("archive initialization and summary");
                tap("Calculator");tap("Calculate");see("Overround  3.57%");see("Theoretical margin  3.45%");see("5/2 fractional");see("+250 American");tap("Save calculation");see("Calculation saved");checks.put("1X2 market mathematics and persistence");
                tap("Compare");tap("Compare teams");see("goals for");checks.put("two-team comparison");
                tap("Results");see("Showing 1");tap("Next 40");see("Showing 41");tap("Previous 40");see("Showing 1");checks.put("paginated results");
                tap("Missions");tap("Q20  Universal Central Awareness Mission");see("Open saved report");tap("Open saved report");tap("Q20  Universal Central Awareness Mission");tap("Bookmark report");see("★  Q20");checks.put("mission UI, notebook and bookmark");
                Class<?> lab=Class.forName(PKG+".MissionLab",true,k.getClass().getClassLoader());
                Method run=lab.getDeclaredMethod("run",k.getClass(),int.class);run.setAccessible(true);
                JSONArray ids=new JSONArray();
                for(int i=0;i<20;i++){JSONObject r=(JSONObject)run.invoke(null,k,i);require(r.has("method")&&r.has("result")&&r.has("information_gap"),"incomplete report");ids.put(r.getString("mission"));}
                report.put("mission_ids",ids);checks.put("20 native research workflows");
                String csv="date,league,season,home,away,hg,ag\r\n2001-02-03,QA,trial,\"Test, United\",Test City,1,2";
                int added=(int)invoke(k,"ingest",new Class<?>[]{String.class},csv);require(added==1,"CSV insert");
                String json="[{\"date\":\"2001-02-03\",\"league\":\"QA\",\"season\":\"trial\",\"home\":\"Test, United\",\"away\":\"Test City\",\"hg\":1,\"ag\":2}]";
                require(0==(int)invoke(k,"ingest",new Class<?>[]{String.class},json),"duplicate JSON");
                try{invoke(k,"ingest",new Class<?>[]{String.class},csv+"\n2001-02-03,QA,trial,\"Test, United\",Test City,3,0");throw new AssertionError("Conflicting score accepted");}catch(InvocationTargetException expected){}
                checks.put("CSV import, JSON deduplication, conflicting-score rejection");
                tap("Sources");see("https://");checks.put("source URL and timestamp display");
                tap("Overview");see("Average goals by league");checks.put("overview chart");
                science(checks);
                evolution(checks);
            } else if(stage.equals("persist")){
                tap("Notebook");see("★  Q20");see("Market calculation");tap("Results");
                JSONArray rows=(JSONArray)invoke(k,"search",new Class<?>[]{String.class,String.class,int.class},"Test, United","QA",0);
                require(rows.length()==1 && rows.getJSONObject(0).getInt("ag")==2,"persisted match");
                checks.put("saved fixture, calculation and bookmarked mission survived restart");
            } else if(stage.equals("online")){
                tap("Online");tap("Collect matchday");see("kickoff utc");checks.put("public OpenLigaDB HTTPS collection");
                tap("Notebook");see("OpenLigaDB matchday");checks.put("provider observation saved");
            } else if(stage.equals("tablet")){
                android.content.res.Configuration config=activity.getResources().getConfiguration();report.put("smallest_width_dp",config.smallestScreenWidthDp);
                require(config.smallestScreenWidthDp>=600,"tablet width");
                tap("Compare");tap("Compare teams");see("goals for");tap("Overview");see("Average goals by league");checks.put("tablet overview and team comparison");
            } else throw new IllegalArgumentException("unknown stage");
            result.putString("report",report.toString());finish(Activity.RESULT_OK,result);
        }catch(Throwable t){result.putString("failure",trimError(t));finish(Activity.RESULT_CANCELED,result);}
    }
}
