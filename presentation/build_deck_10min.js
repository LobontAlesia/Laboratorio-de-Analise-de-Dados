// 10-minute version (2 speakers). Rebuild: node presentation/build_deck_10min.js  (pptxgenjs on NODE_PATH, SKILL = pptx skill dir)
const fs=require('fs'),path=require('path'),P=require('pptxgenjs');
const {applyTheme}=require(process.env.SKILL+'/scripts/apply_theme.js');
const R=path.join(__dirname,'..'), OUT=path.join(__dirname,'Carris_Events_Presentation_Modeling_10min.pptx');
const csv=f=>{const L=fs.readFileSync(path.join(R,'outputs',f),'utf8').trim().split(/\r?\n/).map(l=>{const o=[];let c='',q=false;for(const ch of l){if(ch==='"')q=!q;else if(ch===','&&!q){o.push(c);c=''}else c+=ch}o.push(c);return o});return L.slice(1).map(r=>Object.fromEntries(L[0].map((h,i)=>[h,r[i]])))};
const T={name:'Carris Events',headFontFace:'Calibri',bodyFontFace:'Calibri',colors:{dk1:'1B262C',lt1:'FFFFFF',dk2:'55626A',lt2:'F0F3F4',accent1:'E8622C',accent2:'2A6FC9',accent3:'FFC72C',accent4:'A9B4BA',accent5:'17805F',accent6:'7A4FA3',hlink:'2A6FC9',folHlink:'7A4FA3'}};
const p=new P();p.layout='LAYOUT_WIDE';p.theme={headFontFace:T.headFontFace,bodyFontFace:T.bodyFontFace};p.title='Impact of Events on the Commercial Speed of Carris Buses';p.author='Alesia Lobont, Alexia Ilia';
const C=p.SchemeColor,INK=C.text1,MUT=C.text2,BG=C.background1,LT=C.background2,OR=C.accent1,BL=C.accent2,YE=C.accent3,GR=C.accent4,GN=C.accent5;
const ph=(name,type,o,text='')=>({placeholder:{options:{name,type,margin:0,...o},text}});
p.defineSlideMaster({title:'Content',background:{color:BG},margin:[.5,.6,.6,.6],objects:[
 {text:{text:'Impact of Events on the Commercial Speed of Carris Buses',options:{x:.6,y:7.02,w:8,h:.3,fontSize:10,color:MUT,margin:0,isTextBox:true}}},
 ph('title','title',{x:.6,y:.42,w:12.13,h:.95,fontSize:30,bold:true,color:INK,align:'left',valign:'top'}),
 ],slideNumber:{x:12.1,y:7.02,w:.63,h:.3,fontSize:10,color:MUT,align:'right',margin:0}});
p.defineSlideMaster({title:'Dark',background:{color:INK},objects:[
 ph('title','title',{x:.8,y:1.3,w:8.2,h:2.3,fontSize:42,bold:true,color:BG,align:'left',valign:'bottom'}),
 ph('body','body',{x:.8,y:3.85,w:8.2,h:1.6,fontSize:20,color:YE,align:'left',valign:'top'})]});
p.defineSlideMaster({title:'Closing',background:{color:INK},objects:[ph('title','title',{x:.8,y:.55,w:11.7,h:1.1,fontSize:34,bold:true,color:BG,align:'left',valign:'top'})]});
let sec,n=0,s;
const section=t=>{sec=t;p.addSection({title:t})};
const slide=t=>{s=p.addSlide({masterName:'Content',sectionTitle:sec});s.addText(t,{placeholder:'title'});return s};
const tx=(t,x,y,w,h,o={})=>s.addText(t,{x,y,w,h,margin:0,fontSize:16,color:INK,valign:'top',isTextBox:true,objectName:'Text '+(++n),...o});
const box=(x,y,w,h,fill=LT)=>s.addShape('roundRect',{x,y,w,h,rectRadius:.08,fill:{color:fill},line:{color:fill,width:0},objectName:'Card '+(++n)});
const card=(x,y,w,h,head,body,o={})=>{box(x,y,w,h);tx(head,x+.25,y+.2,w-.5,.38,{fontSize:o.hs||19,bold:true});tx(body,x+.25,y+.68,w-.5,h-.8,{fontSize:o.bs||16,paraSpaceAfter:5})};
const bl=a=>a.map((t,i)=>({text:t,options:{bullet:{indent:14},breakLine:i<a.length-1}}));
const arrow=(x,y,w)=>s.addShape('rightArrow',{x,y,w,h:.3,fill:{color:MUT},line:{color:MUT,width:0},objectName:'Arrow '+(++n)});
const circ=(x,y,d,fill,o={})=>s.addShape('ellipse',{x,y,w:d,h:d,fill:{color:fill,transparency:o.t||0},line:{color:o.l||fill,width:o.lw||0},objectName:'Circle '+(++n)});
const badge=(t,x,y,f=INK,c=BG)=>s.addText(t,{shape:'ellipse',x,y,w:.5,h:.5,fill:{color:f},color:c,bold:true,fontSize:16,align:'center',valign:'middle',margin:0,objectName:'Badge '+(++n)});
const stat=(v,l,x,y,w,c=OR,sz=54)=>{tx(v,x,y,w,.9,{fontSize:sz,bold:true,color:c,valign:'middle'});tx(l,x,y+.95,w,.95,{fontSize:15,color:MUT})};
const ax=()=>({catAxisLabelFontFace:'+mn-lt',valAxisLabelFontFace:'+mn-lt',dataLabelFontFace:'+mn-lt',legendFontFace:'+mn-lt',catAxisTitleFontFace:'+mn-lt',valAxisTitleFontFace:'+mn-lt',catAxisLabelColor:MUT,valAxisLabelColor:MUT,catAxisLabelFontSize:13,valAxisLabelFontSize:13,dataLabelColor:INK,dataLabelFontSize:13,legendFontSize:14,legendColor:INK,legendPos:'t',valGridLine:{color:'E3E8EA',size:.75},catGridLine:{style:'none'},catAxisTitleColor:MUT,valAxisTitleColor:MUT,catAxisTitleFontSize:13,valAxisTitleFontSize:13});
const ttl=t=>({showTitle:true,titleFontSize:14,titleColor:MUT,titleFontFace:'+mn-lt',title:t});
const r1=x=>Math.round(+x*10)/10, r2=x=>Math.round(+x*100)/100;
const who=(name,min)=>`[${name} · about ${min}]\n`;

// ===== Speaker 1: Alesia (slides 1–5, about 5 min)
section('Introduction');
s=p.addSlide({masterName:'Dark',sectionTitle:sec});
s.addText('Impact of Events on the Commercial Speed of Carris Buses',{placeholder:'title'});
s.addText([{text:'Modelling phase: what we built, how we tested it, what we found',options:{breakLine:true}},{text:'LxDataLab challenge 04_23 · CRISP-DM',options:{color:GR,fontSize:17}}],{placeholder:'body'});
tx('Alesia Lobont  ·  Alexia Ilia',.8,6.1,8,.4,{fontSize:18,color:BG});tx('November 2026',.8,6.5,8,.35,{fontSize:15,color:GR});
[[3.6,82],[2.5,62],[1.4,20]].forEach(a=>circ(10.9-a[0]/2,3.75-a[0]/2,a[0],OR,{t:a[1]}));circ(10.75,3.6,.3,YE);
s.addNotes(who('Alesia','20 seconds')+'Hello. I am Alesia and this is Alexia. Our question is simple: when there is a big event in Lisbon, like a football match at the Luz stadium, how much slower are the Carris buses? Today we show the modelling part: what models we built, how we tested them, and what we found. I start with the data and the method, and Alexia shows the results.');

slide('Our answer in three numbers');
stat('−10%','slower in the 2 hours before the match',.6,1.6,3.7);stat('−21%','slower in the 2 hours after the match',4.8,1.6,3.7);stat('−28%','less prediction error when the model knows the match dates',9.0,1.6,3.7,BL);
tx('Buses within 1.5 km of the Luz stadium, 12 football matches, August–November 2024',.6,3.55,12,.3,{fontSize:14,color:MUT});
card(.6,4.2,5.9,2.45,'What the challenge asked',bl(['Are buses slower on match days than on normal days?','What about long events, like Web Summit?']));
card(6.83,4.2,5.9,2.45,'What counts as success',bl(['The effect is real, not luck','We can say where and when it happens','The model predicts better than a simple average']));

section('Data and method');
slide('From bus GPS to one clean table');
[['40 M','GPS positions of Carris buses, Aug–Nov 2024'],['Clean','remove duplicates, fix the time zone'],['Map','put each point on its bus route'],['Add context','crowds, traffic jams, road closures, weather'],['10.9 M','rows: route × 500 m piece × 30 min']].forEach((a,i)=>{const x=.6+i*2.49;box(x,1.5,2.17,1.9,i==4?INK:LT);tx(a[0],x+.15,1.65,1.87,.45,{fontSize:21,bold:true,color:i==4?YE:INK});tx(a[1],x+.15,2.15,1.87,1.15,{fontSize:14,color:i==4?BG:INK});if(i<4)arrow(x+2.2,2.3,.26)});
box(.6,3.85,5.9,2.8,INK);tx('Bus speed',.85,4.05,5.4,.4,{fontSize:19,bold:true,color:BG});
tx('speed = total distance / total time',.85,4.6,5.4,.5,{fontSize:24,bold:true,color:YE});
tx('Time at bus stops is included, because it is part of the real trip. Waiting at the end of the line is not.',.85,5.3,5.4,1.2,{fontSize:15,color:BG});
card(6.83,3.85,5.9,2.8,'Problems we had to handle',bl(['Waze traffic data is broken in October: we left it empty, not zero','Road closure data (EMEL) stops on 17 October','Some days have no bus data at all']));

slide('Two questions, two kinds of model');
[[.6,OR,'1','Measure the effect','How much slower because of the match?',['Compare match days with normal days','Compare near the stadium with far away','Check with fake "match days"'],'Result: % change in speed'],[6.83,BL,'2','Predict the speed','Can a model predict the speed at the next match?',['Start from a simple average','Then Random Forest and Gradient Boosting','Test only on matches the model never saw'],'Result: speed in km/h, and its error']].forEach(a=>{box(a[0],1.5,5.9,3.75);badge(a[2],a[0]+.25,1.72,a[1]);tx(a[3],a[0]+.9,1.75,4.7,.45,{fontSize:23,bold:true});tx(a[4],a[0]+.25,2.45,5.4,.4,{fontSize:17,italic:true,color:MUT});tx(bl(a[5]),a[0]+.25,3.0,5.4,1.4,{fontSize:17,paraSpaceAfter:6});tx(a[6],a[0]+.25,4.65,5.4,.4,{bold:true,color:a[1]})});
tx('Our four hypotheses',.6,5.5,6,.35,{fontSize:15,bold:true,color:MUT});
[['H1','Buses slow down before and after'],['H2','Bigger crowd, bigger slowdown'],['H3','Slowdown is smaller far away'],['H4','Long events look different']].forEach((a,i)=>{const x=.6+i*3.1;badge(a[0],x,5.95,INK,YE);tx(a[1],x+.62,5.95,2.35,.5,{fontSize:15,valign:'middle'})});

const ex=csv('a_match_effects.csv').find(r=>r.date==='2024-11-10'&&r.win.startsWith('plecare')),nv=r1(-ex.naive),fr=r1(((1+ex.naive/100)/(1+ex.did/100)-1)*100),eff=r1(-ex.did);
slide('How we measure the effect: three steps');
[['1','Compare with normal days','Same bus route, same 500 m piece, same hour, same weekday, but no match.',OR],['2','Remove city traffic','If the whole city is slow that evening, a zone 4–8 km away is slow too. We take that out.',BL],['3','Check it is not luck','We repeat the same steps on 5,000 random groups of normal days. There the result should be about 0.',GN]].forEach((a,i)=>{const x=.6+i*4.14;box(x,1.5,3.85,2.75);badge(a[0],x+.25,1.7,a[3]);tx(a[1],x+.9,1.7,2.8,.5,{fontSize:19,bold:true,valign:'middle'});tx(a[2],x+.25,2.4,3.4,1.75,{fontSize:18});if(i<2)arrow(x+3.88,2.72,.23)});
tx('Example: Benfica – FC Porto, 10 November, after the match',.6,4.6,8,.4,{fontSize:18,bold:true});
[['Near the stadium (< 1.5 km)',nv+'% slower',INK],['Far zone (4–8 km)',Math.abs(fr)+'% '+(fr>0?'faster':'slower'),INK],['Effect of the match','−'+eff+'%',OR]].forEach((a,i)=>{const x=.6+i*4.14;box(x,5.1,3.85,1.55,i==2?INK:LT);tx(a[0],x+.25,5.22,3.4,.35,{fontSize:15,color:i==2?BG:MUT});tx(a[1],x+.25,5.6,3.4,.85,{fontSize:34,bold:true,color:i==2?YE:a[2],valign:'middle'})});

// ===== Speaker 2: Alexia (slides 6–12, about 5.5 min)
section('Results');
const prof=csv('a_profile.csv'),pm=prof.filter(r=>r.meci==='True'),pp=prof.filter(r=>r.meci==='False');
slide('Buses slow down twice: before and, more, after the match');
s.addChart('line',[{name:'Match days (12)',labels:pm.map(r=>(+r.h>0?'+':'')+(+r.h)),values:pm.map(r=>r1(r.mean))},{name:'Normal days (check)',labels:pm.map(r=>''+r.h),values:pp.map(r=>r1(r.mean))}],{x:.5,y:1.4,w:8.6,h:5.45,...ax(),chartColors:[OR,GR],lineSize:3,lineDataSymbolSize:7,showLegend:true,valAxisMinVal:-35,valAxisMaxVal:10,valAxisMajorUnit:5,showCatAxisTitle:true,catAxisTitle:'Hours from the start of the match',...ttl('Change in bus speed, %'),catAxisLabelPos:'low',altText:'Change in bus speed around kick-off for match days and normal days'});
[['−10%','before the match (people arrive)',BL],['−21%','after the match (people leave)',OR],['12 / 12','matches slower after the game',GN]].forEach((a,i)=>{const y=1.5+i*1.45;tx(a[0],9.45,y,3.3,.7,{fontSize:38,bold:true,color:a[2],valign:'middle'});tx(a[1],9.45,y+.72,3.3,.5,{fontSize:15,color:MUT})});
tx([{text:'H1 confirmed',options:{bold:true,color:GN,breakLine:true}},{text:'On normal days the line stays near 0, so the drop is not luck.'}],9.45,5.85,3.3,1,{fontSize:15});

const rg=csv('a_rings.csv'),rk=['0-500','500-1000','1000-1500','1500-2000','2000-3000','3000-4000'],rl=['0–0.5','0.5–1','1–1.5','1.5–2','2–3','3–4'];const rmean=w=>rk.map(k=>{const v=rg.filter(r=>r.ring===k&&r.win.startsWith(w)&&r.did!=='').map(r=>+r.did);return Math.round(v.reduce((a,b)=>a+b)/v.length)||0});
slide('The closer to the stadium, the slower the bus');
s.addChart('bar',[{name:'Before the match',labels:rl,values:rmean('sosire')},{name:'After the match',labels:rl,values:rmean('plecare')}],{x:.5,y:1.4,w:7.6,h:5.45,...ax(),chartColors:[BL,OR],barGapWidthPct:45,showLegend:true,showValue:true,dataLabelPosition:'outEnd',dataLabelFormatCode:'0;−0;0',valAxisMinVal:-45,valAxisMaxVal:10,valAxisMajorUnit:5,catAxisLabelPos:'low',showCatAxisTitle:true,catAxisTitle:'Distance from the stadium, km',...ttl('Change in bus speed, %'),altText:'Mean effect by distance from the stadium'});
card(8.45,1.5,4.28,2.45,'H3 confirmed',[{text:'Up to −40% right next to the stadium. After 2 km there is almost no effect.'}],{bs:16});
card(8.45,4.2,4.28,2.45,'H2 not confirmed',[{text:'A bigger crowd did not clearly mean a bigger slowdown. Our 12 matches had similar crowds.'}],{bs:16});

slide('Long events: Web Summit slows buses all day');
s.addChart('bar',[{name:'Effect',labels:['MEO Kalorama','Feira da Luz, working days','Feira da Luz, weekends','Web Summit'],values:[2.0,-5.1,-15.0,-9.0]}],{x:.5,y:1.45,w:7.6,h:5.35,barDir:'bar',...ax(),chartColors:[OR],showLegend:false,showValue:true,dataLabelPosition:'outEnd',dataLabelFormatCode:'0.0;−0.0;0',valAxisMinVal:-20,valAxisMaxVal:5,valAxisMajorUnit:5,catAxisLabelPos:'low',barGapWidthPct:45,...ttl('Change in bus speed, %'),altText:'Effect of long events on bus speed'});
card(8.45,1.5,4.28,2.0,'Web Summit',[{text:'9–12% slower, most of the day. Clear result.'}],{bs:16});
card(8.45,3.75,4.28,1.35,'Feira da Luz',[{text:'Slower at weekends, but only 4 days.'}],{bs:16});
card(8.45,5.35,4.28,1.3,'MEO Kalorama',[{text:'No clear effect.'}],{bs:16});

slide('Prediction: what the model knows and how we test it');
[['A','Normal day info','route, place, hour, weekday, weather, past average speed',GR,INK],['B','A + match dates','is there a match? how many minutes to kick-off?',OR,BG],['C','B + live data','crowd from phones (Vodafone), traffic jams (Waze)',BL,BG]].forEach((a,i)=>{const y=1.5+i*1.4;box(.6,y,7.2,1.2);badge(a[0],.85,y+.35,a[3],a[4]);tx(a[1],1.6,y+.15,6,.4,{fontSize:19,bold:true});tx(a[2],1.6,y+.6,6,.45,{fontSize:15,color:MUT})});
tx([{text:'A → B',options:{bold:true,color:OR}},{text:' shows what match dates add.   '},{text:'B → C',options:{bold:true,color:BL}},{text:' shows what live data adds.'}],.6,5.85,7.2,.8,{fontSize:16});
box(8.15,1.5,4.58,5.15);tx('How we test',8.4,1.7,4.1,.4,{fontSize:19,bold:true});
tx('Hide one match (and 3 days around it). Train on the rest. Predict the hidden match. Repeat for all 12.',8.4,2.2,4.1,1.3,{fontSize:16});
for(let r=0;r<3;r++){const t=[2,6,10][r];for(let i=0;i<13;i++){const k=Math.abs(i-t);s.addShape('rect',{x:8.4+i*.315,y:3.65+r*.42,w:.27,h:.3,fill:{color:k==0?OR:k<=1?BG:GR},line:{color:k==0?OR:GR,width:.75,dashType:k==1?'dash':'solid'},objectName:'Day '+(++n)})}}
tx([{text:'■ ',options:{color:GR}},{text:'train   '},{text:'■ ',options:{color:OR}},{text:'hidden match'}],8.4,5.0,4.1,.35,{fontSize:14});
tx('Error = average difference between predicted and real speed, in km/h (MAE). Lower is better.',8.4,5.5,4.1,1,{fontSize:14,color:MUT});

// parameters as in src/08_models.py
slide('Model building and parameters');
tx('Three approaches to predicting commercial bus speed',.6,1.25,12,.4,{fontSize:17,italic:true,color:MUT});
[['1','Historical mean','Baseline',GR,INK,['Past speed for the same route, direction, 500 m piece, day type and half hour','Only training days without a match','The reference every model must beat']],
 ['2','Random Forest','Feature set B',BL,BG,['80 trees','Min. samples per leaf: 20','Max. features: 50%','Each tree sees 50% of the rows']],
 ['3','Gradient Boosting','Histogram version · sets A, B, C',OR,BG,['Up to 350 iterations, early stopping','Learning rate: 0.07','Max. leaves per tree: 63','Min. samples per leaf: 60','L2 regularisation: 1']]].forEach((a,i)=>{const x=.6+i*4.14;box(x,1.85,3.85,3.25);badge(a[0],x+.25,2.05,a[3],a[4]);tx(a[1],x+.9,2.02,2.8,.4,{fontSize:19,bold:true});tx(a[2],x+.9,2.42,2.8,.3,{fontSize:14,color:MUT});tx(bl(a[5]),x+.25,2.95,3.4,2.05,{fontSize:15,paraSpaceAfter:4})});
box(.6,5.35,12.13,1.3,INK);tx('Why tree-based models?',.85,5.5,3.2,.4,{fontSize:18,bold:true,color:YE});
tx(bl(['They capture non-linear effects and interactions, e.g. hour × distance to the stadium','Gradient Boosting handles missing values directly (Waze in October)','Parameters fixed before testing: no tuning, so the test stays honest']),4.2,5.47,8.3,1.1,{fontSize:15,color:BG,paraSpaceAfter:2});

const t2=csv('c_T2.csv'),ms=['Istoric +tip zi+ora','RandomForest B','GradBoost A','GradBoost B','GradBoost C'],get=z=>ms.map(m=>r2(t2.find(r=>r.zona.startsWith(z)&&r.model===m).MAE)),lab=['Simple average','Random Forest B','Boosting A','Boosting B','Boosting C'];
slide('Knowing the match dates makes the model 28% better');
s.addChart('bar',[{name:'Before the match',labels:lab,values:get('sosire')},{name:'After the match',labels:lab,values:get('plecare')}],{x:.5,y:1.4,w:8.6,h:5.45,...ax(),chartColors:[BL,OR],barGapWidthPct:45,showLegend:true,showValue:true,dataLabelPosition:'outEnd',dataLabelFormatCode:'0.00',valAxisMinVal:0,valAxisMaxVal:6,valAxisMajorUnit:1,...ttl('Error on matches the model never saw, km/h (lower is better)'),altText:'Prediction error by model'});
[['−28%','error after the match: Boosting A → B (only the match dates added)',OR],['12 / 12','matches where B beats the simple average',GN],['C ≈ B','live phone and traffic data add almost nothing',INK]].forEach((a,i)=>{const y=1.5+i*1.72;tx(a[0],9.4,y,3.33,.65,{fontSize:34,bold:true,color:a[2],valign:'middle'});tx(a[1],9.4,y+.68,3.33,.8,{fontSize:15,color:MUT})});

section('Conclusion');
s=p.addSlide({masterName:'Closing',sectionTitle:sec});s.addText('Matches slow buses near the stadium, and we can predict it',{placeholder:'title'});
[['H1','Slower before and after','yes'],['H2','Bigger crowd, bigger slowdown','no'],['H3','Smaller effect far away','yes'],['H4','Long events look different','yes']].forEach((a,i)=>{const y=2.0+i*.85;badge(a[0],.8,y,YE,INK);tx(a[1],1.5,y,4.2,.5,{fontSize:19,color:BG,valign:'middle'});tx(a[2],5.8,y,1.5,.5,{fontSize:19,bold:true,color:a[2]=='no'?OR:YE,valign:'middle'})});
[['−21%','after the match, at all 12 matches'],['−28%','prediction error with match dates'],['9–12%','slower during Web Summit']].forEach((a,i)=>{tx(a[0],8.6,1.85+i*1.3,4.1,.7,{fontSize:40,bold:true,color:YE,valign:'middle'});tx(a[1],8.6,2.55+i*1.3,4.1,.35,{fontSize:16,color:BG})});
tx('Limits: only 12 matches, missing traffic data in October, no model tuning',.8,5.75,11.7,.4,{fontSize:16,color:GR});tx('Thank you. Questions?',.8,6.4,8,.45,{fontSize:24,bold:true,color:BG});

// ---- speaker notes (simple English, with who speaks and how long)
const N=[
 null,
 who('Alesia','1 minute')+'Here is our answer in three numbers. First: in the two hours before the match, buses near the stadium are about 10 percent slower. Second: after the match, when everybody goes home, buses are about 21 percent slower. This is the biggest effect. Third: when our prediction model knows the match dates, its error after the match goes down by 28 percent. At the bottom you see what the challenge asked, and what we said success means before we started: the effect must be real and not luck, we must say where and when it happens, and the model must be better than a simple average. Now I explain how we got there.',
 who('Alesia','1 minute')+'First, the data. We had about 40 million GPS positions of Carris buses, from August to November 2024. We cleaned them: removed duplicates and fixed the time zone, because the data was in UTC. Then we put every point on its bus route. We added context: crowds from Vodafone phone data, traffic jams from Waze, road closures from EMEL, and weather. In the end we have one table: for each route, each 500 metre piece of road, and each half hour, the bus speed. Speed is total distance divided by total time, so stops are included. Two problems: Waze data is broken in October, so we left it empty and not zero, and EMEL data stops in mid October.',
 who('Alesia','1 minute')+'In modelling we have two different questions. Question one: how much slower were the buses because of the match? This is about measuring an effect. Question two: can a model predict the bus speed at the next match? This is about prediction. They need different tools. For the first we compare match days with normal days. For the second we use machine learning: a simple average as a starting point, then Random Forest and Gradient Boosting. Before we started, we wrote four hypotheses, H1 to H4. Alexia will come back to them at the end.',
 who('Alesia','1 minute 30')+'This is how we measure the effect, in three steps. Step one: we compare each match day with normal days. Same route, same 500 metre piece, same hour, same weekday, but no match. Step two: maybe the whole city is slow that evening, for example because of rain. So we also look at a zone 4 to 8 kilometres away, where the match has no effect, and we take that change out. Step three: we check it is not luck. We do exactly the same thing on 5000 random groups of normal days. There the result should be close to zero, and it is. Example: Benfica against Porto on 10 November. Near the stadium buses were '+nv+' percent slower than normal. The far zone was '+Math.abs(fr)+' percent '+(fr>0?'faster':'slower')+'. So the effect of the match is minus '+eff+' percent. Now Alexia shows the results.',
 who('Alexia','1 minute')+'Thank you. This chart shows bus speed around the match. Zero on the bottom is the start of the match. The orange line is the 12 match days. The grey line is normal days, our check, and it stays near zero. You see two drops. The first is before the match, when fans arrive: about minus 10 percent. The second, bigger, is after the match, when fans leave: about minus 21 percent. And after the match the buses were slower at all 12 matches. So H1 is confirmed.',
 who('Alexia','45 seconds')+'Here we look at distance from the stadium. Right next to the stadium, under 500 metres, buses are about 40 percent slower after the match. Then the effect gets smaller, and after 2 kilometres it is almost zero. So H3 is confirmed. H2 is not confirmed: a bigger crowd did not clearly give a bigger slowdown. But our 12 matches had similar crowds, so it is hard to see.',
 who('Alexia','45 seconds')+'The challenge also asked about long events. We used the same method. Web Summit made buses 9 to 12 percent slower, and not only for two hours, but for most of the day. This result is clear. Feira da Luz shows a slowdown at weekends, but only 4 days, so we are careful. MEO Kalorama shows no clear effect. So long events look different from matches, and H4 is confirmed.',
 who('Alexia','1 minute')+'Now prediction. We gave the model three levels of information. A: normal day information, like route, place, hour, weekday, weather and the past average speed. B: A plus the match dates. C: B plus live data, phone crowds and traffic jams. By comparing A and B we see what the match dates add. By comparing B and C we see what live data adds. How do we test? We hide one match and three days around it, train on the rest, and predict the hidden match. We repeat this for all 12 matches. So the model is always tested on a match it never saw. We measure the error in kilometres per hour: lower is better.',
 who('Alexia','45 seconds')+'These are the three approaches. First, the historical mean: the past speed on the same piece of road, at the same half hour and type of day. It is our baseline, so every model must beat it. Second, a Random Forest with 80 trees, using feature set B. Third, Gradient Boosting, which we trained on all three feature sets, A, B and C, to see what each kind of information adds. We chose trees because bus speed depends on combinations, like the hour and the distance to the stadium together, and boosting can work with missing data, which we have in October. We fixed all the parameters before testing and did not tune them, so the test on unseen matches stays honest.',
 who('Alexia','1 minute')+'Here are the errors. The orange bars are after the match. The simple average has the biggest error. Boosting A, without match dates, is better. Boosting B, with match dates, is the best: the error after the match goes from 4.6 to 3.3 kilometres per hour. That is 28 percent less, and the only change is the match dates. B is better than the simple average at all 12 matches. Model C, with live data, is not better than B. So the most useful information is simply knowing when the match is.',
 who('Alexia','45 seconds')+'To conclude. Buses near the stadium slow down before the match and even more after it, about 21 percent, at all 12 matches. The effect is local: after 2 kilometres it disappears. Long events like Web Summit slow buses for most of the day. And a model that knows the match dates predicts bus speed 28 percent better. Our limits: we only have 12 matches, some traffic data is missing in October, and we did not tune the models. Thank you. We are happy to take your questions.'];
p.slides.forEach((sl,i)=>{if(N[i])sl.addNotes(N[i])});
p.writeFile({fileName:OUT}).then(()=>applyTheme(OUT,T)).then(()=>console.log('ok'));
