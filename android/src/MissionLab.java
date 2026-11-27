package io.github.chatgptopenaiagi.omnicommunity;

import java.time.Instant;
import org.json.*;

final class MissionLab {
    static final String LEAGUES = "SELECT league,count(*) matches,round(avg(hg+ag),2) goals_per_match,round(avg(hg>ag)*100,1) home_wins_pct FROM games GROUP BY league ORDER BY league";
    static final String OUTCOMES = "SELECT count(*) matches,sum(hg>ag) home_wins,sum(hg=ag) draws,sum(hg<ag) away_wins FROM games";
    static final String TEAMS = "SELECT home team,hg gf,ag ga,date FROM games UNION ALL SELECT away team,ag gf,hg ga,date FROM games";
    static final String COVERAGE = "SELECT league,season,count(*) matches,min(date) first,max(date) last FROM games GROUP BY league,season ORDER BY league,season";

    static JSONObject run(Knowledge k, int index) throws Exception {
        JSONObject mission = k.missions.getJSONObject(index);
        JSONObject report = new JSONObject().put("mission",mission.getString("id")).put("title",mission.getString("title")).put("created_utc",Instant.now().toString());
        String method, gap = "";
        Object result;
        switch(index+1) {
            case 1:
                method = "Inventory of completed football matches by league. Use the matchday collector for schedules.";
                result = k.rows(LEAGUES); break;
            case 2: case 11:
                method = "Identify covered sports and the number of scored matches.";
                gap = "The offline archive covers association football only.";
                result = k.summary(); break;
            case 3: case 6:
                method = "Check availability of comparable, timestamped quotes for the same event and market.";
                gap = "The mobile research view has no series of timestamped bookmaker quotes. Use the calculator for input prices.";
                result = JSONObject.NULL; break;
            case 4:
                method = "Rank historical teams by total wins across home and away matches. Exposure varies by club.";
                result = k.rows("SELECT team,count(*) played,sum(gf>ga) wins,sum(gf=ga) draws,sum(gf<ga) losses FROM ("+TEAMS+") GROUP BY team ORDER BY wins DESC,team LIMIT 12"); break;
            case 5:
                method = "Observed result counts and empirical outcome probabilities, pooled across competitions.";
                result = k.rows("SELECT count(*) n,round(avg(hg>ag),4) p_home,round(avg(hg=ag),4) p_draw,round(avg(hg<ag),4) p_away FROM games"); break;
            case 7:
                method = "Demonstration calculation for explicitly hypothetical decimal prices 2.00, 3.50, 4.00.";
                result = Market.calculate(new JSONObject("{\"market\":\"1X2\",\"prices\":{\"home\":\"2.00\",\"draw\":\"3.50\",\"away\":\"4.00\"}}")); break;
            case 8:
                method = "Distribution of combined full-time goals per match.";
                result = k.rows("SELECT hg+ag goals,count(*) matches FROM games GROUP BY hg+ag ORDER BY goals"); break;
            case 9:
                method = "Check suitability of offline evidence for live awareness.";
                gap = "Archived scores have no live clock. Use Online for the provider's current matchday observation.";
                result = k.summary(); break;
            case 10:
                method = "Count both-teams-scored and over-2.5-goal outcomes by season.";
                result = k.rows("SELECT season,count(*) n,round(avg(hg>0 AND ag>0),4) both_scored_rate,round(avg(hg+ag>=3),4) over_2_5_rate FROM games GROUP BY season ORDER BY season"); break;
            case 12:
                method = "Top 12 teams by points per match over each team's latest five archived matches. Ties order by name.";
                result = recentForm(k); break;
            case 13: case 17:
                method = "Binary home-win Brier scores on the latest season. Training uses matches dated strictly before the test season starts. Compare historical home-win frequency with a fixed one-third probability.";
                result = validation(k); break;
            case 14:
                method = "Coverage of competitions and seasons, with earliest and latest event dates.";
                result = k.rows(COVERAGE); break;
            case 15:
                method = "Inspect provenance of bundled public source documents. Unreachable endpoints require an explicit online check.";
                result = k.rows("SELECT id,url,collected_at FROM archive.sources ORDER BY id"); break;
            case 16:
                method = "Compare goals per match and home-win percentages by competition.";
                result = k.rows(LEAGUES); break;
            case 18:
                method = "Check whether event-linked news observations exist.";
                gap = "The archive contains no dated news corpus. A correlation cannot be measured.";
                result = JSONObject.NULL; break;
            case 19:
                method = "Daily local inventory and ten most recent archived scores; dates refer to played matches.";
                result = new JSONObject().put("coverage",k.summary()).put("recent",k.rows("SELECT date,home,away,hg,ag FROM games ORDER BY date DESC,league,home LIMIT 10")); break;
            default:
                method = "Summarize archive coverage, observed match outcomes and league comparisons.";
                result = new JSONObject().put("coverage",k.summary()).put("outcomes",k.rows(OUTCOMES)).put("leagues",k.rows(LEAGUES));
        }
        return report.put("method",method).put("result",result).put("information_gap",gap)
            .put("evidence","Open Sources for original URLs and collection dates. Local imports use source ID -1.")
            .put("scope",k.summary());
    }

    private static JSONArray recentForm(Knowledge k) throws Exception {
        // API 26 can ship SQLite without window functions.
        java.util.Map<String,int[]> clubs = new java.util.TreeMap<>();
        try (android.database.Cursor c=k.db.rawQuery("SELECT home,away,hg,ag FROM games ORDER BY date DESC,league,home,away",null)) {
            while(c.moveToNext()) for(int side=0;side<2;side++) {
                int[] stats=clubs.computeIfAbsent(c.getString(side), name -> new int[2]);
                if(stats[0]<5) {
                    int own=c.getInt(2+side), other=c.getInt(3-side);
                    stats[0]++; stats[1]+=own>other?3:own==other?1:0;
                }
            }
        }
        java.util.List<String> sorted=new java.util.ArrayList<>(clubs.keySet());
        sorted.removeIf(name -> clubs.get(name)[0]<5);
        sorted.sort((a,b)->Integer.compare(clubs.get(b)[1],clubs.get(a)[1]));
        JSONArray rows=new JSONArray();
        for(String name:sorted.subList(0,Math.min(12,sorted.size()))) rows.put(new JSONObject().put("team",name).put("games",5).put("points",clubs.get(name)[1]));
        return rows;
    }

    private static JSONObject validation(Knowledge k) throws Exception {
        JSONObject test = k.rows("SELECT season,min(date) start FROM games GROUP BY season ORDER BY max(date) DESC,season DESC LIMIT 1").getJSONObject(0);
        JSONObject train = k.rows("SELECT count(*) n,avg(hg>ag) p FROM games WHERE date<?", test.getString("start")).getJSONObject(0);
        if (train.getInt("n")==0) return new JSONObject().put("gap","No earlier dated training observations");
        String p = train.getString("p");
        return k.rows("SELECT count(*) test_matches,round(avg(((hg>ag)-CAST(? AS REAL))*((hg>ag)-CAST(? AS REAL))),6) trained_brier,round(avg(((hg>ag)-1.0/3)*((hg>ag)-1.0/3)),6) fixed_brier FROM games WHERE season=?", p,p,test.getString("season"))
            .getJSONObject(0).put("season",test.getString("season")).put("train_matches",train.getInt("n")).put("train_home_probability",train.getDouble("p")).put("training_before",test.getString("start"));
    }
}
