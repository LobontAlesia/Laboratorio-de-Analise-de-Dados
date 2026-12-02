"""Projects each GPS point onto the GTFS shape of its trip and gets the position d (m) along the route.
The search is limited to a window around the reported stop (seq), so that routes passing twice
through the same place are not confused. Output: interim/links_MM.parquet and interim/trips_MM.parquet."""
from common import *
import numpy as np, pandas as pd, time
c = con()
feeds = sorted(x.name for x in (RAW/'gtfs').iterdir())
rd = lambda f,t: f"read_csv('{p(RAW/'gtfs'/f/t)}',header=true,all_varchar=true)"
trips = pd.concat([c.execute(f"""select t.trip_id,t.shape_id,r.route_short_name rname,t.direction_id::int gdid,r.route_type::int rtype,
     s.n_stops, '{f}' feed, t.route_id from {rd(f,'trips.txt')} t join {rd(f,'routes.txt')} r using(route_id)
     join (select trip_id,count(*) n_stops from {rd(f,'stop_times.txt')} group by 1) s using(trip_id)""").df() for f in feeds])
trips = trips.drop_duplicates('trip_id', keep='last')
trips['pat'] = trips.feed+'|'+trips.shape_id+'|'+trips.n_stops.astype(str)
trips.to_parquet(INT/'gtfs_trips.parquet')
P = {}
for f in feeds:
    sh = c.execute(f"select shape_id,shape_pt_lat::double lat,shape_pt_lon::double lon from {rd(f,'shapes.txt')} order by shape_id,shape_pt_sequence::int").df()
    S = {k:((g.lon.values-LON0)*KX,(g.lat.values-LAT0)*KY) for k,g in sh.groupby('shape_id')}
    rep = trips[trips.feed==f].drop_duplicates('pat')
    c.register('rep', rep)
    st = c.execute(f"select pat,stop_sequence::int s,shape_dist_traveled::double d from {rd(f,'stop_times.txt')} join rep using(trip_id) order by 1,2").df()
    for (pat,g) in st.groupby('pat'):
        sid = pat.split('|')[1]
        if sid not in S or g.d.isna().any(): continue
        x,y = S[sid]; keep=np.r_[True,np.hypot(np.diff(x),np.diff(y))>0.1]; x,y=x[keep],y[keep]
        if len(x)<3: continue
        cum=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
        P[pat]=dict(x=x,y=y,cum=cum,s=g.s.values,sd=g.d.values*cum[-1]/max(g.d.max(),1))
    c.unregister('rep')
print('route shapes', len(P), flush=True)
pd.DataFrame([(k,v['cum'][-1]) for k,v in P.items()],columns=['pat','len_m']).to_parquet(INT/'patterns.parquet')

def project(pt, px, py, seq):
    d=np.full(len(px),np.nan,'f4'); off=np.full(len(px),np.nan,'f4')
    x,y,cum,s,sd=pt['x'],pt['y'],pt['cum'],pt['s'],pt['sd']
    for q in np.unique(seq):
        j=np.searchsorted(s,q)
        if j>=len(s): continue
        lo,hi=sd[max(j-2,0)]-200, sd[min(j+2,len(sd)-1)]+200
        a=max(np.searchsorted(cum,lo)-1,0); b=min(np.searchsorted(cum,hi)+1,len(cum)-1)
        ax,ay=x[a:b],y[a:b]; dx,dy=x[a+1:b+1]-ax,y[a+1:b+1]-ay; l2=dx*dx+dy*dy
        idx=np.flatnonzero(seq==q)
        for k in range(0,len(idx),20000):
            i=idx[k:k+20000]
            u=np.clip(((px[i,None]-ax)*dx+(py[i,None]-ay)*dy)/l2,0,1)
            dist=np.hypot(px[i,None]-ax-u*dx,py[i,None]-ay-u*dy); m=dist.argmin(1); r=np.arange(len(i))
            off[i]=dist[r,m]; d[i]=cum[a+m]+u[r,m]*np.sqrt(l2[m])
    return d,off

qa=[]
for mth in ('08','09','10','11'):
    t0=time.time(); c.register('tr', trips[['trip_id','pat','rname','gdid','rtype']])
    L,T=[],[]; n=nm=nl=0
    days=[r[0] for r in c.execute(f"select distinct sday from '{p(INT/f'carris_{mth}.parquet')}' order by 1").fetchall()]
    for day in days:
        g=c.execute(f"""select veh,trip_id,ts,tl,seq,lon,lat,pat,rname,gdid,rtype from '{p(INT/f'carris_{mth}.parquet')}' join tr using(trip_id)
            where sday=? and seq is not null order by veh,trip_id,ts""",[day]).df()
        n+=len(g); px=((g.lon-LON0)*KX).values; py=((g.lat-LAT0)*KY).values; sq=g.seq.values.astype(int)
        d=np.full(len(g),np.nan,'f4'); off=d.copy()
        for pat,i in g.groupby('pat').indices.items():
            if pat in P: d[i],off[i]=project(P[pat],px[i],py[i],sq[i])
        g['d']=d; g['off']=off; g['px']=px; g['py']=py; g['L']=g.pat.map({k:v['cum'][-1] for k,v in P.items()})
        g=g[g.off<=60]; nm+=len(g)
        k=(g.veh.eq(g.veh.shift()))&(g.trip_id.eq(g.trip_id.shift()))
        g['dt']=(g.ts-g.ts.shift()).dt.total_seconds().where(k); g['dd']=(g.d-g.d.shift()).where(k); g['d0']=g.d.shift()
        g['mx']=(g.px+g.px.shift())/2; g['my']=(g.py+g.py.shift())/2
        g['core']=(g.d>=150)&(g.d<=g.L-150)
        l=g[g.dt.between(10,240)&(g.dd>-50)&(g.dd/g.dt*3.6<=80)&(g.d0>=150)&g.core]
        nl+=len(l)
        L.append(pd.DataFrame(dict(day=day,tl=l.tl,trip_id=l.trip_id,veh=l.veh,route=l.rname,did=l.gdid,rtype=l.rtype,
            bin=((l.d+l.d0)/2//500).astype('i2'),dt=l.dt.astype('f4'),dd=l.dd.astype('f4'),x=l.mx.astype('f4'),y=l.my.astype('f4'))))
        q=g[g.core].groupby(['veh','trip_id'],sort=False).agg(route=('rname','first'),did=('gdid','first'),rtype=('rtype','first'),L=('L','first'),
            t0=('tl','first'),t1=('tl','last'),u0=('ts','first'),u1=('ts','last'),d0=('d','first'),d1=('d','last'),n=('d','size'),gap=('dt','max')).reset_index()
        q['day']=day; T.append(q)
    L=pd.concat(L); L.to_parquet(INT/f'links_{mth}.parquet')
    T=pd.concat(T); T['dur_s']=(T.u1-T.u0).dt.total_seconds(); T['cov']=(T.d1-T.d0)/(T.L-300); T['kmh']=(T.d1-T.d0)/T.dur_s*3.6
    T['ok']=(T['cov'].between(.8,1.05))&(T.gap<=600)&(T.n>=8)&T.kmh.between(3,60)
    T.to_parquet(INT/f'trips_{mth}.parquet')
    qa.append((mth,n,nm/n,nl/n,len(T),T.ok.mean(),T[T.ok].kmh.median(),L.dd.sum()/L['dt'].sum()*3.6)); print(qa[-1],round(time.time()-t0),'s',flush=True)
pd.DataFrame(qa,columns=['luna','puncte','pct_potrivite','pct_segmente','curse','pct_curse_ok','kmh_median_cursa','kmh_retea']).to_csv(OUT/'qa_mapmatch.csv',index=False)
