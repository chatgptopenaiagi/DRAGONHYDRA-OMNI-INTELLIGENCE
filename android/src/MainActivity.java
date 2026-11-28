package io.github.chatgptopenaiagi.omnicommunity;

import android.app.*;
import android.content.*;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;

public final class MainActivity extends Activity {
    static final int INK=0xff142c31, MUTED=0xff476365, TEAL=0xff126459, PAPER=0xfff3f6f1;
    static final String[] TABS={"Overview","Results","Compare","Missions","Calculator","Notebook","Online","Sources"};
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    Knowledge k;
    LinearLayout panel, nav;
    ScrollView scroll;
    TextView status;
    int page=0,generation=0;
    String exportText="",activeQuery="",activeLeague="";
    int activeOffset=0;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if(state!=null) {page=state.getInt("page");exportText=state.getString("export","");activeQuery=state.getString("query","");activeLeague=state.getString("league","");activeOffset=state.getInt("offset");}
        getWindow().setStatusBarColor(INK);
        LinearLayout root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(PAPER);
        root.setPadding(dp(15),dp(9),dp(15),dp(4));setContentView(root);
        root.setOnApplyWindowInsetsListener((v,i)->{
            v.setPadding(i.getSystemWindowInsetLeft()+dp(15),i.getSystemWindowInsetTop()+dp(9),i.getSystemWindowInsetRight()+dp(15),i.getSystemWindowInsetBottom()+dp(4));
            return i.consumeSystemWindowInsets();
        });
        label(root,"DRAGONHYDRA  /  OMNI",20,true);
        HorizontalScrollView strip=new HorizontalScrollView(this);strip.setHorizontalScrollBarEnabled(false);root.addView(strip);
        nav=new LinearLayout(this);strip.addView(nav);
        for(int i=0;i<TABS.length;i++){final int id=i;button(nav,TABS[i],()->screen(id));}
        scroll=new ScrollView(this);scroll.setFillViewport(true);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        panel=column();panel.setPadding(0,dp(6),0,dp(16));scroll.addView(panel);
        status=label(root,"Opening historical archive…",13,false);
        worker.execute(()->{
            try { Knowledge loaded=new Knowledge(getApplicationContext());runOnUiThread(()->{if(isDestroyed()){loaded.close();return;}k=loaded;screen(page);reportFullyDrawn();}); }
            catch(Exception e){runOnUiThread(()->status.setText("Archive unavailable · "+error(e)));}
        });
    }

    @Override public void onSaveInstanceState(Bundle state){
        super.onSaveInstanceState(state);
        state.putInt("page",page); state.putString("export",exportText); state.putString("query",activeQuery);state.putString("league",activeLeague);state.putInt("offset",activeOffset);
    }
    @Override public void onDestroy(){
        if(k!=null)worker.execute(()->k.close());worker.shutdown();super.onDestroy();
    }
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private LinearLayout column(){LinearLayout c=new LinearLayout(this);c.setOrientation(LinearLayout.VERTICAL);return c;}
    TextView label(LinearLayout host,String text,int sp,boolean bold){
        TextView t=new TextView(this);t.setText(text);t.setTextColor(bold?INK:MUTED);t.setTextSize(sp);t.setPadding(0,dp(4),0,dp(4));t.setTextIsSelectable(true);
        if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);host.addView(t);return t;
    }
    private void heading(String title){label(panel,title,29,true);}
    Button button(LinearLayout host,String title,Runnable action){
        Button b=new Button(this);b.setText(title);b.setAllCaps(false);b.setTextColor(TEAL);b.setOnClickListener(v->action.run());host.addView(b);return b;
    }
    EditText field(LinearLayout host,String hint,String value){
        EditText input=new EditText(this);input.setSingleLine(true);input.setTextColor(INK);input.setHintTextColor(MUTED);input.setTextSize(16);input.setHint(hint);input.setContentDescription(hint);input.setText(value);host.addView(input);return input;
    }
    Spinner select(LinearLayout host,List<String> items,String label){
        Spinner s=new Spinner(this);s.setContentDescription(label);ArrayAdapter<String> adapter=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,items);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);s.setAdapter(adapter);host.addView(s);return s;
    }
    interface Task<T>{T run() throws Exception;}
    interface Show<T>{void display(T result) throws Exception;}
    private static String error(Exception e){return e.getMessage()==null?e.getClass().getSimpleName():e.getMessage();}
    <T> void job(Task<T> task,Show<T> show){
        final int view=generation;status.setText("Working…");
        worker.execute(()->{try{T value=task.run();runOnUiThread(()->{if(!isDestroyed()&&view==generation){try{status.setText("");show.display(value);}catch(Exception e){status.setText(error(e));}}});}
            catch(Exception e){runOnUiThread(()->{if(!isDestroyed()&&view==generation)status.setText("Unable to complete · "+error(e));});}});
    }
    void screen(int id){
        if(k==null)return;
        page=id;generation++;panel.removeAllViews();status.setText("");scroll.scrollTo(0,0);
        for(int i=0;i<nav.getChildCount();i++){Button b=(Button)nav.getChildAt(i);b.setTextColor(i==id?Color.WHITE:TEAL);b.setBackgroundTintList(ColorStateList.valueOf(i==id?TEAL:0xffdde9e5));}
        switch(id){
            case 0: overview();break;case 1: results();break;case 2: compare();break;case 3: missions();break;
            case 4: calculator();break;case 5: notebook();break;case 6: online();break;case 7: sources();break;
        }
    }
    void overview(){
        heading("Football research desk");
        job(()->k.summary(),s->{
            label(panel,String.format(Locale.getDefault(),"%,d completed fixtures",s.getInt("matches")),25,true);
            label(panel,s.getString("first")+"  —  "+s.getString("latest")+"  ·  "+s.getInt("leagues")+" leagues",16,false);
            button(panel,"Explore match results",()->screen(1));
            button(panel,"Run a research mission",()->screen(3));
            button(panel,"Universal Knowledge Evolution",()->startActivity(new Intent(this,ScienceActivity.class).putExtra("knowledge",true)));
            button(panel,"Scientific Strategy Laboratory",()->startActivity(new Intent(this,ScienceActivity.class)));
            label(panel,"Average goals by league",20,true);
            job(()->k.rows(MissionLab.LEAGUES),rows->{for(int i=0;i<rows.length();i++){
                JSONObject r=rows.getJSONObject(i);String league=r.getString("league");double value=r.getDouble("goals_per_match");
                Button name=button(panel,league+"   "+value,()->{activeLeague=league;activeQuery="";activeOffset=0;screen(1);});name.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
                ProgressBar bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);
                bar.setMax(500);bar.setProgress((int)Math.round(value*100));bar.setProgressTintList(ColorStateList.valueOf(TEAL));bar.setContentDescription(league+", "+value+" goals per match");panel.addView(bar);
            }});
        });
    }
    void results(){
        heading("Match results");
        EditText query=field(panel,"Team name or event date",activeQuery);
        job(()->k.rows("SELECT DISTINCT league FROM games ORDER BY league"),rows->{
            List<String> leagues=new ArrayList<>(Collections.singletonList("All leagues"));
            for(int i=0;i<rows.length();i++)leagues.add(rows.getJSONObject(i).getString("league"));
            Spinner choice=select(panel,leagues,"League");choice.setSelection(Math.max(0,leagues.indexOf(activeLeague)));
            button(panel,"Apply search",()->{activeQuery=query.getText().toString();activeLeague=choice.getSelectedItemPosition()==0?"":choice.getSelectedItem().toString();activeOffset=0;screen(1);});
            button(panel,"Import match CSV or JSON",()->pick(false));
            job(()->k.search(activeQuery,activeLeague,activeOffset),matches->{
                label(panel,matches.length()==0?"No matching results":"Showing "+(activeOffset+1)+"–"+(activeOffset+matches.length()),15,false);
                for(int i=0;i<matches.length();i++){
                    JSONObject r=matches.getJSONObject(i);String title=r.getString("home")+"  "+r.getInt("hg")+" : "+r.getInt("ag")+"  "+r.getString("away");
                    Button b=button(panel,title,()->match(r));b.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
                    label(panel,r.getString("date")+"  ·  "+r.getString("league"),14,false);
                }
                if(activeOffset>0)button(panel,"Previous 40",()->{activeOffset-=40;screen(1);});
                if(matches.length()==40)button(panel,"Next 40",()->{activeOffset+=40;screen(1);});
            });
        });
    }
    private void match(JSONObject r){
        job(()->{JSONObject detail=new JSONObject(r.toString());int source=r.getInt("source_id");
            detail.put("evidence",source<0?"Local user import":k.rows("SELECT url,collected_at FROM archive.sources WHERE id=?",Integer.toString(source)));return detail.toString(2);},
            detail->new AlertDialog.Builder(this).setTitle("Match evidence").setMessage(detail)
                .setNegativeButton("Close",null).setPositiveButton("Save to notebook",(d,w)->job(()->{k.save("Match · "+r.optString("home")+" / "+r.optString("away"),detail);return "Fixture saved";},status::setText)).show());
    }
    void compare(){
        heading("Team comparison");
        job(()->k.rows("SELECT home AS team FROM games UNION SELECT away FROM games ORDER BY team"),rows->{
            List<String> names=new ArrayList<>();for(int i=0;i<rows.length();i++)names.add(rows.getJSONObject(i).getString("team"));
            Spinner a=select(panel,names,"First team"), b=select(panel,names,"Second team");if(names.size()>1)b.setSelection(1);
            LinearLayout detail=column();
            button(panel,"Compare teams",()->{
                String first=a.getSelectedItem().toString(),second=b.getSelectedItem().toString();
                job(()->k.rows("SELECT team,count(*) played,sum(gf>ga) wins,sum(gf=ga) draws,sum(gf<ga) losses,sum(gf) scored,sum(ga) conceded FROM ("+MissionLab.TEAMS+") WHERE team IN (?,?) GROUP BY team ORDER BY team",first,second),table->{
                    detail.removeAllViews();for(int j=0;j<table.length();j++){JSONObject r=table.getJSONObject(j);
                        label(detail,r.getString("team"),20,true);label(detail,r.getInt("played")+" played  ·  "+r.getInt("wins")+" W  /  "+r.getInt("draws")+" D  /  "+r.getInt("losses")+" L\n"+r.getInt("scored")+" goals for  ·  "+r.getInt("conceded")+" against",16,false);}
                });
            });panel.addView(detail);
        });
    }
    void missions(){
        heading("Research missions");
        for(int i=0;i<k.missions.length();i++){
            JSONObject m=k.missions.optJSONObject(i);final int index=i;String title=m.optString("id")+"  "+m.optString("title");
            button(panel,title,()->{
                generation++;panel.removeAllViews();scroll.scrollTo(0,0);heading(m.optString("title"));label(panel,m.optString("instruction"),15,false);
                job(()->{JSONObject report=MissionLab.run(k,index);String body=report.toString(2);k.save(title,body);return report;},r->{
                    label(panel,r.getString("method"),17,true);
                    if(!r.getString("information_gap").isEmpty())label(panel,r.getString("information_gap"),16,false);
                    button(panel,"Open saved report",()->screen(5));button(panel,"All missions",()->screen(3));
                    label(panel,format(r.opt("result")),15,false);
                });
            });
        }
    }
    static String format(Object obj)throws Exception{
        if(obj==null||obj==JSONObject.NULL)return "";
        if(obj instanceof JSONArray){JSONArray arr=(JSONArray)obj;StringBuilder out=new StringBuilder();for(int i=0;i<arr.length();i++)out.append(format(arr.get(i))).append("\n");return out.toString();}
        if(obj instanceof JSONObject){JSONObject object=(JSONObject)obj;List<String> fields=new ArrayList<>();Iterator<String> it=object.keys();
            while(it.hasNext()){String key=it.next();fields.add(key.replace('_',' ')+"  "+format(object.get(key)));}return android.text.TextUtils.join("   ·   ",fields);}
        return String.valueOf(obj);
    }
    void calculator(){
        heading("Market calculator");label(panel,"Enter the three match-winner prices in the same format.",16,false);
        Spinner format=select(panel,Arrays.asList("decimal","fractional","american"),"Odds format");
        EditText home=field(panel,"Home price","2.00"),draw=field(panel,"Draw price","3.50"),away=field(panel,"Away price","4.00");
        LinearLayout result=column();
        button(panel,"Calculate",()->{try{
            JSONObject prices=new JSONObject().put("home",home.getText().toString()).put("draw",draw.getText().toString()).put("away",away.getText().toString());
            JSONObject r=Market.calculate(new JSONObject().put("market","1X2").put("format",format.getSelectedItem()).put("prices",prices));
            result.removeAllViews();label(result,"Overround  "+percent(r.getDouble("overround")),22,true);
            label(result,"Theoretical margin  "+percent(r.getDouble("theoretical_margin")),16,false);
            for(String name:new String[]{"home","draw","away"}){JSONObject o=r.getJSONObject("outcomes").getJSONObject(name);
                label(result,name+"  ·  "+converted(o.getString("decimal"))+"\nImplied "+percent(o.getDouble("implied"))+"  ·  normalized "+percent(o.getDouble("normalized")),16,false);}
            String body=r.toString(2);button(result,"Save calculation",()->job(()->{k.save("Market calculation",body);return "Calculation saved";},status::setText));
        }catch(Exception e){result.removeAllViews();label(result,"Check prices · "+error(e),16,true);}});
        panel.addView(result);
    }
    static String converted(String raw){
        java.math.BigDecimal decimal=new java.math.BigDecimal(raw),net=decimal.subtract(java.math.BigDecimal.ONE);
        java.math.BigDecimal american=net.compareTo(java.math.BigDecimal.ONE)>=0?net.movePointRight(2):
            java.math.BigDecimal.valueOf(-100).divide(net,java.math.MathContext.DECIMAL128);
        java.math.BigDecimal rounded=net.setScale(Math.min(6,Math.max(0,net.scale())),java.math.RoundingMode.HALF_UP);
        String fraction="below 1/1,000,000";
        if(rounded.signum()>0){
            java.math.BigInteger numerator=rounded.unscaledValue(),denominator=java.math.BigInteger.TEN.pow(rounded.scale()),gcd=numerator.gcd(denominator);
            fraction=(rounded.compareTo(net)==0?"":"≈ ")+numerator.divide(gcd)+"/"+denominator.divide(gcd);
        }
        return decimal.stripTrailingZeros().toPlainString()+" decimal  ·  "+fraction+" fractional  ·  "+
            (american.signum()>0?"+":"")+american.setScale(0,java.math.RoundingMode.HALF_UP).toPlainString()+" American (rounded)";
    }
    static String percent(double value){return String.format(Locale.ROOT,"%.2f%%",value*100);}
    void notebook(){
        heading("Research notebook");
        job(()->k.rows("SELECT id,created,title,star FROM reports ORDER BY star DESC,id DESC LIMIT 100"),rows->{
            label(panel,rows.length()==0?"Run a mission or save a fixture or calculation to begin.":"Most recent 100 entries, with bookmarks first.",15,false);
            for(int i=0;i<rows.length();i++){
                JSONObject r=rows.getJSONObject(i);long id=r.getLong("id"); String title=r.getString("title");
                button(panel,(r.getInt("star")==1?"★  ":"")+title,()->job(()->k.rows("SELECT * FROM reports WHERE id=?",Long.toString(id)).getJSONObject(0),this::displayReport));
                label(panel,r.getString("created"),14,false);
            }
        });
    }
    void displayReport(JSONObject r)throws Exception{
        generation++;panel.removeAllViews();scroll.scrollTo(0,0);String body=r.getString("body");boolean star=r.getInt("star")==1;long id=r.getLong("id");
        heading(r.getString("title"));button(panel,star?"Remove bookmark":"Bookmark report",()->job(()->{k.star(id,!star);return true;},v->screen(5)));
        button(panel,"Export report JSON",()->{exportText=body;pick(true);});
        button(panel,"Interpret with Ollama…",()->ai(body));
        button(panel,"Back to notebook",()->screen(5));label(panel,body,15,false);
    }
    void online(){
        heading("Current matchday");label(panel,"OpenLigaDB · Bundesliga. Retrieve the provider's matchday, kickoff times and available final scores.",16,false);
        button(panel,"Collect matchday",()->job(Network::matchday,r->{String body=r.toString(2);job(()->{k.save("OpenLigaDB matchday",body);return r;},data->{
            label(panel,data.getString("collected_at"),15,false);label(panel,format(data.getJSONArray("matches")),16,false);});}));
    }
    void sources(){
        heading("Archive sources");
        job(()->k.rows("SELECT id,url,collected_at FROM archive.sources ORDER BY id"),rows->{for(int i=0;i<rows.length();i++){JSONObject r=rows.getJSONObject(i);
            label(panel,"Source "+r.getInt("id")+"   ·   "+r.getString("collected_at"),16,true);
            label(panel,r.getString("url"),14,false);
        }});
    }
    void ai(String body){
        LinearLayout form=column();form.setPadding(dp(18),0,dp(18),0);
        label(form,"Send this report to your HTTPS Ollama server. Model text is an interpretation.",15,false);
        EditText endpoint=field(form,"HTTPS Ollama base URL",getPreferences(0).getString("endpoint",""));
        EditText model=field(form,"Installed model name",getPreferences(0).getString("model",""));
        new AlertDialog.Builder(this).setTitle("Interpret report").setView(form).setNegativeButton("Cancel",null).setPositiveButton("Send report",(d,w)->{
            String uri=endpoint.getText().toString().trim(),name=model.getText().toString().trim();
            job(()->{String answer=Network.interpret(uri,name,body);getPreferences(0).edit().putString("endpoint",uri).putString("model",name).apply();
                JSONObject note=new JSONObject().put("category","AI interpretation").put("model",name).put("response",answer).put("source_report",new JSONObject(body));k.save("AI interpretation · "+name,note.toString(2));return answer;},answer->new AlertDialog.Builder(this).setTitle("AI interpretation").setMessage(answer).setPositiveButton("Close",null).show());
        }).show();
    }
    void pick(boolean exporting){
        Intent i=new Intent(exporting?Intent.ACTION_CREATE_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(exporting?"application/json":"*/*");
        if(exporting)i.putExtra(Intent.EXTRA_TITLE,"omni-research.json");
        try{startActivityForResult(i,exporting?2:1);}catch(ActivityNotFoundException e){status.setText("System document picker unavailable");}
    }
    @Override protected void onActivityResult(int code,int result,Intent data){
        super.onActivityResult(code,result,data);if(result!=RESULT_OK||data==null||data.getData()==null)return;Uri uri=data.getData();
        if(!"content".equals(uri.getScheme())){status.setText("Select a document using the system picker");return;}
        if(code==1)job(()->k.ingest(Knowledge.read(getContentResolver().openInputStream(uri),4*1024*1024)),n->{new AlertDialog.Builder(this).setTitle("Import complete").setMessage(n+" new matches. Existing identical results were skipped.").setPositiveButton("OK",(d,w)->screen(1)).show();});
        if(code==2){String body=exportText;job(()->{try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new IOException("Document unavailable");out.write(body.getBytes(StandardCharsets.UTF_8));}return "Report exported";},status::setText);}
    }
}
