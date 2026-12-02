# Impact of events on the commercial speed of Carris buses (LxDataLab 04_23)

## Running
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python src/01_ingest.py      # CSV -> Parquet, de-duplication, UTC -> local time
    .venv\Scripts\python src/02_mapmatch.py    # GPS projected on the GTFS route, trips, links
    .venv\Scripts\python src/03_context.py     # Vodafone, Waze, EMEL, weather at 30 min
    .venv\Scripts\python src/04_panel.py       # final analytical table
    .venv\Scripts\python src/05_audit.py       # quality checks -> outputs/qa_*.csv
`01_ingest.py --force` rebuilds existing Parquet files.

## Definitions
- **Commercial speed** = sum of distance along the route / sum of time, stops included, excluding the first and last 150 m (terminal layover). Aggregation always uses sums (dist_m, time_s), never the mean of speeds.
- **Match**: point within 60 m of the route, inside the window of the reported stop; 10-240 s between points; at most 80 km/h.
- **Complete trip** (trips.parquet): 80-105% route coverage, no gap above 10 min, 3-60 km/h.
- **Operating day** starts at 03:00.

## data/processed/panel.parquet: route x direction x 500 m segment x 30 min
| Column | Meaning |
|---|---|
| day, slot, route, did, bin, is_tram | day, local time slot, route, direction, 500 m segment along the route, tram |
| dist_m, time_s, kmh, n_links, n_trips | speed and sample size |
| x, y, dist_luz | metres from the origin (38.74, -9.15); distance to the stadium |
| is_match, match_att, min_to_ko | match day at Luz, attendance (where a source exists), minutes from kick-off |
| vod_c1, vod_ratio, luz_idx | devices in the cell, ratio to normal, stadium index (not a head count) |
| wz_* | Waze: congestion levels 1-4; wz_closures = level 5. NULL = no data (3-31 Oct) |
| emel_all, emel_event, emel_cut | active restrictions in the 500 m cell |
| temp, rain, wind, holiday, dow, hod, gps_cov, period | weather, calendar, GPS coverage, timetable version |

## Known limitations
- Waze is missing 3-31 Oct; Vodafone is missing 1-13 Aug (12 Aug partial).
- GPS gaps on 12 Sep, 18 Sep, 3 Oct, 5 Oct, 15 Oct, 5 Nov, 6 Nov (use gps_cov).
- Diverted buses fall outside the route matching; on 2 Oct the share near the stadium drops slightly, so the effect may be underestimated.
- EMEL: a period is treated as continuously active from start to end.
- Segments can move when a route changes between timetables; compare within the same `period` or by x, y.
- Speed in August differs from the other months; compare only with nearby days.
- **EMEL stops on 17 Oct 2024** (last creation_date): after this date emel_* = 0 does not mean there were no restrictions. This affects Web Summit and the matches from 23 Oct onwards.

## Analysis
    .venv\Scripts\python src/06_causal_matches.py        # (a) matches -> outputs/a_*.csv
    .venv\Scripts\python src/07_long_events.py           # (b) long events -> outputs/b_*.csv
    .venv\Scripts\python src/08_models.py                # predictive models -> outputs/c_*.csv (~70 min)
    .venv\Scripts\python src/09_figures.py               # report figures
    .venv\Scripts\python src/11_trip_level_benchmark.py  # trip-level benchmark
    .venv\Scripts\python src/12_eda_figures.py           # exploratory figures and tables

- No other EMEL export exists: the period after 17 Oct relies on Waze (November) and Vodafone.
- Control days exclude match days at Luz, days with a crowd at Alvalade (detected from Vodafone) and public holidays.
- 23 Nov: the 4-8 km control zone is also slower (~25% at arrival), so the arrival DiD effect (+9%) is not credible; with a 2-4 km control zone all 12 matches are negative.
- With 7-16 placebo days per match, no single match can reach p below ~0.06; the relevant test is the joint one.
- Models, test T2 (leave-one-match-out, +-3 days removed): training includes later matches, so it measures generalisation to a new match, not a strictly temporal forecast; T1 (train up to 31 Oct, test November) is the temporal test. Weather is observed.
- Vodafone/Waze (set C) do not improve on set B (match calendar only) in T2; in T1, C is better on the 255 match rows.

## Dashboard
    .venv\Scripts\python src/10_dashboard_data.py   # writes dashboard/index.html (opens directly in a browser)
