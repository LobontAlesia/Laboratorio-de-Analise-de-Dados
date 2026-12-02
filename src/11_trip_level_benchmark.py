"""Trip-level benchmark, as in the previous project (RandomForest, 100 trees): random 80/20 split vs whole unseen days."""
import warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor
c = con()
T = c.execute(f"""select day::timestamp as day,route,did,t0,kmh,L,dur_s from '{p(PRO/'trips.parquet')}' where route not like '%E' and month(day) in (9,10) order by day,veh,trip_id,t0""").df()
T['h'] = T.t0.dt.hour+T.t0.dt.minute/60; T['dow'] = T.day.dt.day_of_week; T['we'] = (T.dow >= 5)*1; T['hol'] = (T.day == '2024-10-05')*1
T['rc'] = pd.factorize(T.route)[0]
F = ['rc','did','h','dow','we','hol','L']
rng = np.random.default_rng(0); rnd = rng.random(len(T)) < .2
days = np.array(sorted(T.day.unique())); td = set(rng.choice(days, int(len(days)*.2), replace=False)); byd = T.day.isin(td).values
tmp = (T.day >= '2024-10-18').values
rows = []
for name, te in (('aleator 80/20', rnd), ('zile intregi nevazute', byd), ('temporal: ultimele 2 sapt.', tmp)):
    m = RandomForestRegressor(100, n_jobs=6, random_state=0, min_samples_leaf=3).fit(T.loc[~te, F], T.kmh[~te])
    y, h = T.kmh[te].values, m.predict(T.loc[te, F]); e = h-y
    k = ['rc','did','we']; T['hh'] = T.h.astype(int); g = T[~te].groupby(k+['hh']).kmh.mean().rename('b'); b = T[te].join(g, on=k+['hh']).b.fillna(T.kmh[~te].mean()).values
    r = lambda e: (round(np.abs(e).mean(), 2), round((e**2).mean(), 2), round(1-(e**2).sum()/((y-y.mean())**2).sum(), 3), round(100*(np.abs(e)/y).mean(), 1))
    rows.append(dict(m={'a':'Random 80/20','z':'Unseen days','t':'Last two weeks'}[name[0]], rf=r(e)[0], h=r(b-y)[0], rf_mse=r(e)[1], rf_r2=r(e)[2], rf_mape=r(e)[3], h_r2=r(b-y)[2], n=te.sum()))
    print(name, 'n_test', te.sum(), 'RF (MAE,MSE,R2,MAPE)', r(e), '| medie istorica', r(b-y), flush=True)
print('n', len(T), 'sd', T.kmh.std().round(2))
pd.DataFrame(rows).to_csv(OUT/'c_trip_benchmark.csv', index=False)
