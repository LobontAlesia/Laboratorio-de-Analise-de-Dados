"""Exploratory figures and tables for the report -> outputs/fig/e*.png, outputs/eda_*.csv"""
import warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as md
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm, LogNorm
F = OUT/'fig'; F.mkdir(exist_ok=True); c = con(); P = f"'{p(PRO/'panel.parquet')}'"
BL, OR, INK, MUT, GR = '#2a78d6', '#eb6834', '#1f1f1e', '#6b6a66', '#c9c8c2'
SEQ = LinearSegmentedColormap.from_list('s', ['#eef4fc', '#86b6ef', BL, '#0d366b'])
plt.rcParams.update({'font.family':'Segoe UI','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':GR,'axes.labelcolor':MUT,'xtick.color':MUT,'ytick.color':MUT,'text.color':INK,
  'axes.grid':True,'grid.color':'#ecebe6','grid.linewidth':.8,'axes.axisbelow':True,'figure.dpi':160,'legend.frameon':False})
def save(n): plt.tight_layout(); plt.savefig(F/f'{n}.png', bbox_inches='tight'); plt.close()
def q(s): return c.execute(s).df()
I = lambda n: f"'{p(INT/n)}'"
M = pd.read_csv(ROOT/'data/reference/matches.csv', parse_dates=['date'])
A = 1/np.cos(np.radians(38.74))
def mapax(ax, la=(38.69, 38.80), lo=(-9.235, -9.085)): ax.set_xlim(*lo); ax.set_ylim(*la); ax.set_aspect(A); ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude')
# e1 pipeline
fig, ax = plt.subplots(figsize=(8.4, 3.5)); ax.axis('off'); ax.set_xlim(0, 10); ax.set_ylim(0, 4.6)
src = ['Carris GPS', 'GTFS', 'Vodafone', 'Waze', 'EMEL', 'Weather']
def box(x, y, w, h, t, col='#ffffff', ec=GR): ax.add_patch(plt.Rectangle((x, y), w, h, fc=col, ec=ec, lw=1.2)); ax.text(x+w/2, y+h/2, t, ha='center', va='center', fontsize=8.6)
def arr(x1, y1, x2, y2): ax.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='->', color=MUT, lw=1))
for i, s in enumerate(src): box(0, 3.9-i*.75, 1.5, .55, s, '#eef4fc'); arr(1.5, 4.17-i*.75, 2.1, 2.3)
box(2.1, 1.7, 1.7, 1.2, 'Ingestion\nParquet, duplicates,\nUTC to local time'); arr(3.8, 2.3, 4.2, 3.3); arr(3.8, 2.3, 4.2, 1.2)
box(4.2, 2.8, 1.8, 1.1, 'Route matching\nGPS to GTFS,\nlinks and trips'); box(4.2, .7, 1.8, 1.1, 'Context\n30-minute cells,\n500 m squares'); arr(6, 3.3, 6.4, 2.3); arr(6, 1.2, 6.4, 2.3)
box(6.4, 1.7, 1.5, 1.2, 'Analytical table\n10.9 M rows', '#fdeee7', OR)
for i, s in enumerate(['Quality audit', 'Causal effect', 'Prediction', 'Dashboard']): box(8.5, 3.7-i*1.05, 1.5, .7, s); arr(7.9, 2.3, 8.5, 4.05-i*1.05)
save('e1_pipeline')
# e2 raw vs clean
raw = q(f"""select longitude::double lon,latitude::double lat from read_csv('{p(RAW)}/carris/carris_nov2024/*.csv',delim=';',header=true,all_varchar=true) where left(last_updated,10)='2024-11-12'""")
mat = q(f"select -9.15+x/{KX} lon,38.74+y/{KY} lat from {I('links_11.parquet')} where day='2024-11-12'")
out = ~(raw.lat.between(38.6, 38.9) & raw.lon.between(-9.35, -9.0)); print('outliers sample', out.sum())
fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.9), sharey=True)
for ax, d, t in zip(axs, (raw, mat), ('Raw positions, 12 November', 'Matched links, 12 November')): ax.plot(d.lon, d.lat, '.', color=BL, ms=.8, alpha=.12, mew=0); mapax(ax, (38.69, 38.81), (-9.25, -9.08)); ax.set_title(t, fontsize=10, loc='left')
axs[1].set_ylabel(''); save('e2_gps_maps')
# e3 one matched trip
t = q(f"""select trip_id,count(*) n from {I('links_11.parquet')} where route='767' and day='2024-11-12' group by 1 having count(*)>25 order by 1 limit 1""").trip_id[0]
g = q(f"select tl,lon,lat,seq from {I('carris_11.parquet')} where trip_id='{t}' and sday='2024-11-12' order by tl")
sid = q(f"select shape_id from {I('gtfs_trips.parquet')} where trip_id='{t}'").shape_id[0]
sh = q(f"select shape_pt_lat::double la,shape_pt_lon::double lo from read_csv('{p(RAW/'gtfs/gtfs_2024-10-31/shapes.txt')}',header=true,all_varchar=true) where shape_id='{sid}' order by shape_pt_sequence::int")
fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.5), gridspec_kw={'width_ratios': [1.3, 1]}); ax = axs[0]
ax.plot(sh.lo, sh.la, color=GR, lw=3, label='GTFS route'); ax.plot(g.lon, g.lat, 'o', color=OR, ms=3.5, label='GPS positions'); ax.set_aspect(A); ax.legend(loc='best'); ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude'); ax.tick_params(labelsize=8); ax.locator_params(axis='x', nbins=4)
l = q(f"select tl,dd,dt from {I('links_11.parquet')} where trip_id='{t}' and day='2024-11-12' order by tl"); ax = axs[1]; ax.plot(l.tl, l.dd.cumsum()/1000, color=BL, lw=2); ax.xaxis.set_major_formatter(md.DateFormatter('%H:%M')); ax.locator_params(axis='y', nbins=6); ax.set_ylabel('Distance along route (km)'); ax.set_xlabel('Local time'); ax.xaxis.set_major_locator(md.MinuteLocator(interval=15)); save('e3_trip')
# e4 daily points and sampling interval
d = q(f"select sday d,count(*) n from read_parquet('{p(INT)}/carris_*.parquet') where sday>='2024-08-01' group by 1 order by 1"); d['d'] = pd.to_datetime(d.d); we = d.d.dt.day_of_week >= 5
iv = q(f"""select floor(dt/5)*5 b,count(*) n from read_parquet('{p(INT)}/links_11.parquet') where dt<=180 group by 1 order by 1""")
fig, axs = plt.subplots(1, 2, figsize=(8.6, 2.8), gridspec_kw={'width_ratios': [1.7, 1]}); axs[0].bar(d.d[~we], d.n[~we]/1e3, color=BL, width=.85, label='Monday to Friday'); axs[0].bar(d.d[we], d.n[we]/1e3, color=GR, width=.85, label='Weekend'); axs[0].set_ylabel('Positions (thousands)'); axs[0].xaxis.set_major_formatter(md.DateFormatter('%b')); axs[0].xaxis.set_major_locator(md.MonthLocator()); axs[0].legend(ncol=2, loc='upper center', bbox_to_anchor=(.5, 1.2), fontsize=9)
axs[1].bar(iv.b+2.5, iv.n/iv.n.sum()*100, width=4.4, color=BL); axs[1].set_xlabel('Seconds between points'); axs[1].set_ylabel('% of links, November'); save('e4_daily')
# e5 trip speed distribution
d = q(f"select kmh,case when dayofweek(day) in (0,6) then 'WE' else 'U' end z,hour(t0) h from '{p(PRO/'trips.parquet')}' where route not like '%E'"); fig, axs = plt.subplots(1, 2, figsize=(8.6, 2.9)); b = np.arange(3, 45, 1)
for z, col, lb in (('U', BL, 'Working days'), ('WE', OR, 'Weekend')): axs[0].hist(d.kmh[d.z == z], b, density=True, histtype='step', lw=2, color=col, label=lb)
axs[0].legend(); axs[0].set_xlabel('Trip commercial speed (km/h)'); axs[0].set_ylabel('Density')
h = d[(d.z == 'U') & d.h.between(5, 23)].groupby('h').kmh.quantile([.1, .5, .9]).unstack(); axs[1].fill_between(h.index, h[.1], h[.9], color=GR, alpha=.5, lw=0, label='10th to 90th percentile'); axs[1].plot(h.index, h[.5], color=BL, lw=2, label='Median'); axs[1].legend(); axs[1].set_xlabel('Departure hour, working days'); axs[1].set_ylabel('km/h'); axs[1].set_ylim(0); save('e5_trips')
# e6 daily speed
d = q(f"select day d,sum(dist_m)/sum(time_s)*3.6 v from {P} where not is_tram and day not in ('2024-09-18') group by 1 order by 1"); d['d'] = pd.to_datetime(d.d); w = d.d.dt.day_of_week; fig, ax = plt.subplots(figsize=(8.4, 2.8))
hol = d.d.isin(pd.to_datetime(['2024-08-15','2024-10-05','2024-11-01'])); ax.plot(d.d, d.v, color=GR, lw=1); ax.plot(d.d[(w < 5) & ~hol], d.v[(w < 5) & ~hol], 'o', color=BL, ms=4, label='Working day'); ax.plot(d.d[(w >= 5) | hol], d.v[(w >= 5) | hol], 's', color=OR, ms=4, label='Weekend or holiday'); ax.legend(ncol=2, loc='upper right'); ax.set_ylabel('Network speed (km/h)'); ax.xaxis.set_major_formatter(md.DateFormatter('%b')); ax.xaxis.set_major_locator(md.MonthLocator()); ax.set_ylim(12.5, 20.5); d.to_csv(OUT/'eda_daily.csv', index=False); save('e6_daily_speed')
# e7 EMEL
E = f"read_csv('{p(RAW)}/emel/*.csv',header=true,all_varchar=true)"
mo = q(f"select motivo,count(distinct entity_id) n from {E} group by 1 order by 2 desc limit 10").iloc[::-1]; rc = q(f"select restricao_circulacao r,count(distinct entity_id) n from {E} group by 1 order by 2 desc").iloc[::-1]
TR = {'OBRA - FAIXA DE RODAGEM':'Works, carriageway','CARGAS E DESCARGAS/OBRAS':'Loading / works','BETONAGENS/CARGAS DESCARGAS':'Concreting / loading','CARGAS E DESCARGAS':'Loading','RESERVA DE ESTACIONAMENTO':'Parking reservation','FILMAGENS':'Filming','EVENTO':'Event','MUDANÇAS':'House moving','LIGAÇÃO DE RAMAL - PASSEIO E ESTACION.':'Utility connection, pavement','OBRA - PASSEIO E ESTACION.':'Works, pavement','CONCENTRAÇÃO':'Gathering','AUTOGRUA':'Mobile crane','PLANTAÇÃO / PODA DE ÁRVORES':'Tree work'}
TR2 = {'Estreitamento de via':'Lane narrowing','Estacionamento':'Parking','Cortes temporários':'Temporary cuts','Passeio':'Pavement','Corte total':'Full closure','Mantém perfil de via':'Road profile kept','Corte num sentido':'One-way closure'}
cm = q(f"select left(creation_date,7) m,count(distinct entity_id) n from {E} where creation_date>='2024-01' group by 1 order by 1")
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.2)); axs[0].barh([TR.get(x, x.title()) for x in mo.motivo], mo.n, color=BL); axs[0].set_title('Reason (top 10)', fontsize=10, loc='left'); axs[1].barh([TR2.get(x, x) for x in rc.r], rc.n, color=BL); axs[1].set_title('Type of restriction', fontsize=10, loc='left')
axs[2].bar([x[5:] for x in cm.m], cm.n, color=[OR if x == '2024-10' else BL for x in cm.m]); axs[2].set_title('Created per month, 2024', fontsize=10, loc='left')
for a in axs[:2]: a.grid(axis='y', visible=False)
axs[2].grid(axis='x', visible=False); save('e7_emel'); cm.to_csv(OUT/'eda_emel_months.csv', index=False); mo.to_csv(OUT/'eda_emel_motivo.csv', index=False)
# e8 EMEL + waze maps
em = q(f"select cx,cy,count(distinct entity_id) n from {I('emel.parquet')} group by 1,2"); wz = q(f"select cx,cy,sum(jams) n from {I('waze30.parquet')} where jams>0 group by 1,2")
fig, axs = plt.subplots(1, 2, figsize=(8.8, 3.7), sharey=True)
for ax, d, t in ((axs[0], em, 'EMEL restrictions active since 1 August'), (axs[1], wz, 'Waze jams, levels 1 to 4')):
    lo, la = LON0+(d.cx+.5)*500/KX, LAT0+(d.cy+.5)*500/KY; s = ax.scatter(lo, la, c=d.n, cmap=SEQ, norm=LogNorm(max(1, d.n.min()), d.n.max()), s=22, marker='s'); mapax(ax, (38.69, 38.80), (-9.24, -9.08)); ax.set_title(t, fontsize=10, loc='left'); plt.colorbar(s, ax=ax, shrink=.75)
axs[1].set_ylabel(''); save('e8_emel_waze_maps')
# e9 Waze levels + hourly
lv = q(f"select level,count(*) n from {I('waze.parquet')} group by 1 order by 1"); lv.to_csv(OUT/'eda_waze_levels.csv', index=False); wh = pd.read_csv(OUT/'qa_waze_ora.csv')
wd = q(f"select ts::date d,count(*) filter(level<5) j,count(*) filter(level=5) b from {I('waze.parquet')} group by 1 order by 1"); wd['d'] = pd.to_datetime(wd.d)
fig, axs = plt.subplots(1, 3, figsize=(10.5, 2.9)); axs[0].bar(lv.level.astype(int).astype(str), lv.n/lv.n.sum()*100, color=[BL]*4+[OR]); axs[0].set_xlabel('Level (5 = blocked)'); axs[0].set_ylabel('% of rows'); axs[1].plot(wh.h, wh.sept, color=BL, lw=2, label='September'); axs[1].plot(wh.h, wh.nov, color=OR, lw=2, label='November'); axs[1].legend(); axs[1].set_xlabel('Local hour'); axs[1].set_ylabel('Jams per weekday hour')
for a, b in (('2024-08-01','2024-10-02'), ('2024-11-01','2024-12-01')):
    z = wd[(wd.d >= a) & (wd.d < b)]; axs[2].plot(z.d, z.b/1e3, color=OR, lw=1.8, label='Level 5' if a < '2024-10' else None); axs[2].plot(z.d, z.j/1e3, color=BL, lw=1.8, label='Levels 1 to 4' if a < '2024-10' else None)
axs[2].legend(fontsize=8); axs[2].xaxis.set_major_formatter(md.DateFormatter('%b')); axs[2].xaxis.set_major_locator(md.MonthLocator()); axs[2].set_ylabel('Rows per day (thousands)'); save('e9_waze')
# e10 vodafone map and stadium curve
vg = q(f"select g.x,g.y,avg(c1) c from {I('vodafone_30min.parquet')} v join {I('vod_grid.parquet')} g using(grid) where hour(slot)=12 and dayofweek(slot) between 1 and 5 and month(slot)>=9 group by 1,2")
fig, axs = plt.subplots(1, 2, figsize=(8.8, 3.6), gridspec_kw={'width_ratios': [1.25, 1]}); s = axs[0].scatter(LON0+vg.x/KX, LAT0+vg.y/KY, c=vg.c.clip(5), cmap=SEQ, norm=LogNorm(), s=5, marker='s'); mapax(axs[0], (38.69, 38.80), (-9.235, -9.085)); plt.colorbar(s, ax=axs[0], shrink=.75, label='mean devices, 12 to 13 h')
for dd, col, lb in (('2024-11-03', GR, '3 Nov'), ('2024-11-10', OR, '10 Nov, match'), ('2024-11-17', '#8f8e88', '17 Nov')):
    z = q(f"select tl,idx from {I('luz5.parquet')} where tl>='{dd} 12:00' and tl<'{dd} 23:59' order by tl"); axs[1].plot(z.tl.dt.hour+z.tl.dt.minute/60, z.idx/1e3, color=col, lw=2, label=lb)
axs[1].axvline(20.75, color=MUT, ls='--', lw=1); axs[1].legend(); axs[1].set_xlabel('Local hour'); axs[1].set_ylabel('Stadium index (thousands)'); save('e10_vodafone')
# e11 correlations
S = q(f"select * from (select kmh,hod,dist_luz,vod_c1,vod_ratio,wz_jams,wz_delay,wz_closures,emel_all,emel_cut,temp,rain,wind from {P} where not is_tram and time_s>=90 and kmh<70 and gps_cov>=.7 and day<'2024-10-02' and day>='2024-08-14') using sample 400000 rows (reservoir,1)"); print('corr n',len(S))
lab = ['speed','hour','dist. Luz','devices','crowd ratio','Waze jams','Waze delay','Waze closures','EMEL all','EMEL cuts','temperature','rain','wind']; r = S.corr('spearman'); r.to_csv(OUT/'eda_corr.csv'); dv = LinearSegmentedColormap.from_list('d', [OR, '#f0efec', BL])
fig, ax = plt.subplots(figsize=(7, 5.4)); im = ax.imshow(r, cmap=dv, vmin=-1, vmax=1); ax.set_xticks(range(13), lab, rotation=60, ha='right', fontsize=8.5); ax.set_yticks(range(13), lab, fontsize=8.5); ax.grid(False)
for i in range(13):
    for j in range(13): ax.text(j, i, f'{r.values[i, j]:.2f}', ha='center', va='center', fontsize=6.6, color='white' if abs(r.values[i, j]) > .65 else INK)
plt.colorbar(im, shrink=.8, label='Spearman correlation'); save('e11_corr')
# e12 distance x time from kick-off, 12 matches, observed vs expected (same baseline rule as 06, no control zone)
alv = ['2024-08-09','2024-08-31','2024-09-17','2024-09-22','2024-10-05','2024-10-29','2024-11-01','2024-11-05','2024-11-22','2024-11-26','2024-11-30']
c.register('mm', M[['date','kickoff']].assign(kickoff=M.kickoff.astype(str))); c.execute("create table mt as select date::date d,(strftime(date,'%Y-%m-%d')||' '||kickoff)::timestamp ko from mm")
g = q(f"""with k as (select * from {P} where not is_tram and dist_luz<3000 and gps_cov>=.7 and holiday=0 and bin>=0),
  o as (select mt.d,k.route,k.did,k.bin,k.slot,floor((date_diff('minute',mt.ko,k.slot)+15)/30.0)::int e,k.dist_m,k.time_s,k.dist_luz from k join mt on k.day=mt.d where date_diff('minute',mt.ko,k.slot) between -300 and 224),
  b as (select mt.d,k.route,k.did,k.bin,hour(k.slot)*60+minute(k.slot) mn,sum(time_s) t,sum(dist_m) s from k join mt on k.day<>mt.d and dayofweek(k.day)=dayofweek(mt.d) and abs(k.day-mt.d)<=28 and (month(k.day)=8)=(month(mt.d)=8)
     where k.day not in (select d from mt) and k.day::varchar not in {tuple(alv)} group by all having sum(dist_m)>300)
  select floor(dist_luz/250)::int r,e,sum(o.time_s) tm,sum(o.dist_m*b.t/b.s) ex from o join b on o.d=b.d and o.route=b.route and o.did=b.did and o.bin=b.bin and hour(o.slot)*60+minute(o.slot)=b.mn group by 1,2""")
g['v'] = (g.ex/g.tm-1)*100; z = g[g.tm > 1800].pivot(index='r', columns='e', values='v'); z.to_csv(OUT/'eda_distance_time.csv')
fig, ax = plt.subplots(figsize=(8, 3.8)); im = ax.imshow(z, aspect='auto', origin='lower', cmap=LinearSegmentedColormap.from_list('d', [OR, '#f0efec', BL]), vmin=-50, vmax=50, extent=[z.columns.min()/2, z.columns.max()/2+.5, z.index.min()*.25, z.index.max()*.25+.25])
ax.axvline(0, color=INK, ls='--', lw=1); ax.grid(False); ax.set_xlabel('Hours from kick-off'); ax.set_ylabel('Distance from stadium (km)'); plt.colorbar(im, label='Speed vs. expected (%)'); save('e12_distance_time')
# e13 benchmark (values printed by 11_trip_level_benchmark.py, stored there)
B = pd.read_csv(OUT/'c_trip_benchmark.csv'); x = np.arange(3); fig, ax = plt.subplots(figsize=(6.6, 2.7)); ax.bar(x-.2, B.h, .38, color=GR, label='Historical mean'); ax.bar(x+.2, B.rf, .38, color=OR, label='Random Forest')
for i in range(3): ax.text(i-.2, B.h[i]+.03, f'{B.h[i]:.2f}', ha='center', fontsize=9); ax.text(i+.2, B.rf[i]+.03, f'{B.rf[i]:.2f}', ha='center', fontsize=9)
ax.set_xticks(x, B.m); ax.set_ylabel('MAE (km/h)'); ax.set_ylim(0, 2.1); ax.legend(ncol=2, loc='upper center'); ax.grid(axis='x', visible=False); save('e13_benchmark')
# e14 feature importance
im = pd.read_csv(OUT/'c_importance.csv', index_col=0).iloc[:, 0].head(10).iloc[::-1]; NM = {'b_ud':'Historical speed (day type, time)','b_u':'Historical speed (segment)','x':'Position, east','y':'Position, north','dist_luz':'Distance to stadium','ko':'Minutes to kick-off','ko_near':'Minutes to kick-off (match)','bin':'Position along route','wz_delay':'Waze delay','wz_jams':'Waze jams','wz_closures':'Waze closures'}
fig, ax = plt.subplots(figsize=(6.6, 2.9)); ax.barh([NM.get(k, k) for k in im.index], im, color=BL, height=.6); ax.set_xlabel('Increase in MAE when the feature is shuffled (km/h)'); ax.grid(axis='y', visible=False); save('e14_importance')
# tables
CR = f"read_csv('{p(RAW)}/carris/*/*.csv',delim=';',header=true,all_varchar=true)"
n = q(f"select count(*) n,count(*)-count(trip_id) trip_id,count(*)-count(route_number) route_number,count(*)-count(stop_id) stop_id,count(*)-count(current_stop_sequence) seq,count(*)-count(direction_id) did,count(*)-count(entity_id) veh,count(*)-count(latitude) lat,count(distinct entity_id) nveh,count(distinct trip_id) ntrip,count(distinct route_number) nroute,avg((status='inactive')::int) inact from {CR}"); print(n.T); n.to_csv(OUT/'eda_carris_nulls.csv', index=False)
ds = q(f"select kmh,dist_m,time_s,n_trips,dist_luz,vod_c1,vod_ratio,wz_jams,wz_delay,emel_all,temp,rain from {P} using sample 1000000 (reservoir,1)").describe(percentiles=[.25, .5, .75]).T[['count','mean','std','min','25%','50%','75%','max']]; ds.to_csv(OUT/'eda_describe.csv'); print(ds.round(2).to_string())
vs = q(f"select avg(c1) mean,median(c1) med,quantile_cont(c1,.95) p95,max(c1) mx,avg((c1=0)::int) z,count(*) n from read_parquet('{p(INT)}/vodafone_[01]*.parquet')"); print(vs.round(3)); print(mo, rc, cm, lv)
