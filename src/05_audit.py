"""Quality audit of the prepared data. Writes outputs/qa_*.csv"""
from common import *
import pandas as pd
c = con(); P = f"'{p(PRO/'panel.parquet')}'"; pd.set_option('display.width', 250)
def rep(name, q):
    d = c.execute(q).df(); d.to_csv(OUT/f'qa_{name}.csv', index=False); print('##', name); print(d.to_string(), '\n', flush=True)
rep('emel_motive', f"select motivo,count(distinct entity_id) n from '{p(INT/'emel.parquet')}' where motivo in ('EVENTO','CONCENTRAÇÃO','MANIFESTAÇÃO','PROCISSÃO') group by 1")
# time zone: Waze peak by local hour, summer vs winter
rep('waze_ora', f"""select hour(tl) h,count(distinct case when month(tl)=9 then entity_id||ts::date end)/21.0 sept,count(distinct case when month(tl)=11 then entity_id||ts::date end)/21.0 nov
  from '{p(INT/'waze.parquet')}' where level<5 and dayofweek(tl) between 1 and 5 and (month(tl)=9 or month(tl)=11) group by 1 order by 1""")
rep('emel_ora', f"select hour(a) h,count(distinct entity_id) filter(month(a) between 8 and 9) vara,count(distinct entity_id) filter(month(a)=11) iarna from '{p(INT/'emel.parquet')}' group by 1 order by 1")
rep('zile_gps', f"select day,dayname(day) zi,sum(time_s)/3600 ore_veh,count(distinct slot) sloturi,avg((gps_cov<.7)::int) pct_slot_slab from {P} group by 1,2 having avg((gps_cov<.7)::int)>.05 or count(distinct slot)<40 order by 1")
rep('null_vod', f"select month(day) m,avg((vod_c1 is null)::int) null_vod, avg((wz_jams is null)::int) null_wz from {P} group by 1 order by 1")
# diversions: points around the stadium (<1.2 km) that do NOT match the route, match vs control
rep('deviere_luz', f"""with a as (select tl,veh,trip_id,ts from read_parquet('{p(INT)}/carris_*.parquet') where sqrt(power((lat-{LUZ[0]})*{KY},2)+power((lon-({LUZ[1]}))*{KX},2))<1200
    and sday in ('2024-09-25','2024-10-02','2024-10-09','2024-11-03','2024-11-10','2024-11-17','2024-11-16','2024-11-23','2024-11-30') and hour(tl) between 17 and 23),
  l as (select tl,veh,trip_id from read_parquet('{p(INT)}/links_*.parquet') where day in ('2024-09-25','2024-10-02','2024-10-09','2024-11-03','2024-11-10','2024-11-17','2024-11-16','2024-11-23','2024-11-30'))
  select a.tl::date zi,count(*) puncte,avg((l.tl is not null)::int) potrivite_miscare from a left join l using(tl,veh,trip_id) group by 1 order by 1""")
# response to the match on corrected speed: 1.5 km, hours from kick-off, control = same weekdays, aggregated as sum(dist)/sum(time)
rep('raspuns_meci', f"""with m as (select date::date d,(date||' '||kickoff)::timestamp ko,opponent,control_before::date cb,control_after::date ca from read_csv('{p(ROOT/'data/reference/matches.csv')}',header=true,all_varchar=true)),
  x as (select m.d,opponent,case when k.day=m.d then 'meci' else 'control' end tip,floor(date_diff('minute',ko+(k.day-m.d)*interval 1 day,k.slot)/60.0)::int h,sum(dist_m)/sum(time_s)*3.6 v
    from m join {P} k on k.day in (m.d,m.cb,m.ca) where dist_luz<1500 and not is_tram group by all)
  pivot (select d,opponent,h,100*(max(v) filter(tip='meci')/max(v) filter(tip='control')-1) pct from x where h between -5 and 3 group by all) on h in (-5,-4,-3,-2,-1,0,1,2,3) using round(any_value(pct),0) group by d,opponent order by d""")
rep('viteza_luna', f"select month(day) m,case when dow in (0,6) then 'WE' else 'U' end zi,sum(dist_m)/sum(time_s)*3.6 kmh from {P} where not is_tram group by 1,2 order by 2,1")
rep('linii_luz', f"""select route,count(distinct (did,bin)) tronsoane,round(sum(n_trips)/count(distinct day)) trips_bin_zi,min(dist_luz) dmin,avg((is_match)::int) from {P} where dist_luz<1000 and not is_tram and day between '2024-09-16' and '2024-11-30' group by 1 order by 3 desc limit 14""")
rep('tipuri', f"select is_tram,count(distinct route) linii,sum(dist_m)/sum(time_s)*3.6 kmh from {P} group by 1")
