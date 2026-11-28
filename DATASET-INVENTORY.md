# Scientific dataset inventory

| Archive | Coverage | Provenance |
|---|---:|---|
| Original league fixtures | 12,513, 144 canonical competition/club identities, 5 leagues, 7 seasons | 35 OpenFootball documents |
| Earlier league fixtures | 5,478, 2015–16 to 2017–18, same five leagues | 15 additional OpenFootball documents |
| Expanded league experiment | 17,991 across 10 league seasons, with 16,776 half-time scores | Same 50 documents |
| 2019 Women's World Cup | 52 matches, 609 selected regulation goal, dismissal and corner events, starting lineups and shot xG aggregates | StatsBomb match catalog and 52 event documents |
| Referees | 36 tournament matches with named officials; 11 officials qualify at minimum two assignments | Tournament catalog and corresponding event logs |
| Documented managerial appointments | 1 | Chelsea announcement |
| Documented rule changes | 1 | Two Premier League documents |

There are 18,043 distinct fixtures and 106 historical source documents across these cohorts. The three video-summary references are separate. The league archive contains no timestamped prices, closing references, live quote snapshots or weather observations. The browser displays the same source IDs and hashes as SQLite. Raw StatsBomb event order distinguishes first-half stoppage time from the second half. Penalty shoot-outs and extra time are excluded. Kick-off fields in tournament metadata retain local civil time.

The source probes in `data/strategy-provider-checks.json` recorded OpenLigaDB and ESPN responses. TheSportsDB returned 403 and the FiveThirtyEight forecast link returned a news page. Football-Data describes historical market and referee coverage and restricts automated collection. Users can normalize their own authorized observations through the documented import. [Football-Data source description](https://football-data.co.uk/data.php)
