"""Simulator scenarios (model B, area <2 km) + results, in a single JSON.
Crowd size is NOT a parameter: its effect is not supported by the data (H2). Weather is fixed: no rain, 18 C."""
import warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, pandas as pd, json
from sklearn.ensemble import HistGradientBoostingRegressor
c = con(); P = f"'{p(PRO/'panel.parquet')}'"
FLT = "not is_tram and gps_cov>=.7 and time_s>=90 and kmh between 1 and 70 and hour(slot) between 6 and 23 and route is not null"
Z = c.execute(f"""select day::timestamp as day,route,did,bin,(hour(slot)*2+minute(slot)//30)::int hs,dow,holiday,kmh,time_s,dist_m,dist_luz,x,y,rain,temp,is_match::int is_match,
  case when is_match then greatest(least(min_to_ko,600),-600) end ko from {P} where {FLT} and dist_luz<2000""").df()
Z['dt'] = np.where((Z.dow == 0) | (Z.holiday == 1), 2, np.where(Z.dow == 6, 1, 0))
k = Z[Z.is_match == 0]; f = lambda ks, n: (lambda g: (g.dist_m/g.time_s*3.6).rename(n))(k.groupby(ks)[['dist_m','time_s']].sum())
K1, K2 = ['route','did','bin','dt','hs'], ['route','did','bin']
g1, g2, g3 = f(K1,'b_ud'), f(K2,'b_u'), k.groupby(K1).size().rename('b_n')
def feats(d):
    d = d.join(g1, on=K1).join(g2, on=K2).join(g3, on=K1); d['b_u'] = d.b_u.fillna(14.5); d['b_ud'] = d.b_ud.fillna(d.b_u); d['b_n'] = d.b_n.fillna(0); d['ko_near'] = np.where(d.is_match == 1, d.ko, np.nan); return d
B = ['did','bin','hs','dow','holiday','x','y','dist_luz','rain','temp','b_ud','b_u','b_n','is_match','ko','ko_near']
Z = feats(Z); m = HistGradientBoostingRegressor(max_iter=350, learning_rate=.07, max_leaf_nodes=63, min_samples_leaf=60, l2_regularization=1, random_state=0).fit(Z[B], Z.kmh, sample_weight=Z.time_s)
# segments from the November timetable
N = Z[Z.day >= '2024-11-01']; seg = N.groupby(K2).agg(x=('x','mean'), y=('y','mean'), dist_luz=('dist_luz','mean'), n=('kmh','size'), L=('dist_m','sum')).reset_index(); seg = seg[(seg.n >= 150)]
# geometry: most frequent shape per route+direction, cut every 500 m
feed = RAW/'gtfs/gtfs_2024-10-31'; rd = lambda t: f"read_csv('{p(feed/t)}',header=true,all_varchar=true)"
tr = c.execute(f"""select r.route_short_name route,t.direction_id::int did,t.shape_id,count(*) n from {rd('trips.txt')} t join {rd('routes.txt')} r using(route_id) group by 1,2,3 order by n desc""").df().drop_duplicates(['route','did'])
sh = c.execute(f"select shape_id,shape_pt_lat::double la,shape_pt_lon::double lo from {rd('shapes.txt')} order by shape_id,shape_pt_sequence::int").df(); S = dict(list(sh.groupby('shape_id')))
geo = {}
for _, t in tr.iterrows():
    q = S.get(t.shape_id)
    if q is None: continue
    x, y = (q.lo.values-LON0)*KX, (q.la.values-LAT0)*KY; cum = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    for b in range(int(cum[-1]//500)+1):
        a, e = b*500, min((b+1)*500, cum[-1]); ds = np.linspace(a, e, 9); geo[(t.route, t.did, b)] = (np.interp(ds, cum, x), np.interp(ds, cum, y))
lx, ly = (LUZ[1]-LON0)*KX, (LUZ[0]-LAT0)*KY; out, keep = [], []
for i, s in seg.iterrows():
    g = geo.get((s.route, s.did, s.bin))
    if g is None or np.hypot(g[0].mean()-s.x, g[1].mean()-s.y) > 350: continue
    keep.append(i); out.append([[round(a-lx), round(b-ly)] for a, b in zip(*g)])
seg = seg.loc[keep].reset_index(drop=True); print('segments', len(seg), 'routes', seg.route.nunique())
DOW = {'Wednesday': 3, 'Saturday': 6, 'Sunday': 0}; KO = ['18:00','20:00','20:30','20:45']; REL = list(range(-8, 8))
seen = {(d, k) for d, k in [('Wednesday','20:00'),('Saturday','20:30'),('Saturday','20:45'),('Sunday','18:00'),('Sunday','20:45')]}
scen = {}; chk = []
for dn, dv in DOW.items():
    for ko in KO:
        h, mi = map(int, ko.split(':')); k0 = (h*60+mi)/30; rows = {}
        for r in REL:
            hs = int(np.floor(k0+r+.5));
            if hs > 47 or hs < 12: rows[r] = None; continue
            d = seg.assign(hs=hs, dow=dv, holiday=0, rain=0., temp=18., dt=2 if dv == 0 else 1 if dv == 6 else 0)
            a = feats(d.assign(is_match=1, ko=hs*30-(h*60+mi))); n = feats(d.assign(is_match=0, ko=np.nan))
            va, vn = m.predict(a[B]).clip(2, 60), m.predict(n[B]).clip(2, 60); ok = (n.b_n >= 2).values
            rows[r] = [[None if not o else [round(x1, 1), round(x2, 1)] for o, x1, x2 in zip(ok, vn, va)]][0]
            w = ok & (seg.dist_luz.values < 1500); e = 100*((1/vn[w]).sum()/(1/va[w]).sum()-1); chk.append((dn, ko, r/2, e))
        scen[f'{dn}|{ko}'] = {'t': rows, 'seen': (dn, ko) in seen}
C = pd.DataFrame(chk, columns=['d','ko','h','e']); C['seen'] = [(a, b) in seen for a, b in zip(C.d, C.ko)]
C['win'] = np.select([C.h.between(-2, -.5), C.h.between(0, 1), C.h.between(1.5, 3)], ['arrival','during','departure'], '')
print(C[C.win != ''].groupby(['seen','win']).e.mean().round(1)); print(C[C.win != ''].pivot_table(index=['d','ko','seen'], columns='win', values='e').round(1)); print(C[C.h <= -3].groupby('d').e.mean().round(1))
R = pd.read_csv(OUT/'a_match_effects.csv'); W = {'sosire (-2h..start)':'arrival','plecare (+1.5h..+3.5h)':'departure'}
mt = [dict(date=d, opp=o, **{W[w]: round(z.set_index('win').loc[w, 'did'], 1) for w in W}, **{W[w]+'_lost': round(z.set_index('win').loc[w, 'min_lost']) for w in W}) for (d, o), z in R.groupby(['date','opponent'], sort=False)]
pr = pd.read_csv(OUT/'a_profile.csv'); rg = pd.read_csv(OUT/'a_rings.csv').pivot_table(index='ring', columns='win', values='did', sort=False)
bl = pd.read_csv(OUT/'b_long_events.csv'); bp = pd.read_csv(OUT/'b_profile.csv'); t2 = pd.read_csv(OUT/'c_T2.csv')
data = dict(seg=[dict(r=s.route, d=int(s.did), b=int(s.bin), dl=round(s.dist_luz), g=o) for s, o in zip(seg.itertuples(), [out[i] for i in range(len(seg))])],
  scen=scen, matches=mt, profile=dict(h=pr[pr.meci].h.tolist(), m=pr[pr.meci]['mean'].round(1).tolist(), lo=pr[~pr.meci].iloc[:, 5].round(1).tolist(), hi=pr[~pr.meci].iloc[:, 6].round(1).tolist()),
  rings=[dict(r=i, arrival=round(v['sosire (-2h..start)'], 1), departure=round(v['plecare (+1.5h..+3.5h)'], 1)) for i, v in rg.iterrows()],
  long=[dict(n=r.eveniment, e=round(r.efect_pct, 1), p=round(r.p_spatiu, 2), days=int(r.zile_ev)) for r in bl.itertuples()],
  longp={n: [[int(h), round(e, 1)] for h, e in zip(z.h, z.efect) if e == e] for n, z in bp.groupby('ev')},
  models=[dict(z=r.zona, m=r.model, mae=round(r.MAE, 2), bias=round(r.bias, 2)) for r in t2.itertuples() if r.zona != 'zi intreaga'])
class E(json.JSONEncoder):
    def default(self, o): return float(o) if isinstance(o, np.floating) else int(o)
(OUT/'dashboard_data.json').write_text(json.dumps(data, cls=E, separators=(',', ':')), encoding='utf8'); print(round((OUT/'dashboard_data.json').stat().st_size/1e6, 2), 'MB')
T = (ROOT/'src/dashboard_template.html').read_text(encoding='utf8'); (ROOT/'dashboard').mkdir(exist_ok=True)
(ROOT/'dashboard/index.html').write_text(T.replace('/*DATA*/', (OUT/'dashboard_data.json').read_text(encoding='utf8')), encoding='utf8')
