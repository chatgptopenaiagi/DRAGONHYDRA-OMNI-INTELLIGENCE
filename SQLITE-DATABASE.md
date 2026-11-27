# Portable football archive

Open `sports.sqlite3` with a SQLite client, or use the results explorer in the playground. The archive contains **12,513 scored men's football league matches** between 10 August 2018 and 25 May 2025. The scores cover 144 clubs in five leagues over seven seasons, from 2018–19 through 2024–25.

| League | Scored matches | Home wins | Draws | Away wins | Goals |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bundesliga | 2,142 | 930 | 528 | 684 | 6,752 |
| La Liga | 2,650 | 1,179 | 725 | 746 | 6,757 |
| Ligue 1 | 2,411 | 1,028 | 612 | 771 | 6,596 |
| Premier League | 2,660 | 1,174 | 596 | 890 | 7,646 |
| Serie A | 2,650 | 1,097 | 707 | 846 | 7,333 |
| **Total** | **12,513** | **5,408** | **3,168** | **3,937** | **35,084** |

## Evidence and coverage

The selected OpenFootball snapshot contains 35 league-season files. Each match links to its source document, retrieval time in UTC and SHA-256 digest. The collection took place on 27 November 2026. A fixture's `date` is its published match date. The archive ends in May 2025, so use connected providers for later events. OpenFootball distributes these data under CC0. [Source revision](https://github.com/openfootball/football.json/tree/e6744429ee395bc86f247348c6184bb08d4eb361) · [Dataset manifest](data/sources.json)

Of 12,634 input fixtures, 121 lack a published full-time score. They comprise 101 fixtures from Ligue 1 in 2019–20 and ten each from La Liga and Serie A in 2024–25. Seasonal totals and outcome frequencies cover the scored rows only. The selected sources supply fixture results. They carry no time series of historical bookmaker quotes.

The source files use 184 team labels. A league-specific map resolves 40 variants, including `Manchester United FC` and `Manchester United`. Each of the 35 league-season partitions retains its original club count after normalization. Every match also carries its two original labels in the evidence table. [Team aliases](data/team-aliases.json)

## Schema

| Table or view | Contents |
| --- | --- |
| `matches` | Match ID, date, league, season, home and away club, full-time home goals (`hg`), away goals (`ag`), source ID |
| `sources` | Release-local source ID, pinned URL, raw byte digest, collection clock, league, season, input and scored row counts |
| `match_names` | Match ID and both names exactly as supplied by the source |
| `leagues` | League name, country and sport |
| `teams` | View of distinct club names by league |
| `seasons` | View of per-league scored match counts, date ranges, home and away goal totals |

Match IDs identify rows in this release. For future comparisons, use the fixture identity `(league, season, date, home, away)`. Exact duplicate scored rows collapse under that identity. A conflicting score stops the build. The selected release has zero duplicate scored rows and zero foreign-key violations.

## Example queries

Find the latest five archived Manchester United matches and their evidence.

```sql
SELECT m.date, m.home, m.hg, m.ag, m.away, s.url, s.sha256
FROM matches AS m JOIN sources AS s ON s.id = m.source_id
WHERE m.home = 'Manchester United' OR m.away = 'Manchester United'
ORDER BY m.date DESC, m.id DESC LIMIT 5;
```

Compare goals per scored match. The denominator is the number of scored matches in each league.

```sql
SELECT league, COUNT(*) AS scored_matches, ROUND(AVG(hg + ag), 3) AS goals_per_match
FROM matches GROUP BY league ORDER BY goals_per_match DESC;
```

The 2018–19 through 2024–25 archive contains 266 matches for Manchester United. On 10 August 2018, the club recorded a 2–1 home win over Leicester City. [Source match file](https://raw.githubusercontent.com/openfootball/football.json/e6744429ee395bc86f247348c6184bb08d4eb361/2018-19/en.1.json)

## Rebuild and verification

From the public source root, use Python 3.11 or later. The first command downloads only the manifest's selected documents. A supplied source cache enables an offline rebuild after the first download.

```sh
python tools/build_knowledge.py --cache ./build/knowledge-cache --output-root ./build/rebuilt
python tools/build_knowledge.py --verify-only --output-root ./build/rebuilt
```

The builder checks input length, digest, fixture dates, full-time scores, club identities, and per-source counts before replacing the outputs. The offline verifier reads the database in read-only mode, checks SQLite integrity and foreign keys, reconciles all 12,513 browser rows and all 35 evidence records, and times an indexed team lookup.

Windows verification covered SQLite 3.38.4 and 3.45.3. The indexed latest-20-fixtures query for 1. FC Heidenheim 1846 took a median **0.102 ms** across 100 warm executions with SQLite 3.38.4. The query planner selected both team/date indexes. An independent rebuild to a path containing a space and an accented character produced identical SHA-256 digests for both outputs. Node also loaded the downloadable browser archive as a plain script.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `dragonhydra/assets/sports.sqlite3` | 3,715,072 | `d7c4e64575df752d8daefbbfecc9e446654b5b77da3b9fcc544dfdcc9b948232` |
| `docs/playground/data.js` | 965,062 | `bae5a38dac915dadc44ad004df3445aa0b2868517f008564124014dbd12a8653` |
