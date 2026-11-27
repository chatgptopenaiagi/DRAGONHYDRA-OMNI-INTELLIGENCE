# Sports sources and coverage

Turn on connected mode to collect current observations. A saved report records the provider URL, collection clock, raw response hash and available event or publication times. An empty day or an inaccessible provider produces an information gap. A successful request establishes when a feed was read. Providers may update an event after the report is saved.

```sh
dragonhydra sources collect football
dragonhydra sources collect basketball
dragonhydra sources collect openliga
dragonhydra sources collect news
dragonhydra missions run Q01 --connected
dragonhydra missions run Q20 --connected
```

## Release observations

The following checks ran on 27 November 2026 between 13:43:28 and 13:43:32 UTC. Each GET used a seven-second socket timeout and a two-million-byte response ceiling. All eight responses returned HTTP 200. The JSON record includes request and completion times, response byte counts, provider HTTP dates, and SHA-256 digests. [Measured provider responses](data/provider-checks.json)

| Provider and scope | Measurement | Use in Community Edition |
| --- | --- | --- |
| ESPN Premier League scoreboard | One pregame event for 27 November, three for 28 November | Connected football collection and next-day Q01 fixtures. [27 November scoreboard](https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261127) |
| ESPN NBA scoreboard | Eleven pregame events on the provider's 27 November schedule | Connected basketball collection. The reported starts fell on 28 November in UTC. [NBA scoreboard](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261127) |
| OpenLigaDB Bundesliga | Nine scheduled matches with published UTC starts from 27 to 29 November | Community-maintained fixtures and status, accessible without an account. [OpenLigaDB](https://www.openligadb.de/) · [Bundesliga feed](https://api.openligadb.de/getmatchdata/bl1) |
| BBC Sport Football RSS | 74 items in the returned RSS feed | Connected news reports select up to 12 linked headlines. Publication times belong to the editorial feed. [BBC Sport feed](https://feeds.bbci.co.uk/sport/football/rss.xml) |
| TheSportsDB v1 demonstration | One Arsenal team from the provider's published free example | Developer reference. The free tier documents restricted methods, a shared demonstration credential, and 30 requests per minute. The v2 API and livescores require a paid tier. [TheSportsDB documentation](https://www.thesportsdb.com/documentation) |
| Premier League website | The public fixtures page returned HTML for 2026–27 | Official human-readable source for reviewing fixture details. [League fixtures](https://www.premierleague.com/en/matches) |
| OpenFootball historical archive | Re-fetched all 306 scored Bundesliga fixtures in the selected 2024–25 file | Immutable historical input for the bundled archive. [Source document](https://raw.githubusercontent.com/openfootball/football.json/e6744429ee395bc86f247348c6184bb08d4eb361/2024-25/de.1.json) |

The Python Q20 connected run at 13:43:57–59 UTC returned nine OpenLigaDB fixtures, one Premier League event, eleven NBA events and twelve BBC headlines. Q01 returned three next-day Premier League fixtures and nine Bundesliga fixtures. Q18 found zero literal team-name matches between its headlines and the Premier League event, and reported that gap. These are time-stamped observations from one host. Future counts depend on the requested day, feed availability and regional access.

## Evidence types

- **Historical results** use published full-time scores, a fixture date and a pinned archive digest. [SQLite coverage](SQLITE-DATABASE.md)
- **Current observations** record the provider state at collection. Schedules may change. A pregame state identifies a scheduled event, and the feed's real-world reporting delay is unknown.
- **News** carries editorial publication time and a source link. A literal name match links two texts and does not establish a causal relationship.
- **Statistical estimates** describe their input observations and model or formula. An estimated probability and a bookmaker quote are different measurements.
- **AI interpretation** is identified separately when a user selects an endpoint. Reports can be reproduced from their deterministic inputs without an AI credential.
