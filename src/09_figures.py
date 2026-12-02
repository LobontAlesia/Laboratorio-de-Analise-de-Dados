"""Report figures (English) -> outputs/fig/*.png"""
import warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as md
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
F = OUT/'fig'; F.mkdir(exist_ok=True); c = con(); P = f"'{p(PRO/'panel.parquet')}'"
BL, OR, INK, MUT, GR = '#2a78d6', '#eb6834', '#1f1f1e', '#6b6a66', '#c9c8c2'
plt.rcParams.update({'font.family':'Segoe UI','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':GR,'axes.labelcolor':MUT,
  'xtick.color':MUT,'ytick.color':MUT,'text.color':INK,'axes.grid':True,'grid.color':'#ecebe6','grid.linewidth':.8,'axes.axisbelow':True,'figure.dpi':160,'legend.frameon':False})
def save(n): plt.tight_layout(); plt.savefig(F/f'{n}.png', bbox_inches='tight'); plt.close()
M = pd.read_csv(ROOT/'data/reference/matches.csv', parse_dates=['date']); ARR, DEP = 'sosire (-2h..start)', 'plecare (+1.5h..+3.5h)'
D = pd.Timestamp
# 1 availability
fig, ax = plt.subplots(figsize=(8,2.9))
rows = [('Carris GPS',[('2024-08-01','2024-12-01')]),('GTFS timetable',[('2024-08-01','2024-12-01')]),('Vodafone',[('2024-08-13','2024-12-01')]),
  ('Waze jams',[('2024-08-01','2024-10-03'),('2024-11-01','2024-12-01')]),('EMEL restrictions',[('2024-08-01','2024-10-18')]),('Weather',[('2024-08-01','2024-12-01')])]
for i,(n,sp) in enumerate(rows):
    for a,b in sp: ax.barh(i,(D(b)-D(a)).days,left=md.date2num(D(a)),height=.45,color=BL)
for d in pd.to_datetime(['2024-09-12','2024-09-18','2024-10-03','2024-10-05','2024-10-15','2024-11-05','2024-11-06']): ax.plot(md.date2num(d),0,'|',color='white',ms=9,mew=2)
ax.plot(md.date2num(M.date),[-.75]*len(M),'v',color=OR,ms=7); ax.text(md.date2num(D('2024-12-02')),-.75,'matches',color=INK,va='center')
ax.set_yticks(range(len(rows)),[r[0] for r in rows]); ax.invert_yaxis(); ax.xaxis_date(); ax.xaxis.set_major_formatter(md.DateFormatter('%b')); ax.xaxis.set_major_locator(md.MonthLocator()); ax.grid(axis='y',visible=False); save('f1_availability')
# 2 heatmap
h = c.execute(f"select dow,hod::int//1 h,hour(slot) hh,sum(dist_m)/sum(time_s)*3.6 v from {P} where not is_tram and month(day)>=9 and holiday=0 and not is_match and hour(slot)>=6 group by all").df()
h = c.execute(f"select dow,hour(slot) h,sum(dist_m)/sum(time_s)*3.6 v from {P} where not is_tram and month(day)>=9 and holiday=0 and not is_match and hour(slot)>=6 group by all").df().pivot(index='dow',columns='h',values='v').loc[[1,2,3,4,5,6,0]]
fig, ax = plt.subplots(figsize=(8,2.9)); cm = LinearSegmentedColormap.from_list('b',['#0d366b',BL,'#cde2fb'])
im = ax.imshow(h,cmap=cm,aspect='auto'); ax.set_xticks(range(h.shape[1]),h.columns); ax.set_yticks(range(7),['Mon','Tue','Wed','Thu','Fri','Sat','Sun']); ax.grid(False); ax.set_xlabel('Hour of day (local)')
for i in range(7):
    for j in range(h.shape[1]): ax.text(j,i,f'{h.values[i,j]:.0f}',ha='center',va='center',fontsize=7.5,color='white' if h.values[i,j]<17 else INK)
plt.colorbar(im,label='km/h',pad=.02); save('f2_heatmap'); h.to_csv(OUT/'fig_heatmap.csv')
# 3 vodafone detection
v = c.execute(f"select tl::date d,max(idx) pk from '{p(INT/'luz5.parquet')}' group by 1 order by 1").df(); v['d']=pd.to_datetime(v.d); m=v.d.isin(M.date)
fig, ax = plt.subplots(figsize=(8,2.7)); ax.bar(v.d[~m],v.pk[~m]/1000,color=GR,width=.8,label='Other days'); ax.bar(v.d[m],v.pk[m]/1000,color=OR,width=1.4,label='Match at Luz')
ax.set_ylabel('Daily peak index (thousands)'); ax.xaxis.set_major_formatter(md.DateFormatter('%b')); ax.xaxis.set_major_locator(md.MonthLocator()); ax.legend(loc='upper center',ncol=2,bbox_to_anchor=(.5,1.17)); ax.grid(axis='x',visible=False); save('f3_vodafone')
# 4 profile
pr = pd.read_csv(OUT/'a_profile.csv'); a=pr[pr.meci]; b=pr[~pr.meci]
fig, ax = plt.subplots(figsize=(8,3.5)); ax.fill_between(b.h,b.iloc[:,5],b.iloc[:,6],color=GR,alpha=.45,lw=0,label='Placebo days, 95% range'); ax.plot(b.h,b['mean'],color=MUT,lw=1.5,label='Placebo mean')
ax.plot(a.h,a['mean'],color=OR,lw=2,marker='o',ms=5,label='12 matches, mean'); ax.axvline(0,color=MUT,lw=1,ls='--'); ax.text(.08,12,'kick-off',color=MUT); ax.axhline(0,color=MUT,lw=.8)
ax.set_xlabel('Hours from kick-off (30-minute windows, window start)'); ax.set_ylabel('Speed change (%)'); ax.legend(loc='lower left'); save('f4_profile')
# 5 forest
R = pd.read_csv(OUT/'a_match_effects.csv',parse_dates=['date']); rob = {}
fig, axs = plt.subplots(1,2,figsize=(8.2,4),sharey=True)
lab = [f"{d:%d %b} {o}" for d,o in zip(M.date,M.opponent)]
for ax,w,t in zip(axs,(ARR,DEP),('Arrival: -2 h to kick-off','Departure: +1.5 h to +3.5 h')):
    g=R[R.win==w].set_index('date').loc[M.date]; y=np.arange(12)
    ax.hlines(y,0,g['did'],color=GR,lw=2); ax.plot(g['did'],y,'o',color=OR,ms=8,label='DiD (vs 4-8 km)'); ax.plot(g.naive,y,'D',color=BL,ms=6,mfc='none',mew=1.6,label='Without control zone')
    ax.axvline(0,color=MUT,lw=1); ax.set_title(t,fontsize=10,loc='left'); ax.set_xlabel('Speed change (%)'); ax.set_yticks(y,lab)
axs[0].invert_yaxis(); hd,lb=axs[0].get_legend_handles_labels(); fig.legend(hd,lb,loc='upper center',ncol=2,bbox_to_anchor=(.55,1.05)); save('f5_matches')
# 6 rings
g = pd.read_csv(OUT/'a_rings.csv'); o=['0-500','500-1000','1000-1500','1500-2000','2000-3000','3000-4000']; q=g.pivot_table(index='ring',columns='win',values='did').loc[o]; x=np.arange(6)
fig, ax = plt.subplots(figsize=(7.2,3.1)); ax.bar(x-.2,q[ARR],.38,color=BL,label='Arrival'); ax.bar(x+.2,q[DEP],.38,color=OR,label='Departure')
for k,w in ((-.2,ARR),(.2,DEP)):
    for i,z in enumerate(q[w]): ax.text(i+k,min(z,0)-2.6 if z<0 else z+.6,f'{z:.0f}',ha='center',fontsize=8.5)
ax.axhline(0,color=MUT,lw=.8); ax.set_xticks(x,['0-0.5','0.5-1','1-1.5','1.5-2','2-3','3-4']); ax.set_xlabel('Distance from stadium (km)'); ax.set_ylabel('Speed change (%)'); ax.grid(axis='x',visible=False); ax.legend(loc='lower right'); ax.set_ylim(-46,6); save('f6_rings')
# 7 routes
g = pd.read_csv(OUT/'a_routes.csv',dtype={'route':str}); g=g[g.meciuri>=8]; q=g.pivot_table(index='route',columns='win',values='min_pierdute'); q=q.dropna().assign(t=lambda d:d.sum(axis=1)).sort_values('t').tail(10); q.to_csv(OUT/'fig_routes.csv')
fig, ax = plt.subplots(figsize=(7.2,3.3)); ax.barh(q.index,q[ARR],color=BL,height=.6,label='Arrival',edgecolor='white',lw=1.5); ax.barh(q.index,q[DEP],left=q[ARR],color=OR,height=.6,label='Departure',edgecolor='white',lw=1.5)
for i,t in enumerate(q.t): ax.text(t+1.5,i,f'{t:.0f}',va='center',fontsize=9)
ax.set_xlabel('Vehicle-minutes lost per match within 1.5 km'); ax.grid(axis='y',visible=False); ax.legend(loc='lower right'); ax.set_ylabel('Route'); save('f7_routes')
# 8 map: departure, observed vs expected pace per 500 m cell, 12 matches
lx,ly=(LUZ[1]-LON0)*KX,(LUZ[0]-LAT0)*KY
alv = ['2024-08-09','2024-08-31','2024-09-17','2024-09-22','2024-10-05','2024-10-29','2024-11-01','2024-11-05','2024-11-22','2024-11-26','2024-11-30']
c.register('mm',M[['date','kickoff']].assign(kickoff=M.kickoff.astype(str))); c.execute("create table mt as select date::date d,(strftime(date,'%Y-%m-%d')||' '||kickoff)::timestamp ko from mm")
g = c.execute(f"""with k as (select * from {P} where not is_tram and dist_luz<3500 and gps_cov>=.7 and holiday=0 and bin>=0),
  o as (select mt.d,k.route,k.did,k.bin,k.slot,date_diff('minute',mt.ko,k.slot) e,k.dist_m,k.time_s,k.x,k.y from k join mt on k.day=mt.d where date_diff('minute',mt.ko,k.slot) between 90 and 209),
  b as (select mt.d,k.route,k.did,k.bin,hour(k.slot)*60+minute(k.slot) mn,sum(time_s) t,sum(dist_m) s from k join mt on k.day<>mt.d and dayofweek(k.day)=dayofweek(mt.d) and abs(k.day-mt.d)<=28 and (month(k.day)=8)=(month(mt.d)=8)
     where k.day not in (select d from mt) and k.day::varchar not in {tuple(alv)} group by all having sum(dist_m)>300)
  select floor(x/300)::int cx,floor(y/300)::int cy,sum(o.time_s) tm,sum(o.dist_m*b.t/b.s) ex,count(distinct o.d) nd from o join b on o.d=b.d and o.route=b.route and o.did=b.did and o.bin=b.bin and hour(o.slot)*60+minute(o.slot)=b.mn group by 1,2""").df()
g=g[(g.nd>=6)&(g.tm>1200)]; g['e']=(g.ex/g.tm-1)*100; g['X']=((g.cx+.5)*300-lx)/1000; g['Y']=((g.cy+.5)*300-ly)/1000
dv = LinearSegmentedColormap.from_list('d',[OR,'#f0c3ac','#f0efec','#a9cbf2',BL])
fig, ax = plt.subplots(figsize=(6.6,5.6)); s=ax.scatter(g.X,g.Y,c=g.e,cmap=dv,norm=TwoSlopeNorm(0,-50,50),s=85,marker='s',edgecolor='white',lw=.6)
for r in (.5,1,1.5): ax.add_patch(plt.Circle((0,0),r,fill=False,color=MUT,lw=.9,ls='--')); ax.text(0,r+.04,f'{r:g} km',ha='center',fontsize=8,color=MUT)
ax.plot(0,0,'*',ms=16,color=INK); ax.set_aspect('equal'); ax.set_xlabel('km east of the stadium'); ax.set_ylabel('km north of the stadium'); plt.colorbar(s,label='Speed vs. expected (%)',shrink=.75); save('f8_map'); print('map cells',len(g))
# 9 routes 767 / 750 literal
L = pd.read_csv(OUT/'a_767_750.csv'); L['m']=L.m.astype(str).str[:10]; fig, axs = plt.subplots(2,2,figsize=(8.2,4.6),sharey='row')
for j,w in enumerate(('1 sosire','2 plecare')):
    for i,r in enumerate((767,750)):
        ax=axs[i,j]; q=L[(L.route.astype(int)==r)&(L.w==w)]; x=np.arange(len(q))
        for k,(cc,col,lb) in enumerate((('inainte',GR,'Week before'),('meci',OR,'Match day'),('dupa','#8f8e88','Week after'))):
            ax.bar(x+(k-1)*.27,q[cc],.25,color=col,label=lb)
            for xx,z in zip(x,q[cc]): ax.text(xx+(k-1)*.27,z+.3,f'{z:.0f}',ha='center',fontsize=7.5)
        ax.set_xticks(x,['2 Oct','10 Nov','23 Nov']); ax.grid(axis='x',visible=False); ax.set_title(f"Route {r}, {'arrival' if j==0 else 'departure'}",fontsize=10,loc='left'); ax.set_ylabel('km/h' if j==0 else '')
hd,lb=axs[0,0].get_legend_handles_labels(); fig.legend(hd,lb,loc='upper center',ncol=3,bbox_to_anchor=(.53,1.05)); save('f9_routes_weeks')
# 10 long events
pf=pd.read_csv(OUT/'b_profile.csv'); fig, axs = plt.subplots(1,3,figsize=(8.6,2.9),sharey=True)
for ax,n,t in zip(axs,('Web Summit, baza doar dupa 25 nov','Feira da Luz, weekend (15-29 sept) vs 6-26 oct','MEO Kalorama (29-31 aug)'),('Web Summit','Feira da Luz, weekends','MEO Kalorama')):
    q=pf[pf.ev==n].dropna(); ax.bar(q.h,q.efect,color=[OR if z<0 else BL for z in q.efect],width=.8); ax.axhline(0,color=MUT,lw=.8); ax.set_title(t,fontsize=10,loc='left'); ax.set_xlabel('Hour of day'); ax.grid(axis='x',visible=False)
axs[0].set_ylabel('Speed change (%)'); save('f10_long')
# 11 models
T=pd.read_csv(OUT/'c_T2.csv'); nm={'Istoric +tip zi+ora':'Historical mean','RandomForest B':'Random Forest + match calendar','GradBoost A':'Boosting, no event data (A)','GradBoost B':'Boosting + match calendar (B)','GradBoost C':'B + Vodafone + Waze (C)'}
fig, axs = plt.subplots(1,2,figsize=(8.2,2.9),sharey=True)
for ax,z,t in zip(axs,('sosire <1.5km','plecare <1.5km'),('Arrival, <1.5 km','Departure, <1.5 km')):
    q=T[T.zona==z].set_index('model').loc[list(nm)].MAE; col=[GR,GR,GR,OR,GR]; ax.barh([nm[k] for k in nm],q,color=col,height=.6)
    for i,k in enumerate(q): ax.text(k+.06,i,f'{k:.2f}',va='center',fontsize=9)
    ax.set_title(t,fontsize=10,loc='left'); ax.set_xlabel('MAE (km/h)'); ax.set_xlim(0,6.3); ax.grid(axis='y',visible=False)
axs[0].invert_yaxis(); save('f11_models')
g=pd.read_csv(OUT/'c_T2_by_match.csv',parse_dates=['d']); fig, ax=plt.subplots(figsize=(7.4,3.6)); y=np.arange(12); ax.hlines(y,g['GradBoost B'],g['Istoric +tip zi+ora'],color=GR,lw=2)
ax.plot(g['Istoric +tip zi+ora'],y,'o',color=MUT,ms=8,label='Historical mean'); ax.plot(g['GradBoost B'],y,'o',color=OR,ms=8,label='Boosting + match calendar'); ax.set_yticks(y,lab); ax.invert_yaxis(); ax.set_xlabel('MAE on the unseen match, departure <1.5 km (km/h)'); ax.set_xlim(0,7.2); ax.legend(loc='lower left'); save('f12_by_match')
