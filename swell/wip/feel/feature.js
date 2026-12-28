/* ---- nothing in the way of playing: keys, buttons, coming straight in, and keeping what you just did ---- */
// letters play, unless they are being typed somewhere
const typing=t=>t.isContentEditable||t.tagName==='TEXTAREA'||t.tagName==='INPUT'&&!/^(range|checkbox|radio|button|file|submit)$/.test(t.type);
// The first controller of a visit shows what its buttons do, if nothing else is open. One that comes back, or comes while your hands are busy, changes nothing on the screen
const greet=()=>{if(!greet.met&&view_==='none'&&!rec&&!(inp&&P))panel('pad');else if(!rec)say('Controller connected.');greet.met=true};
// With the Instruments panel open, or a take on an instrument running, the drum and melody buttons play real instruments too: the one the band has, or the nearest to it. So all of it is remembered, recorded and kept
const insHand=()=>!!rec?.ins||view_==='play'&&!(keep&&P),insFor=id=>{const s=S.layers.find(l=>l.id===id)?.snd;return KIT[id].rows?'yard':typeof s==='string'&&insOf(s)?s:REAL[id]};
function pressIns(key,id,rows,v){letUp(key);ac();const k=insFor(id),bar=Math.floor(Math.max(0,pos())/16);if(KIT[id].rows){const p=id==='perc'?['low','high'][rows[0]]:id;need(wants('yard',[]),true).catch(()=>{});pluck('b'+key,{p},v,undefined,{k});held.set(key,{id,rows,t:ctx.currentTime,gates:[],notes:[],roll:true,ins:p})}
 else rows.forEach((r,j)=>pluck('b'+key+j,{m:pitch(S,{id},r,bar)},v*(rows.length>1?.85:1),undefined,{k}));cheer(id,rows,v)}
const letUp=key=>{for(const j of['',0,1,2])unpluck('b'+key+j)};

// Coming in: two bars of the song first, or straight in on the first beat of the section
const leadIn=()=>prefs.lead!==false,leadUI=()=>{for(const b of[$('lead'),$('plead')])b.setAttribute('aria-pressed',leadIn());$('leadN').textContent=leadIn()?'The song leads you in for two bars.':'It starts at once, on the first beat.'};
for(const k of['lead','plead'])$(k).onclick=()=>{prefs.lead=!leadIn();savePrefs();leadUI()};leadUI();
// What has to be there before the song can start under you: as for Play, what the first four bars need and nothing can stand in for. The rest follows while they play.
// With an input connected nothing may be made while you record, so there everything the section plays is made first
function rollNeeds(a,z){const all=wantsAt(S,a,z),near=inp?all.filter(j=>!j.alt&&!CASTS.has(j.key)):cover(wantsAt(S,a,Math.min(z,a+64))).filter(j=>!j.alt&&!CASTS.has(j.key)&&!standIn(j));need(once_([...near,...all]),true).catch(()=>{});return near}

// What is kept is fetched a few at a time, so that what someone is about to play can go to the front
const shelfQ=[];function fetchCasts(L,again,first){shelfQ.push(...L.map(j=>[j,again]));sooner(first);fetchNext()}
function sooner(first){if(!first||!shelfQ.length)return;const at=new Map(first.map((j,i)=>[j.key,i])),o=q=>at.get(q[0].key)??1e9;shelfQ.sort((a,b)=>o(a)-o(b))}
function fetchNext(){if(fetchNext.on||!shelfQ.length)return;const B=shelfQ.splice(0,8),by=new Map(B.map(([j,f])=>[j.key,f])),miss=j=>by.get(j.key)(j);fetchNext.on=true;const next=()=>{fetchNext.on=false;fetchNext()};try{shelf.take(B.map(q=>q[0]),miss,next)}catch{fetchNext.on=false;for(const[j]of B)miss(j);fetchNext()}}

/* keep what I just played */
// every run of the song, and when each of its bars was played: [bar, time]. The last few runs stay, because the good moment may lie before the last stop
const PASS=[],newRun=()=>{if(log.length||log.from)PASS.push(log);if(PASS.length>12)PASS.shift();return[]};
// the bars of a run, the first one too if the song was started in the middle of it
const barsOf=r=>r.from&&r[0]?.[0]!==r.from[0]?[r.from,...r]:r;
// The last thing your hands did, in the bars the song was in then. It begins after a rest of two bars, or where the song came from somewhere else.
// While a section goes round it is the whole round, so that the next one lands on it as another take
function lately(){if(!ctx||!MEM.length)return say('Play something first, then press this.');
 const now=ctx.currentTime,q=sd(S),N=MEM.filter(e=>e.t0<=now+.2).sort((a,b)=>a.t0-b.t0),last=N[N.length-1],R=[...PASS,log].filter(r=>r.ctx===ctx&&(r.length||r.from)),off=r=>r.end??(r===log&&P?1e9:0);if(!last)return say('Play something first, then press this.');
 const r=R.findLast(r=>last.t0>barsOf(r)[0][1]-4*q&&last.t0<off(r)+.05),quiet=2*240/S.bpm,back=(i,ok)=>{while(i>0&&N[i].t0-Math.max(...N.slice(Math.max(0,i-12),i).map(e=>e.t1??e.t0))<quiet&&ok(N[i-1]))i--;return i};
 let a,z,b,bar=240/S.bpm;const rings=e=>(e.t1??now)+(insOf(e.k)?.kit?.5:(insOf(e.k)?.rel||.2)*1.2);
 if(!r){// the song stood still: what was played begins where the playhead was
  const i=back(N.length-1,e=>!R.some(r=>e.t0>barsOf(r)[0][1]-4*q&&e.t0<off(r)+.05)),E=N.slice(i);a=clamp(Math.floor((E[0].at??cur)/16),0,S.bars-1);z=E[0].t0;b=a+Math.ceil((Math.max(...E.map(rings))-z)/bar)}
 else{const L=barsOf(r),of=t=>{let i=L.length-1;while(i>0&&L[i][1]>t+q/2)i--;return i},first=i=>{while(i>0&&L[i-1][0]===L[i][0]-1)i--;return i};let i=of(last.t0),j=first(i);
  const inside=(e,j,i)=>{const k=of(e.t0);return k>=j&&k<=i};
  // a last note on the first beat of the next round still belongs to the round before
  if(j&&last.t0<L[j][1]+4*q&&N.every(e=>of(e.t0)<j||e.t0<L[j][1]+4*q)&&N.some(e=>inside(e,first(j-1),j-1))){i=j-1;j=first(i)}
  const E=N.filter(e=>inside(e,j,i)),h=back(N.indexOf(E[E.length-1]),e=>inside(e,j,i)),X=N.slice(h).filter(e=>inside(e,j,i)),k=of(X[0].t0);let f=i;while(L[f+1]&&L[f+1][0]===L[f][0]+1)f++;
  const round=j&&L[j][0]<=L[j-1][0]?[L[j][0],L[j-1][0]+1]:L[f+1]&&L[f+1][0]<=L[f][0]?[L[f+1][0],L[f][0]+1]:loop&&L[i][0]>=loop[0]&&L[i][0]<loop[1]?[...loop]:null,m=round?j+round[0]-L[j][0]:-1;
  if(L[k+1]&&L[k+1][0]===L[k][0]+1)bar=L[k+1][1]-L[k][1];
  if(m>=j&&m<=k&&L[k][0]<round[1]){[a,b]=round;z=L[m][1]}
  else{a=L[k][0];z=L[k][1];b=a+Math.max(1,Math.ceil((Math.max(...X.map(rings))-z)/bar-.02));const e=L[of(X[X.length-1].t0)][0]+1,P_=bandFor(last.k)?.parts||[];
   // the ring of the last note gives way to a take that is already there. Most of a take played again is another take of it
   for(const p of P_)if(p.a>=e&&p.a<b)b=p.a;const o=P_.find(p=>p.a<=a&&p.b>=e&&p.a>=L[j][0]&&(e-a)*2>=p.b-p.a);if(o){z-=(a-o.a)*bar;a=o.a;b=o.b}}}
 b=Math.min(b,S.bars,a+Math.max(1,Math.floor(300/bar)));const band=bandFor(last.k);if(!band&&N_full())return;
 return land({a,b,t0:z+LOOK,bpm:240/bar,bar,ins:last.k,band:band?.id||null,mel:last.k!=='yard'&&last.k!=='under',g:{disconnect(){}}},b-a,false)}
const N_full=()=>{if(N()<16)return false;say('That’s the limit: 16 bands. Take one out first.');return true};
// The same for an input: the chosen section if the song has been there, and if not, the last one it went through
function caughtNear(){const was=arm,beat_=60/S.bpm,now=Math.min(ctx.currentTime-delay()-.03,log.end&&!P?log.end:1e9),L=log.filter(([,t])=>now-t>beat_);if(L.length&&!L.some(([b])=>b===arm.a)){let i=L.length-1;const q=Q.find(q=>L[i][0]>=q.a&&L[i][0]<q.b);while(q&&i&&L[i-1][0]===L[i][0]-1&&L[i-1][0]>=q.a)i--;if(q)arm={a:L[i][0],b:q.b}}const p=caught();arm=was;return p}

/* the first minutes */
// a tap on the shape plays the string under the finger, if it is let out there. So whoever taps about hears the song's own notes, and that a string gathered into the cord is silent
function tapped(a){if(rec||inp||a.shut||prefs.brush===false)return;const s=clamp(Math.floor(B(a.xs)*16),0,S.bars*16-1),c=s>>1;let b=null;for(const t of T_)if(t.e&&!S.layers[t.i].mute&&(!b||Math.abs(t.y-a.ys)<Math.abs(b.y-a.ys)))b=t;if(!b)return;const e=noteOn(b,s/16);
 if(e&&level(S,b.i,e.f??0,s)){sound(b,.8,{x:a.xs});if(green()&&!tapped.a){tapped.a=1;say('This string is let out here, so you hear it.')}}
 else if(!(tapped.n>1)){tapped.n=(tapped.n||0)+1;say(b.u<S.top[c]||b.u>=S.bot[c]?`These strings are gathered into the cord, so they are silent. Pull it ${b.i<S.spine?'up':'down'} to let them out.`:'This string is tied off here.')}}
// The first hint stays until somebody pulls a cord. It steps aside while something else is open, and while the song plays it says what to do next
let new_=null;const green=()=>!!new_&&new_===S.top.join()+S.bot.join(),RULE=[$('rule').innerHTML,'<b>Now pull a cord.</b>What you let out is heard<span>, what you gather in falls silent</span>.'];
function rule(){if(!new_)return;const on=green()&&view_==='none'&&zoom===1&&!rec&&!done&&!(P&&pos()>=12*16);if(document.body.classList.contains('fresh')!==on)document.body.classList.toggle('fresh',on);const t=RULE[P?1:0];if(rule.t!==t){rule.t=t;$('rule').innerHTML=t}clearTimeout(rule.w);if(P&&green())rule.w=setTimeout(rule,400)}
// what a first pull did, in words, once
function pulled(a){if(!new_||!a.base||!a.mode)return;const s=A=>A.reduce((x,y)=>x+y,0),d=(s(a.base)-s(S[a.e]))*(a.e==='top'?1:-1);if(Math.abs(d)<.5)return;new_=null;document.body.classList.remove('fresh');say(d>0?'Those strings are let out now, so you hear them in those bars.':'Those strings are gathered in now, so they are silent in those bars.')}
