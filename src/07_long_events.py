"""Analysis (b): long events. Same index (expected time per segment) with baseline = matching days of the weeks
before and after; DiD against the 4-8 km ring. Spatial placebo: same calculation at 60 random places in the city, on the same days."""
import warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, pandas as pd
rng = np.random.default_rng(1)
c = con(); P = f"'{p(PRO/'panel.parquet')}'"
M = set(pd.read_csv(ROOT/'data/reference/matches.csv', parse_dates=['date']).date)
bad = M | set(pd.to_datetime(['2024-09-12','2024-09-18','2024-08-15','2024-10-03','2024-10-05','2024-10-15','2024-11-01','2024-11-05','2024-11-06']))
dr = lambda a, b: list(pd.date_range(a, b))
# (name, lat, lon, radius, event days, baseline days, hours) - baseline: same weekdays, same timetable where possible
EV = [
 ('Web Summit (11-14 nov)', 38.7685, -9.0945, 1500, dr('2024-11-11','2024-11-14'), dr('2024-11-18','2024-11-21')+dr('2024-11-25','2024-11-28')+[pd.Timestamp('2024-11-04'),pd.Timestamp('2024-11-07')], (8, 22)),
 ('Web Summit, baza doar dupa 25 nov', 38.7685, -9.0945, 1500, dr('2024-11-11','2024-11-14'), dr('2024-11-25','2024-11-28'), (8, 22)),
 ('Web Summit, baza dinainte de 21 oct', 38.7685, -9.0945, 1500, dr('2024-11-11','2024-11-14'), dr('2024-10-07','2024-10-10')+dr('2024-10-14','2024-10-17'), (8, 22)),
 ('MEO Kalorama (29-31 aug)', 38.7510, -9.1250, 1500, dr('2024-08-29','2024-08-31'), dr('2024-08-08','2024-08-10')+dr('2024-08-22','2024-08-24'), (15, 24)),
 ('Feira da Luz, zile lucratoare (16-27 sept) vs 30 sept-25 oct', 38.7610, -9.1830, 800, [d for d in dr('2024-09-16','2024-09-27') if d.day_of_week < 5], [d for d in dr('2024-09-30','2024-10-25') if d.day_of_week < 5], (15, 23)),
 ('Feira da Luz, weekend (15-29 sept) vs 6-26 oct', 38.7610, -9.1830, 800, [d for d in dr('2024-09-15','2024-09-29') if d.day_of_week >= 5], [d for d in dr('2024-10-06','2024-10-26') if d.day_of_week >= 5], (15, 23)),
]
alld = sorted({d for e in EV for d in e[4]+e[5] if d not in bad})
c.register('dd', pd.DataFrame({'d': alld}))
X = c.execute(f"""select day::timestamp as day,route,did,bin,(hour(slot)*2+minute(slot)//30)::int hs,sum(dist_m) dist,sum(time_s) tm,avg(x) x,avg(y) y
  from {P} where not is_tram and gps_cov>=.7 and day in (select d::date from dd) and hour(slot)>=8 group by 1,2,3,4,5""").df()
X['u'] = pd.factorize(X.route+'|'+X.did.astype(str)+'|'+X.bin.astype(str))[0]
def run(x0, y0, R, ed, bd, hrs, near=None):
    ed = [d for d in ed if d not in bad]; bd = [d for d in bd if d not in bad]
    q = X[(X.hs >= hrs[0]*2) & (X.hs < hrs[1]*2) & X.day.isin(ed+bd)]
    r = np.hypot(q.x-x0, q.y-y0); q = q[(r < R) | ((r >= 4000) & (r < 8000))].assign(r=r)
    q['near'] = q.r < R
    q['tp'] = q.day.dt.day_of_week.map(lambda w: w if w >= 5 else 0)          # working day / Saturday / Sunday
    q['isb'] = q.day.isin(bd)
    b = q[q.isb].groupby(['u','hs','tp'])[['dist','tm']].sum(); b = b[b.dist > 300]
    q = q.join((b.tm/b.dist).rename('pace'), on=['u','hs','tp']).dropna(subset='pace'); q['exp'] = q.dist*q.pace
    g = q.groupby(['day','near'])[['exp','tm']].sum().unstack()
    if g.shape[1] < 4: return None
    di = (g['exp'][True]/g['tm'][True])/(g['exp'][False]/g['tm'][False])-1
    e = di[di.index.isin(ed)]; bb = di[di.index.isin(bd)]
    n = q[q.near & ~q.isb]
    return dict(efect=100*(e.mean()-bb.mean()), zi_ev=len(e), zi_baza=len(bb), sd_baza=100*bb.std(), zile=100*(e-bb.mean()), lost=(n.tm.sum()-n.exp.sum()/(1+0))/60/max(len(e), 1), km_h=n.dist.sum()/n.tm.sum()*3.6, q=q)
# spatial placebo points: centres with enough traffic
pts = X.groupby([(X.x//500).rename('a'), (X.y//500).rename('b')]).tm.sum(); pts = pts[pts > pts.quantile(.4)].reset_index()
rows, prof = [], []
for name, la, lo, R, ed, bd, hrs in EV:
    x0, y0 = (lo-LON0)*KX, (la-LAT0)*KY; r = run(x0, y0, R, ed, bd, hrs)
    pl = []
    while len(pl) < 60:
        k = pts.iloc[rng.integers(len(pts))]; a, b = k.a*500+250, k.b*500+250
        if np.hypot(a-x0, b-y0) < 2500: continue
        z = run(a, b, R, ed, bd, hrs)
        if z: pl.append(z['efect'])
    pl = np.array(pl); rows.append(dict(eveniment=name, efect_pct=r['efect'], zile_ev=r['zi_ev'], zile_baza=r['zi_baza'], sd_zilnic_baza=r['sd_baza'], kmh_ev=r['km_h'], placebo_mean=pl.mean(), placebo_p05=np.quantile(pl, .05), placebo_p95=np.quantile(pl, .95), p_spatiu=(1+(pl <= r['efect']).sum())/(1+len(pl)), zile=' '.join(f"{d:%d%b}:{v:.0f}" for d, v in r['zile'].items())))
    # hourly profile
    q = r['q']; q['h'] = q.hs//2
    g = q.groupby(['isb','h','near'])[['exp','tm']].sum(); di = (g['exp']/g['tm']).unstack('near'); di = (di[True]/di[False]-1).unstack('isb')*100
    for h in di.index: prof.append((name, h, di.loc[h, False]-di.loc[h, True]))
    # most affected routes
    n = q[q.near & ~q.isb].groupby('u')[['exp','tm']].sum()
T = pd.DataFrame(rows); T.to_csv(OUT/'b_long_events.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 120); print(T.round(2).T.to_string())
Pf = pd.DataFrame(prof, columns=['ev','h','efect']); Pf.to_csv(OUT/'b_profile.csv', index=False); print(Pf.pivot(index='ev', columns='h', values='efect').round(0).to_string())
