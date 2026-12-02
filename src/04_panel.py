"""Final table: route x direction x 500 m segment x 30 min, plus complete trips.
A segment is identified by (shape, bin): if the route changes between timetables, the mean (x,y) shows the shift."""
from common import *
c = con(); o = lambda n: p(INT/n)
lx, ly = (LUZ[1]-LON0)*KX, (LUZ[0]-LAT0)*KY
c.execute(f"""create table core as select day,route,did,rtype,bin,time_bucket(interval 30 minute,tl) slot,
   sum(dd) dist_m,sum(dt) time_s,count(*) n_links,count(distinct trip_id) n_trips,avg(x) x,avg(y) y
   from read_parquet('{p(INT)}/links_*.parquet') where day>='2024-08-01' group by all having sum(dt)>=60""")
# each segment gets one Vodafone cell per (route, direction, bin) and month, so route changes are followed
c.execute("create table seg as select route,did,bin,month(day) mo,median(x) sx,median(y) sy from core group by 1,2,3,4")
c.execute(f"""create table segg as select s.route,s.did,s.bin,s.mo,arg_min(g.grid,power(s.sx-g.x,2)+power(s.sy-g.y,2)) grid
   from seg s join '{o('vod_grid.parquet')}' g on abs(s.sx-g.x)<400 and abs(s.sy-g.y)<400 group by 1,2,3,4""")
# network GPS coverage relative to the median of the same day type and period (Aug / Sep-Nov)
c.execute("""create table cov as with a as (select slot,sum(time_s) ts,case when slot::date in ('2024-08-15','2024-10-05','2024-11-01') or dayofweek(slot)=0 then 'D' when dayofweek(slot)=6 then 'S' else 'U' end dt,
     (month(slot)=8)::int au,(hour(slot)*2+minute(slot)//30)::int hs from core group by 1),
   b as (select dt,hs,au,median(ts) med from a group by 1,2,3) select slot,ts/med gps_cov from a join b using(dt,hs,au)""")
c.execute(f"""create table emel30 as select c.slot,c.cx,c.cy,count(distinct e.entity_id) emel_all,
   count(distinct e.entity_id) filter(motivo in('EVENTO','CONCENTRAÇÃO','MANIFESTAÇÃO','PROCISSÃO')) emel_event,
   count(distinct e.entity_id) filter(rc in('Corte total','Cortes temporários','Corte num sentido')) emel_cut
   from (select distinct slot,floor(x/500)::int cx,floor(y/500)::int cy from core) c join '{o('emel.parquet')}' e
   on c.cx=e.cx and c.cy=e.cy and e.a<c.slot+interval 30 minute and e.b>c.slot group by 1,2,3""")
c.execute(f"""create table ev as select date::date d,(date||' '||kickoff)::timestamp ko,try_cast(attendance as int) att
   from read_csv('{p(ROOT/'data/reference/matches.csv')}',header=true,all_varchar=true)""")
c.execute(f"""create table per as select day,arg_max(v,n) period from (select day,split_part(trip_id,'_',2) v,count(*) n from read_parquet('{p(INT)}/links_*.parquet') group by 1,2) group by 1""")
c.execute(f"""copy (select k.*, (k.route like '%E') is_tram, k.dist_m/k.time_s*3.6 kmh, sqrt(power(k.x-({lx}),2)+power(k.y-({ly}),2)) dist_luz,
   hour(k.slot)+minute(k.slot)/60.0 hod, dayofweek(k.slot) dow, (k.day in ('2024-08-15','2024-10-05','2024-11-01'))::int holiday,
   ev.d is not null is_match, ev.att match_att, date_diff('minute',ev.ko,k.slot) min_to_ko,
   cov.gps_cov, v.c1 vod_c1, v.ratio vod_ratio, l.idx luz_idx,
   case when wc.snaps>=3 then coalesce(w.jams,0) end wz_jams, case when wc.snaps>=3 then coalesce(w.jam_max,0) end wz_max, w.jam_kmh wz_kmh,
   case when wc.snaps>=3 then coalesce(w.jam_delay,0) end wz_delay, case when wc.snaps>=3 then coalesce(w.closures,0) end wz_closures,
   coalesce(e.emel_all,0) emel_all,coalesce(e.emel_event,0) emel_event,coalesce(e.emel_cut,0) emel_cut, wt.temp,wt.rain,wt.wind, per.period
  from core k left join ev on ev.d=k.day left join cov using(slot) left join per on per.day=k.day
  left join segg s on s.route=k.route and s.did=k.did and s.bin=k.bin and s.mo=month(k.day)
  left join '{o('vodafone_30min.parquet')}' v on v.grid=s.grid and v.slot=k.slot
  left join (select time_bucket(interval 30 minute,tl) slot,avg(idx) idx from '{o('luz5.parquet')}' group by 1) l on l.slot=k.slot
  left join '{o('waze_cov.parquet')}' wc on wc.slot=k.slot
  left join '{o('waze30.parquet')}' w on w.slot=k.slot and w.cx=floor(k.x/500)::int and w.cy=floor(k.y/500)::int
  left join emel30 e on e.slot=k.slot and e.cx=floor(k.x/500)::int and e.cy=floor(k.y/500)::int
  left join (select tl,any_value(temp) temp,any_value(rain) rain,any_value(wind) wind from '{o('weather.parquet')}' group by 1) wt on wt.tl=date_trunc('hour',k.slot)
  ) to '{p(PRO/'panel.parquet')}' (format parquet,compression zstd)""")
c.execute(f"copy (select * from read_parquet('{p(INT)}/trips_*.parquet') where ok and day>='2024-08-01') to '{p(PRO/'trips.parquet')}' (format parquet,compression zstd)")
P = f"'{p(PRO/'panel.parquet')}'"
print(c.execute(f"""select count(*) n,count(distinct day) days,count(distinct route) routes,avg((vod_c1 is null)::int) vod_null,avg((wz_jams is null)::int) wz_null,
  avg((temp is null)::int) w_null,avg((emel_all>0)::int) emel,avg((emel_event>0)::int) emel_ev,avg((emel_cut>0)::int) emel_cut,avg((gps_cov<.7)::int) gps_low,
  quantile_cont(kmh,[.01,.5,.99])::varchar q,avg((period is null)::int) per_null from {P}""").df().T.to_string())
print('duplicate keys', c.execute(f"select (select count(*) from {P}) - (select count(*) from (select distinct route,did,rtype,bin,slot,day from {P}))").fetchall())
