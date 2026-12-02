"""Raw -> Parquet. Times stay in UTC (ts) and local time (tl) is added."""
from common import *
c = con()
import sys
def run(name, sql):
    if (INT/name).exists() and '--force' not in sys.argv: return
    c.execute(f"copy ({sql}) to '{p(INT/name)}' (format parquet, compression zstd)")
    print(name, c.execute(f"select count(*) from '{p(INT/name)}'").fetchall()[0][0], flush=True)

# --- Carris: duplicates (same vehicle+time+trip, different 'direction'/'status') are removed
for m, d in [('08','ago'),('09','set'),('10','out'),('11','nov')]:
    run(f'carris_{m}.parquet', f"""
      select *, {local('ts')} tl, ({local('ts')} - interval 3 hour)::date sday from (
        select last_updated::timestamp ts, entity_id veh, trip_id, any_value(route_number) route,
               any_value(direction_id)::int did, any_value(try_cast(current_stop_sequence as int)) seq,
               any_value(longitude::double) lon, any_value(latitude::double) lat
        from read_csv('{p(RAW)}/carris/carris_{d}2024/*.csv',delim=';',header=true,all_varchar=true)
        group by 1,2,3)
      where lat between 38.6 and 38.9 and lon between -9.35 and -9.0""")

# --- Waze: geometry -> centre and end points; corrupted lines (Oct) are skipped
run('waze.parquet', rf"""
  select ts, {local('ts')} tl, entity_id, level, speed_ms, delay, length, street,
         list_transform(regexp_extract_all(position,'\[(-?9\.\d+),38\.\d+\]',1), lambda x: x::double) xs,
         list_transform(regexp_extract_all(position,'\[-?9\.\d+,(38\.\d+)\]',1), lambda x: x::double) ys
  from (select try_cast(entity_ts as timestamp) ts, entity_id, try_cast(level as int) level, try_cast(speed as double) speed_ms,
         try_cast(delay as int) delay, try_cast(length as int) length, street, position
        from read_csv({[p(RAW/f'waze/waze_{m}_2024.csv') for m in ('08','09','10','11')]},
             header=true,all_varchar=true,ignore_errors=true,delim=',',quote='"',escape='"'))
  where ts is not null and (ts < '2024-10-03' or ts >= '2024-11-01')""")

# --- Vodafone: only cells in the reference grid (9999x = aggregates)
for m in ('08','09','10','11'):
    run(f'vodafone_{m}.parquet', f"""
      select grid_id::int grid, left(replace(date,'T',' '),19)::timestamp ts, c1::float c1, c2::float c2, c5::float c5, c6::float c6
      from read_csv('{p(RAW)}/vodafone/{m}_2024.csv',header=true,all_varchar=true) where grid_id::bigint<=3743""")
