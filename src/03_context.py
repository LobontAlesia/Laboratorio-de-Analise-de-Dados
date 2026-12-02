"""30-minute aggregates, local time: Vodafone, Waze, EMEL, weather."""
from common import *
import pandas as pd, json
c = con()
G = 500
slot = lambda t: f"time_bucket(interval 30 minute, {t})"
out = lambda n: p(INT/n)
# Vodafone grid in local coordinates
g = pd.read_excel(RAW/'vodafone/CONJUNTO6 - VODAFONE_QUADRICULAS.xlsx')
g['x'] = (g.longitude-LON0)*KX; g['y'] = (g.latitude-LAT0)*KY
g[['grelha_id','freguesia','x','y']].rename(columns={'grelha_id':'grid'}).to_parquet(INT/'vod_grid.parquet')
for m in ('08','09','10','11'):
    c.execute(f"""copy (select grid,{slot(local('ts'))} slot,avg(c1)::float c1,avg(c5)::float c_in,avg(c6)::float c_out
       from '{out(f'vodafone_{m}.parquet')}' group by 1,2) to '{out(f'vod30_{m}.parquet')}' (format parquet,compression zstd)""")
# anomaly: ratio to the median of the same cell / day type / half-hour, computed on days without a match at Luz
c.execute(f"""create table v as select *, case when dayofweek(slot)=0 then 'D' when dayofweek(slot)=6 then 'S' else 'U' end dt,
     (hour(slot)*2+minute(slot)//30)::int hs from read_parquet('{p(INT)}/vod30_*.parquet')""")
c.execute(f"create table m as select date::date d from read_csv('{p(ROOT/'data/reference/matches.csv')}',header=true,all_varchar=true)")
c.execute(f"""copy (with b as (select grid,dt,hs,median(c1) base from v where slot::date not in (select d from m) group by 1,2,3)
  select v.grid,slot,c1,c_in,c_out,base,(c1+5)/(base+5) ratio from v join b using(grid,dt,hs)) to '{out('vodafone_30min.parquet')}' (format parquet,compression zstd)""")
c.execute("drop table v")
# crowd index at the stadium, 5 min (an index, not a head count)
c.execute(f"""copy (with s as (select grid from '{out('vod_grid.parquet')}' where sqrt(power(x-({(LUZ[1]-LON0)*KX}),2)+power(y-({(LUZ[0]-LAT0)*KY}),2))<300)
  select {local('ts')} tl,sum(c1) idx from read_parquet('{p(INT)}/vodafone_[01]*.parquet') where grid in (select grid from s) group by 1 order by 1) to '{out('luz5.parquet')}' (format parquet)""")
# Waze: levels 1-4 = congestion, 5 = blocked road; on 500 m cells
c.execute(f"""copy (with e as (select entity_id,{slot('tl')} slot,level,speed_ms,delay,unnest(xs) lo,unnest(ys) la from '{out('waze.parquet')}' where len(xs)=len(ys)),
  f as (select entity_id,slot,floor((lo-({LON0}))*{KX}/{G})::int cx,floor((la-{LAT0})*{KY}/{G})::int cy,
     max(case when level<5 then level end) lv, avg(case when level<5 then speed_ms end)*3.6 sp, max(case when level<5 then delay end) dl, max((level=5)::int) blk
     from e group by 1,2,3,4)
  select slot,cx,cy,count(lv) jams,coalesce(max(lv),0) jam_max,avg(sp) jam_kmh,coalesce(sum(dl),0) jam_delay,sum(blk) closures from f group by 1,2,3) to '{out('waze30.parquet')}' (format parquet,compression zstd)""")
c.execute(f"copy (select {slot('tl')} slot,count(distinct time_bucket(interval 2 minute,tl)) snaps,count(*) n, count(*) filter(level<5) n_jam from '{out('waze.parquet')}' group by 1) to '{out('waze_cov.parquet')}' (format parquet)")
# EMEL: de-duplicated periods, ms UTC -> local time
E = f"read_csv('{p(RAW)}/emel/*.csv',header=true,all_varchar=true)"
RX = r"-?9\.\d+,38\.\d+"
c.execute(f"""copy (with e as (select distinct entity_id,motivo,restricao_circulacao rc,morada,position,
     {local('epoch_ms(startperiodo::bigint)')} a,{local('epoch_ms(endperiodo::bigint)')} b from {E}),
  v as (select * exclude(position), unnest(regexp_extract_all(position,'{RX}')) s from e where b>='2024-08-01' and a<'2024-12-01' and b>a)
  select distinct entity_id,motivo,rc,morada,a,b,floor((split_part(s,',',1)::double-({LON0}))*{KX}/{G})::int cx,floor((split_part(s,',',2)::double-{LAT0})*{KY}/{G})::int cy from v) to '{out('emel.parquet')}' (format parquet)""")
w = pd.DataFrame(json.load(open(RAW/'weather/open_meteo_lisboa_utc.json'))['hourly'])
w['tl'] = pd.to_datetime(w.time, utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
w[['tl','temperature_2m','precipitation','wind_speed_10m']].rename(columns={'temperature_2m':'temp','precipitation':'rain','wind_speed_10m':'wind'}).to_parquet(INT/'weather.parquet')
for n in ('vodafone_30min','waze30','emel','weather','luz5','waze_cov'):
    print(n, c.execute(f"select count(*) from '{out(n+'.parquet')}'").fetchall()[0][0])
