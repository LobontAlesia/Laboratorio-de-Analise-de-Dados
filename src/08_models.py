"""Predictive models (segment speed, 30 min). Two tests, both on unseen days:
 T1: train up to 31 Oct, test on November, whole network (sample).
 T2: Luz area (<2 km), leave-one-match-out: the test match and +-3 days around it are removed from training.
Historical baselines are computed ONLY from training days. Errors weighted by observed time.
Feature sets: A = no event information; B = A + match calendar (known in advance, distance, minutes to kick-off);
C = B + Vodafone + Waze (operational only, values from the same window => nowcast, not forecast)."""
import warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, pandas as pd, sys
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
c = con(); P = f"'{p(PRO/'panel.parquet')}'"; rng = np.random.default_rng(0)
BASE = """day::timestamp as day,route,did,bin,(hour(slot)*2+minute(slot)//30)::int hs,dow,holiday,kmh,time_s,dist_m,dist_luz,x,y,is_match::int is_match,
  case when is_match then greatest(least(min_to_ko,600),-600) end ko, vod_ratio,vod_c1,wz_jams,wz_kmh,wz_delay,wz_closures,emel_all,emel_cut,rain,temp,luz_idx,month(day) mo"""
FLT = "not is_tram and gps_cov>=.7 and time_s>=90 and kmh between 1 and 70 and hour(slot) between 6 and 23 and route is not null"
A = ['did','bin','hs','dow','holiday','x','y','dist_luz','rain','temp','b_ud','b_u','b_n']
B = A+['is_match','ko','ko_near']
C = B+['vod_ratio','vod_c1','luz_idx','wz_jams','wz_kmh','wz_delay','wz_closures']
def baseline(tr, te):
    """historical speed (sum dist / sum time) from non-match training days; route+direction+bin, +day type+hour"""
    for d in (tr, te): d['dt'] = np.where((d.dow == 0) | (d.holiday == 1), 2, np.where(d.dow == 6, 1, 0))
    k = tr[tr.is_match == 0]
    f = lambda keys, n: (lambda g: (g.dist_m/g.time_s*3.6).rename(n))(k.groupby(keys)[['dist_m','time_s']].sum())
    g1, g2 = f(['route','did','bin','dt','hs'], 'b_ud'), f(['route','did','bin'], 'b_u')
    cnt = k.groupby(['route','did','bin','dt','hs']).size().rename('b_n')
    out = []
    for d in (tr, te):
        d = d.join(g1, on=['route','did','bin','dt','hs']).join(g2, on=['route','did','bin']).join(cnt, on=['route','did','bin','dt','hs'])
        d['b_ud'] = d.b_ud.fillna(d.b_u).fillna(d.kmh.median() if d is tr else np.nan).fillna(14.5)
        d['b_u'] = d.b_u.fillna(14.5); d['b_n'] = d.b_n.fillna(0)
        d['ko_near'] = np.where(d.is_match == 1, d.ko, np.nan)*1.0
        out.append(d)
    return out
def met(y, yh, w):
    e = yh-y; mae = np.average(np.abs(e), weights=w); rm = np.sqrt(np.average(e**2, weights=w))
    return dict(MAE=mae, RMSE=rm, R2=1-np.average(e**2, weights=w)/np.average((y-np.average(y, weights=w))**2, weights=w))
gb = lambda: HistGradientBoostingRegressor(max_iter=350, learning_rate=.07, max_leaf_nodes=63, min_samples_leaf=60, l2_regularization=1, random_state=0)
rf = lambda: RandomForestRegressor(n_estimators=80, min_samples_leaf=20, max_features=.5, n_jobs=6, random_state=0, max_samples=.5)
fill = lambda d: d.fillna(-999)
def fit_all(tr, te, models=('gb','rf')):
    tr, te = baseline(tr.copy(), te.copy()); w = te.time_s.values; y = te.kmh.values
    pr = {'Medie globala': np.full(len(te), np.average(tr.kmh, weights=tr.time_s)), 'Istoric linie+tronson': te.b_u.values, 'Istoric +tip zi+ora': te.b_ud.values}
    W = tr.time_s.values; mdl = {}
    for n, F in (('A', A), ('B', B), ('C', C)):
        mdl[n] = gb().fit(tr[F], tr.kmh, sample_weight=W); pr[f'GradBoost {n}'] = mdl[n].predict(te[F])
    if 'rf' in models:
        i = rng.choice(len(tr), min(len(tr), 300000), replace=False)
        m = rf().fit(fill(tr[B]).iloc[i], tr.kmh.iloc[i], sample_weight=W[i]); pr['RandomForest B'] = m.predict(fill(te[B]))
    return te, pr, mdl
# ---- T1
S = c.execute(f"select {BASE} from {P} where {FLT} and (hash(route,did,bin,day,slot)%100)<14").df()
tr, te = S[S.day < '2024-11-01'], S[S.day >= '2024-11-01']
print('T1', len(tr), len(te), flush=True)
te2, pr, mdl = fit_all(tr, te); w = te2.time_s.values
T1 = pd.DataFrame({k: met(te2.kmh.values, v, w) for k, v in pr.items()}).T; T1['subset'] = 'toata reteaua'
ev = ((te2.is_match == 1) & (te2.dist_luz < 1500) & te2.ko.between(-120, 210)).values
E = pd.DataFrame({k: met(te2.kmh.values[ev], v[ev], w[ev]) for k, v in pr.items()}).T; E['subset'] = f'meci <1.5km (n={ev.sum()})'
pd.concat([T1, E]).to_csv(OUT/'c_T1.csv'); print(T1.round(3)); print(E.round(3), flush=True)
del S, tr, te
# ---- T2 LOMO
Z = c.execute(f"select {BASE} from {P} where {FLT} and dist_luz<2000").df()
Ms = sorted(Z[Z.is_match == 1].day.unique()); print('T2', len(Z), len(Ms), flush=True)
res, preds = [], []
for d in Ms:
    out = (Z.day-d).abs().dt.days <= 3
    # Waze missing in Oct: NaN is handled by boosting
    tr, te = Z[~out], Z[Z.day == d]
    te2, pr, mdl = fit_all(tr, te, models=('gb','rf'))
    te2 = te2.assign(**{f'p_{k}': v for k, v in pr.items()}); preds.append(te2)
    print(d.date(), flush=True)
PRD = pd.concat(preds); PRD.to_parquet(OUT/'c_T2_preds.parquet')
zone = {'zi intreaga': np.ones(len(PRD), bool), 'sosire <1.5km': ((PRD.dist_luz < 1500) & PRD.ko.between(-120, -1)).values,
        'plecare <1.5km': ((PRD.dist_luz < 1500) & PRD.ko.between(90, 210)).values}
rows = []
for z, mk in zone.items():
    for k in [x for x in PRD.columns if x.startswith('p_')]:
        q = PRD[mk]; r = met(q.kmh.values, q[k].values, q.time_s.values); r['bias'] = np.average(q[k]-q.kmh, weights=q.time_s); rows.append(dict(zona=z, model=k[2:], n=mk.sum(), **r))
T2 = pd.DataFrame(rows); T2.to_csv(OUT/'c_T2.csv', index=False)
pd.set_option('display.width', 200); print(T2.pivot(index='model', columns='zona', values='MAE').round(2)); print(T2.pivot(index='model', columns='zona', values='bias').round(2))
# gain per match, departure: error per match (uncertainty over 12 independent units)
q = PRD[zone['plecare <1.5km']]; g = []
for d, t in q.groupby('day'):
    g.append(dict(d=d, **{k[2:]: np.average(np.abs(t[k]-t.kmh), weights=t.time_s) for k in q.columns if k.startswith('p_')}))
g = pd.DataFrame(g).set_index('d'); g.to_csv(OUT/'c_T2_by_match.csv'); print(g.round(2).to_string())
imp = permutation_importance(mdl['C'], te2[C], te2.kmh, n_repeats=3, random_state=0, sample_weight=te2.time_s, scoring='neg_mean_absolute_error')
I = pd.Series(imp.importances_mean, C).sort_values(ascending=False); I.to_csv(OUT/'c_importance.csv'); print(I.head(10).round(3))
