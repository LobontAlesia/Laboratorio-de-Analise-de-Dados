"""Analysis (a): effect of matches at Luz.
For each segment (route, direction, 500 m bin) and half-hour, expected time = distance run x mean pace on control days
(same weekday, +-28 days, no match at Luz/Alvalade, no holidays, good GPS, same part of the year: August apart).
Zone index = observed time / expected time; DiD effect = zone <1.5 km against zone 4-8 km. Placebo: non-match days,
same calculation, leaving themselves out of the controls."""
from common import *
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
rng = np.random.default_rng(42)
c = con(); P = f"'{p(PRO/'panel.parquet')}'"
M = pd.read_csv(ROOT/'data/reference/matches.csv', parse_dates=['date']); mdays = set(M.date)
# days with a crowd at Alvalade, detected from Vodafone
alv = c.execute(f"""with s as (select grid from '{p(INT/'vod_grid.parquet')}' where sqrt(power(x-({(-9.1608-LON0)*KX}),2)+power(y-({(38.7612-LAT0)*KY}),2))<300)
  select slot::date d,max(t) pk from (select slot,sum(c1) t from '{p(INT/'vodafone_30min.parquet')}' where grid in (select grid from s) group by 1) group by 1 order by 2 desc""").df()
alv.to_csv(OUT/'alvalade_peaks.csv', index=False)
thr = alv.pk.median()*3; alvd = set(pd.to_datetime(alv[alv.pk > thr].d)) | set(pd.to_datetime(['2024-08-09','2024-08-31','2024-09-17','2024-09-22','2024-10-05']))
print('Alvalade days', sorted(x.strftime('%m-%d') for x in alvd), flush=True)
LEVELS = [0,500,1000,1500,2000,3000,4000,8000]
X = c.execute(f"""select day::timestamp as day,route,did,bin,(hour(slot)*2+minute(slot)//30)::int hs,dow,
   sum(dist_m) dist,sum(time_s) tm,avg(dist_luz) dl from {P} where not is_tram and dist_luz<8000 and hour(slot) between 10 and 23 and gps_cov>=.7
   and holiday=0 and bin>=0 group by 1,2,3,4,5,6""").df()
X['ring'] = pd.cut(X.dl, LEVELS, right=False, labels=False).astype('int8')
X['u'] = pd.factorize(X.route+'|'+X.did.astype(str)+'|'+X.bin.astype(str)+'|'+X.hs.astype(str))[0].astype('int32')
keys = X[['route','did']].drop_duplicates()
days = sorted(X.day.unique()); D = {d: g for d, g in X.groupby('day')}
def ctrl(d):
    return [e for e in days if e != d and e.dayofweek == d.dayofweek and abs((e-d).days) <= 28 and e not in mdays and e not in alvd and ((e.month == 8) == (d.month == 8))]
def expected(d, ctr=None):
    ctr = ctrl(d) if ctr is None else ctr
    if len(ctr) < 2: return None
    b = pd.concat([D[e][['u','dist','tm']] for e in ctr]).groupby('u').sum()
    b = b[b.dist > 300]; pace = (b.tm/b.dist).rename('pace')
    g = D[d].join(pace, on='u').dropna(subset='pace'); g['exp'] = g.dist*g.pace
    return g
def eff(g, hs0, hs1, near=(0,1,2), far=(6,)):       # speed change (%), DiD and naive; minutes lost
    w = g[(g.hs >= hs0) & (g.hs < hs1)]
    n = w[w.ring.isin(near)]; f = w[w.ring.isin(far)]
    if n.tm.sum() < 3600 or f.tm.sum() < 3600: return (np.nan,)*3
    rn, rf = n.exp.sum()/n.tm.sum(), f.exp.sum()/f.tm.sum()
    return (rn-1)*100, (rn/rf-1)*100, (n.tm.sum()-n.exp.sum()/rf)/60
G = {d: expected(d) for d in days}; G = {d: g for d, g in G.items() if g is not None}
WIN = {'sosire (-2h..start)': (-4, 0), 'in timpul (start..+1.5h)': (0, 3), 'plecare (+1.5h..+3.5h)': (3, 7), 'placebo timp (-6h..-4h)': (-12, -8)}
rows, pl = [], []
for _, m in M.iterrows():
    h, mi = map(int, m.kickoff.split(':')); k0 = h*2 + round(mi/30)
    k0 = int(round((h*60+mi)/30))
    if m.date not in G: print('missing', m.date); continue
    cand = [d for d in G if d.dayofweek == m.date.dayofweek and d not in mdays and d not in alvd]
    for w, (a, b) in WIN.items():
        e = eff(G[m.date], k0+a, min(k0+b, 48)); e_pl = [eff(G[d], k0+a, min(k0+b, 48))[1] for d in cand]; e_pl = np.array([x for x in e_pl if x == x])
        rows.append(dict(date=m.date, opponent=m.opponent, win=w, naive=e[0], did=e[1], min_lost=e[2], n_ctrl=len(ctrl(m.date)), n_placebo=len(e_pl), p_one=(1+(e_pl <= e[1]).sum())/(1+len(e_pl)), pl_sd=e_pl.std()))
        pl.append((w, m.date, e_pl))
R = pd.DataFrame(rows); R.to_csv(OUT/'a_match_effects.csv', index=False)
pd.set_option('display.width', 220)
print(R.pivot(index=['date','opponent'], columns='win', values='did').round(1).to_string())
S = []
for w in WIN:
    r = R[R.win == w]; x = r.did.values; bs = [rng.choice(x, len(x)).mean() for _ in range(5000)]
    arr = [a for ww, _, a in pl if ww == w]; perm = np.array([np.mean([rng.choice(a) for a in arr]) for _ in range(5000)])
    S.append(dict(win=w, mean=x.mean(), lo=np.quantile(bs, .025), hi=np.quantile(bs, .975), p_perm=(1+(perm <= x.mean()).sum())/5001, placebo_mean=perm.mean(), min_lost_avg=r.min_lost.mean(), n_neg=(x < 0).sum(), n_p05=(r.p_one < .05).sum()))
S = pd.DataFrame(S); S.to_csv(OUT/'a_match_summary.csv', index=False); print(S.round(3).to_string(), flush=True)
# time profile (30 min) and decay with distance
prof = []
for _, m in M.iterrows():
    if m.date not in G: continue
    h, mi = map(int, m.kickoff.split(':')); k0 = int(round((h*60+mi)/30))
    for k in range(-10, 8):
        if k0+k < 48: prof.append((m.date, k/2, eff(G[m.date], k0+k, k0+k+1)[1]))
        # placebo days
    for d in [d for d in G if d.dayofweek == m.date.dayofweek and d not in mdays and d not in alvd]:
        for k in range(-10, 8):
            if k0+k < 48: prof.append((pd.Timestamp(d), k/2, eff(G[d], k0+k, k0+k+1)[1]))
prof = pd.DataFrame(prof, columns=['d','h','did']); prof['meci'] = prof.d.isin(mdays)
prof.groupby(['meci','h']).did.agg(['mean','std','count', lambda s: s.quantile(.025), lambda s: s.quantile(.975)]).to_csv(OUT/'a_profile.csv')
print(prof.pivot_table(index='h', columns='meci', values='did').round(1).T.to_string())
ring = []
for _, m in M.iterrows():
    if m.date not in G: continue
    h, mi = map(int, m.kickoff.split(':')); k0 = int(round((h*60+mi)/30))
    for r in range(6):
        for w in ('sosire (-2h..start)', 'plecare (+1.5h..+3.5h)'):
            a, b = WIN[w]; ring.append((m.date, f'{LEVELS[r]}-{LEVELS[r+1]}', w, eff(G[m.date], k0+a, min(k0+b, 48), near=(r,))[1]))
ring = pd.DataFrame(ring, columns=['d','ring','win','did']); ring.to_csv(OUT/'a_rings.csv', index=False)
print(ring.pivot_table(index='ring', columns='win', values='did', sort=False).round(1).to_string())
# by route and direction (<1.5 km)
rt = []
for _, m in M.iterrows():
    if m.date not in G: continue
    h, mi = map(int, m.kickoff.split(':')); k0 = int(round((h*60+mi)/30)); g = G[m.date]
    for w in ('sosire (-2h..start)', 'plecare (+1.5h..+3.5h)'):
        a, b = WIN[w]; q = g[(g.hs >= k0+a) & (g.hs < min(k0+b, 48))]; f = q[q.ring == 6]; rf = f.exp.sum()/f.tm.sum()
        for r, z in q[q.ring <= 2].groupby('route'):
            rt.append((m.date, r, w, z.exp.sum(), z.tm.sum(), rf))
rt = pd.DataFrame(rt, columns=['d','route','win','exp','tm','rf'])
rt['did'] = rt.exp/rt.tm/rt.rf-1; rt['lost'] = (rt.tm-rt.exp/rt.rf)/60
q = rt[rt.tm > 1200].groupby(['win','route']).agg(meciuri=('did','size'), did=('did', lambda s: 100*s.mean()), neg=('did', lambda s: (s < 0).mean()), min_pierdute=('lost','mean')).reset_index()
q.to_csv(OUT/'a_routes.csv', index=False); print(q[q.meciuri >= 8].sort_values(['win','did']).groupby('win').head(10).round(2).to_string())
# literal question: 767 and 750, match day vs the week before and after (speed on segments <1.5 km)
lit = c.execute(f"""with z as (select * from (values ('2024-10-02','2024-09-25','2024-10-09',20.0),('2024-11-10','2024-11-03','2024-11-17',20.75),('2024-11-23','2024-11-16','2024-11-30',20.75)) t(m,b,a,ko)),
  s as (select z.m,k.route,case when k.day=z.m::date then 'meci' when k.day=z.b::date then 'inainte' else 'dupa' end tip,
     case when k.hod>=ko-2 and k.hod<ko then '1 sosire' when k.hod>=ko+1.5 and k.hod<ko+3.5 then '2 plecare' end w, sum(dist_m)/sum(time_s)*3.6 v,count(distinct k.slot) n
     from z join {P} k on k.day in (z.m::date,z.b::date,z.a::date) where route in ('767','750') and dist_luz<1500 group by all)
  pivot (select m,route,w,tip,v from s where w is not null) on tip using round(any_value(v),1) group by m,route,w order by m,route,w""").df()
lit.to_csv(OUT/'a_767_750.csv', index=False); print(lit.to_string())
# dose response: peak of the Vodafone index
pk = c.execute(f"select tl::date d,max(idx) pk from '{p(INT/'luz5.parquet')}' group by 1").df(); pk['d'] = pd.to_datetime(pk.d)
dz = R[R.win.str.startswith(('sosire','plecare'))].merge(pk, left_on='date', right_on='d')
from scipy.stats import spearmanr
for w, g in dz.groupby('win'): print('dose', w, spearmanr(g.pk, g.did))
dz.to_csv(OUT/'a_dose.csv', index=False)
# robustness: another control zone, another radius, without problem days, and the control zone alone
rob = []
for nm, near, far in [('baza <1.5 / 4-8 km',(0,1,2),(6,)),('control 2-4 km',(0,1,2),(4,5)),('zona <1 km',(0,1),(6,)),('zona <2 km',(0,1,2,3),(6,))]:
    for w in ('sosire (-2h..start)','plecare (+1.5h..+3.5h)','placebo timp (-6h..-4h)'):
        a, b = WIN[w]; v = []
        for _, m in M.iterrows():
            h, mi = map(int, m.kickoff.split(':')); k0 = int(round((h*60+mi)/30)); v.append(eff(G[m.date], k0+a, min(k0+b,48), near, far)[1])
        rob.append((nm, w, np.nanmean(v), np.nanmedian(v), np.nanmin(v), np.nanmax(v)))
R['far_drift'] = ((1+R.naive/100)/(1+R['did']/100)-1)*100
R.to_csv(OUT/'a_match_effects.csv', index=False)
pd.DataFrame(rob, columns=['spec','win','mean','median','min','max']).to_csv(OUT/'a_robust.csv', index=False)
print(pd.DataFrame(rob, columns=['spec','win','mean','median','min','max']).round(1).to_string())
print(R.pivot(index='date', columns='win', values='naive').round(1).to_string()); print(R.pivot(index='date', columns='win', values='far_drift').round(1).to_string())
print(R.groupby('date')[['n_ctrl','n_placebo']].first().T.to_string())
