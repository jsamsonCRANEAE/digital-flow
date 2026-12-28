/* ---- the chords: read and changed on the horizon ---- */
// Every bar has a chord of the key (rootAt). S.chords holds the bars that differ from the song's own four-bar pattern, and is not there at all while none does.
// The three notes of a chord of the key, its short name, and the same said aloud
const harT=d=>[0,2,4].map(i=>(S.key+SC[S.scale][(d+i)%7])%12),harQ=d=>{const[a,b,c]=harT(d);return(b-a+12)%12===3?(c-a+12)%12===6?2:1:0},harN=d=>KEYS[harT(d)[0]]+['','m','°'][harQ(d)],harSay=d=>KEYS[harT(d)[0]]+[' major',' minor',' diminished'][harQ(d)];
// How far a chord's notes have to move from the chord before: the fewest half steps in all that turn one into the other. That alone puts the choices in order
const harFar=(p,d)=>{const A=harT(p),B_=harT(d),m=(x,y)=>{const v=Math.abs(x-y)%12;return Math.min(v,12-v)};return Math.min(...[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]].map(o=>o.reduce((s,j,i)=>s+m(A[i],B_[j]),0)))};
const harAll=(s=S)=>Array.from({length:s.bars},(_,b)=>rootAt(s,b)),harWas=()=>JSON.stringify([S.chords||null,S.prog,S.bars]);
// the shortest round of chords that a run of bars repeats
const harRound=C=>{for(let n=1;n<C.length;n*=2)if(C.every((v,i)=>v===C[i%n]))return C.slice(0,n);return C};
function harPut(A){const p=PR[S.prog],o=A.map((v,b)=>v===p[b%4]?null:v);if(o.some(v=>v!=null))S.chords=o;else delete S.chords}
const harPat=(n,at=0)=>{const w=n.split(' ')[0],c=PR[n];return w==='Stay'?`Stay on ${harN(c[0])}`:`${w}: ${c.map(harN).join(' ')}`};
// A song made longer or shorter keeps its chords in whole four-bar rounds. Each section goes through its own from the start, again and again if it got longer
function harFit(n){if(!S.chords)return null;const o=[],k=S.bars/n,seen=new Map();for(let a=0;a<n;a+=4){const q=Q.find(q=>a*k>=q.a&&a*k<q.b)||Q[Q.length-1];if(!seen.has(q))seen.set(q,a);for(let j=0;j<4&&a+j<n;j++)o.push(rootAt(S,q.a+(a+j-seen.get(q))%(q.b-q.a)))}return o}
// Another shape writes other sections. Chords go along to the sections of the name they were written for, as loops do
function harFollow(Q0){if(!S.chords)return'';const by={},at={},was=harAll(),run=q=>harRound(was.slice(q.a,q.b)).join(),kept=new Set(),o=[];for(const q of Q0)(by[q.n]??=[]).push(q);
 for(const q of sections(S)){const A=by[q.n],i=at[q.n]=(at[q.n]??-1)+1,s=A?.[Math.min(i,A.length-1)];if(s)kept.add(run(s));for(let b=q.a;b<q.b;b++)o.push(s?was[s.a+(b-q.a)%(s.b-s.a)]:PR[S.prog][b%4])}
 const lost=[...new Set(Q0.filter(q=>S.chords.slice(q.a,q.b).some(v=>v!=null)&&!kept.has(run(q))).map(q=>q.n))];harPut(o);return lost.length?`The chords written for ${lost.join(' and ')} had no section to go to. Undo brings them back.`:'The chords went along to the sections they were written for.'}

/* the line itself */
const harE=$('harE'),harW=new Map(),harTw=(t,f='620 14px')=>{let w=harW.get(t+f);if(w==null)harW.set(t+f,w=tw(t,f));return w};document.fonts?.ready.then(()=>{harW.clear();dirty=true});
// a phone with a sound open has no room for it, and the loop comes first
function harH(){return view_==='edit'&&(H<560||W<480)?44:84}
let harR=[],harB=[],harAt=null,harBy=1,harS=null;const harNear=()=>{const pb=W/vb();return pb>=40||zoom>=15.9},harOpen=()=>$('harP').hidden?null:harAt;
function harMake(){const C=harAll(),names=JSON.stringify([C,S.key,S.scale,S.prog]),k=names+JSON.stringify(Q),o=$('prog'),v=S.chords?'':S.prog;if(harMake.k===k){if(o.value!==v)o.value=v;return}const had=harE.contains(document.activeElement)?document.activeElement.dataset:null;harMake.k=k;
 if(harMake.n!==names){harMake.n=names;$('harBs').innerHTML=C.map((d,b)=>`<button data-b="${b}" tabindex="-1" aria-label="Bar ${b+1}, ${harSay(d)}">${harN(d)}</button>`).join('');harB=[...$('harBs').children].map((el,b)=>({el,b,w:harTw(harN(C[b]))+7}));
  o.innerHTML=(v?'':'<option value="" disabled>Your own, bar by bar</option>')+Object.keys(PR).map(n=>`<option value="${n}">${harPat(n)}</option>`).join('');o.value=v}
 $('harRs').innerHTML=Q.map((q,i)=>{const r=harRound(C.slice(q.a,q.b));return`<button data-i="${i}" tabindex="-1" aria-label="Chords of ${q.n}, bars ${q.a+1} to ${q.b}: ${r.map(harSay).join(', ')}">${r.map(d=>`<span>${harN(d)}</span>`).join('')}</button>`}).join('');
 harR=[...$('harRs').children].map((el,i)=>{const r=harRound(C.slice(Q[i].a,Q[i].b)).map(d=>harTw(harN(d),'500 13px')+5);return{el,q:Q[i],n:r.length,first:r[0]+14,/* the last name may lean a little into the next section, whose own starts further in */all:r.reduce((a,b)=>a+b,6)-9}});harRow.k='';if(had){const e=had.b!=null?harB[had.b]?.el:harR[had.i]?.el;if(e){harRow(true,true);e.focus({preventScroll:true})}}
 if(harOpen()!=null)harAt<S.bars?harShow():shut()}
// where each name stands. Where time opens up around the playhead, the bars there get their names one by one and the round of that section makes way
function harRow(red,slid){if(red)harMake();const off=HZ<84;if(harE.hidden!==off)harE.hidden=off;if(off)return;const near=harNear(),bar=clamp(Math.floor(seen()/16),0,S.bars-1),now=Q.findIndex(q=>bar>=q.a&&bar<q.b),op=!near&&P&&lens.a>.2?now:-1,at=harOpen(),k=[near,bar,op,at,harBy].join();if(!slid&&!red&&k===harRow.k)return;harRow.k=k;
 const put=(o,css,cls)=>{if(o.k!==css+cls){o.k=css+cls;o.el.style.cssText=css;o.el.className=cls}},gone='visibility:hidden',hit=near&&at!=null?new Set(harHits(at,harBy)):null,f=document.activeElement,in_=harE.contains(f);let stop=null;
 // the name that sounds is always there. In a section too short for it, it leans over the next one, which waits its turn
 const sounds=now>=0&&!near&&op<0?Math.max(X(Q[now].a),IN)+harTw(harN(rootAt(S,bar)))+8:0;
 harR.forEach((o,i)=>{const l=Math.max(X(o.q.a),IN),w=X(o.q.b)-l;if(near||i===op||w<2||l>W){put(o,gone,'');return}const own_=i===now,fits=w>=o.all,n=(bar-o.q.a)%o.n;put(o,`visibility:visible;width:${(own_&&!fits?Math.max(w,sounds-l):fits?Math.max(w,o.all+9):w).toFixed(1)}px;transform:translateX(${l.toFixed(1)}px)`,own_?fits?'':'one':l>=sounds-4&&(fits||w>=o.first)||i<now&&(fits||w>=o.first)?'':'mum');if(own_)stop=o.el;
  const on=own_?n:-1;if(o.on!==on){o.on=on;[...o.el.children].forEach((e,j)=>e.classList.toggle('on',j===on))}});
 let lo=bar,hi=bar;if(op>=0){const fits=b=>b>=Q[op].a&&b<Q[op].b&&X(b+1)-X(b)>=harB[b].w;while(fits(lo-1))lo--;while(fits(hi+1))hi++}
 for(const o of harB){const show=near||op>=0&&o.b>=lo&&o.b<=hi,l=show?X(o.b):0,w=show?X(o.b+1)-l:0,on=o.b===bar;if(!show||l<IN-1||l>W-4||!on&&w<o.w){put(o,near&&show&&l>=IN-1&&l<=W-4?`visibility:visible;width:${w.toFixed(1)}px;transform:translateX(${l.toFixed(1)}px)`:gone,'mum');continue}put(o,`visibility:visible;width:${Math.max(w,on?o.w:0).toFixed(1)}px;transform:translateX(${l.toFixed(1)}px)`,(on?'on':'')+(hit?.has(o.b)?' hit':''));if(on||!stop&&near)stop=o.el}
 // one stop for the Tab key, the arrows do the rest
 if(in_&&f.style.visibility!=='hidden')stop=f;if(stop&&stop!==harRow.stop){if(harRow.stop)harRow.stop.tabIndex=-1;harRow.stop=stop}if(stop){stop.tabIndex=0;if(in_&&stop!==f)stop.focus({preventScroll:true})}}
// bring a bar into view, and give it the keyboard
function harSee(b){if(!P&&harNear()&&(b<x0||b+1>x0+vb())){x0=clamp(b-vb()/2,0,S.bars-vb());dirty=true;secs()}harRow(true,true)}
harE.onkeydown=e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key],t=e.target.closest('button');if(!d||!t)return;e.preventDefault();const o=t.dataset.b!=null?harB:harR,i=clamp(+(t.dataset.b??t.dataset.i)+d,0,o.length-1);if(o===harB)harSee(i);if(o[i].el.style.visibility!=='hidden'){o[i].el.focus({preventScroll:true});harRow(false,true)}};
// touch a chord to change it. Where the bars are too narrow for a finger the view closes in on that section first
harE.onclick=async e=>{if(dragged()||harE.busy)return;const t=e.target.closest('button'),j=e.target.tagName==='SPAN'&&t?[...t.children].indexOf(e.target):0;let b=e.detail?clamp(Math.floor(B(xy(e)[0])),0,S.bars-1):+(t?.dataset.b??Q[t?.dataset.i]?.a??0);const q=Q.find(q=>b>=q.a&&b<q.b),was=harOpen();if(!q)return;if(!harNear()&&j>=0&&e.target.tagName==='SPAN')b=Math.max(q.a,Math.min(q.b-1,q.a+j));
 if(was===b){shut();return}shut();document.body.classList.remove('fresh');if(!harNear()&&!P){const most=Math.max(4,Math.floor((W-IN)/44)),len=q.b-q.a,n=Math.min(S.bars,clamp(len,Math.min(8,most),most)),a=n>=len?q.a:clamp(b-(n>>1),q.a,q.b-n);const id=S.id;harE.busy=true;try{await glide(a,a+n)}finally{harE.busy=false}if(b>=S.bars||P||S.id!==id)return}harPick(b);harHear(rootAt(S,b),b)};

/* choosing */
// The bars a change holds for. 0: this bar. 1: each time the round comes back to it in this section. 2: the same in every section of that name
function harHits(b,by){if(!by)return[b];const q=Q.find(q=>b>=q.a&&b<q.b);if(!q)return[b];const o=[];for(const s of by>1?Q.filter(s=>s.n===q.n):[q])for(let j=s.a+(b-q.a)%4;j<s.b;j+=4)o.push(j);return o}
const harWays=b=>{const q=Q.find(q=>b>=q.a&&b<q.b),o=[[0,'Only this bar',[b]]],l=n=>o[o.length-1][2].length<n.length;let h=harHits(b,1);if(l(h))o.push([1,h.length<4?`Bars ${h.slice(0,-1).map(v=>v+1).join(', ')} and ${h[h.length-1]+1}`:`Every fourth bar here`,h]);h=harHits(b,2);if(l(h))o.push([2,`In every ${q.n}`,h]);return o};
function harPick(b){harAt=b;harS={was:harWas(),base:harAll(),d:null,since:ctx?ctx.currentTime:0,heard:0};const p=$('harP');p.hidden=false;harShow();harRow(false,true);
 /* clear of the strings, so they can be played while it is open */const r=harE.getBoundingClientRect(),h=p.offsetHeight,w=p.offsetWidth,x=r.left+clamp(X(b),IN,W),up=r.top-h-8,dn=r.bottom+8;p.style.left=(view_==='play'&&innerWidth>=1000?innerWidth-w-16:clamp(x,16,innerWidth-w-16))+'px';p.style.top=clamp(dn+h>innerHeight-16||view_==='play'&&up>=8?up:dn,8,Math.max(8,innerHeight-h-16))+'px';$('harL').querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
 const l=harBand();if(isIns(l)&&!inp)need(cover(wants(l.snd,[0,1,2,3,4,5,6].flatMap(d=>harNotes(l,d,b)))).filter(j=>!j.alt)).catch(()=>{})}
function harShow(){const b=harAt,q=Q.find(q=>b>=q.a&&b<q.b),d=rootAt(S,b),p=b?rootAt(S,b-1):null;if(!q)return;if(harS.was!==harWas())harS={...harS,was:harWas(),base:harAll(),d:null};
 const L=[0,1,2,3,4,5,6];if(p!=null)L.sort((x,y)=>harFar(p,x)-harFar(p,y)||x-y);const W_=harWays(b),by=W_.reduce((a,[k])=>k<=harBy?k:a,0),keep=(el,h)=>{const f=document.activeElement,at=el.contains(f)?f.dataset.k:null;if(el.k_!==h){el.k_=h;el.innerHTML=h;if(at!=null)(el.querySelector(`[data-k="${at}"]`)||el.querySelector('[aria-pressed=true]'))?.focus({preventScroll:true})}};
 $('harT').textContent=`${q.n}, bar ${b+1}`;$('harX').disabled=!b;$('harY').disabled=b===S.bars-1;keep($('harL'),L.map(c=>`<button data-k="${c}" aria-pressed="${c===d}" aria-label="${harSay(c)}">${harN(c)}</button>`).join(''));
 $('harO').textContent=(p==null?`The chords of ${KEYS[S.key]} ${S.scale}.`:`After ${harN(p)}. The nearest come first.`)+(view_==='play'||$('keysIn').getAttribute('aria-pressed')==='true'?' Or play one.':'');
 const F=$('harF');F.hidden=W_.length<2;keep(F,W_.map(([k,n])=>`<button data-k="${k}" aria-pressed="${k===by}">${n}</button>`).join(''));
 const all=harBy===2&&Q.some(s=>s!==q&&s.n===q.n),run=s=>harAll().slice(s.a,s.b),is=n=>(all?Q.filter(s=>s.n===q.n):[q]).every(s=>run(s).every((v,i)=>v===PR[n][i%4])),v=Object.keys(PR).find(is)||'';$('harM').textContent=all?`Pattern in every ${q.n}`:`Pattern for ${q.n} ${q.a+1}`;const s=$('harK'),h=(v?'':'<option value="" disabled>Its own</option>')+Object.keys(PR).map(n=>`<option value="${n}">${harPat(n)}</option>`).join('');if(s.k_!==h){s.k_=h;s.innerHTML=h}s.value=v}
// write the chords, if that changes anything, as one step to undo
function harWrite(A){const o=JSON.stringify(harAll());if(o===JSON.stringify(A))return false;mark();harPut(A);changed();if(harS)harS.was=harWas();harMake();harRow(true,true);drawGrid();if(!inp)need(wantsAt(S,harAt*16,harAt*16+16),true).catch(()=>{});return true}
function harSet(d){const b=harAt;if(harS.was!==harWas())harShow();harS.d=d;const A=[...harS.base];for(const h of harHits(b,harBy))A[h]=d;harWrite(A);harShow()}
$('harL').onclick=e=>{const t=e.target.closest('button');if(!t)return;harSet(+t.dataset.k);harHear(+t.dataset.k,harAt)};
// how far it holds: after a choice this moves that choice with it, before one it only says what the next will change
$('harF').onclick=e=>{const t=e.target.closest('button');if(!t)return;harBy=+t.dataset.k;if(harS.d!=null&&harS.was===harWas())harSet(harS.d);else harShow();harRow(false,true)};
$('harK').onchange=e=>{const p=PR[e.target.value],b=harAt,q=Q.find(q=>b>=q.a&&b<q.b);if(!p||!q)return;const A=harAll();for(const s of harBy===2?Q.filter(s=>s.n===q.n):[q])for(let i=s.a;i<s.b;i++)A[i]=p[(i-s.a)%4];harWrite(A);harS={...harS,was:harWas(),base:harAll(),d:null};harShow()};
for(const[i,d]of[['harX',-1],['harY',1]])$(i).onclick=()=>{const b=clamp(harAt+d,0,S.bars-1);harAt=b;harS={...harS,was:harWas(),base:harAll(),d:null,heard:ctx?ctx.currentTime:0};harSee(b);harShow();harHear(rootAt(S,b),b);if($(i).disabled)$(d>0?'harX':'harY').focus({preventScroll:true})};
$('harP').addEventListener('keydown',e=>{if(e.key!=='Escape')return;e.stopPropagation();const b=harAt;shut();harRow(false,true);const el=harNear()?harB[b]?.el:harRow.stop;if(el){el.tabIndex=0;el.focus({preventScroll:true})}});
pops.push(['harP',null]);
// playing an instrument leaves the choice open, so a chord can be played in
const harKeep=e=>harOpen()!=null&&!!e.target.closest('#insP,#insA,#insD,.tabs [data-v=play]')&&!e.target.closest('#prow');
// for the whole song at once
$('prog').onchange=e=>{const n=e.target.value,own_=!!S.chords;if(!PR[n])return;mark();S.prog=n;delete S.chords;changed();ui();harMake();dirty=true;drawGrid();if(own_)say(`Every section plays ${PR[n].map(harN).join(' ')} now. Undo brings yours back.`)};

/* hearing and playing them */
const harBand=()=>S.layers.find(l=>l.id==='chords')||{id:'chords',snd:0,vol:.7,notes:[],ov:[]},harNotes=(l,d,b)=>{const V=Object.create(S);V.chords={[b]:d};return[0,1,2].map(r=>pitch(V,l,r,b))};
// the song's own chord sound plays it at once. While the song runs it is heard when its bar comes
async function harHear(d,b){if(P||rec)return;const l=harBand(),M=harNotes(l,d,b),n=harHear.n=(harHear.n||0)+1,id=S.id;ac();if(isIns(l)){await Promise.race([need(wants(l.snd,M),true).catch(()=>{}),new Promise(y=>setTimeout(y,1500))]);if(P||rec||harHear.n!==n||S.id!==id)return}const g=live(),t=ctx.currentTime+.02;M.forEach((m,i)=>voice(g,l,m,t+i*.008,.9,.85))}
// Three or more different notes held down together are a chord. The chord of the key that shares most of them is taken, and where two share as many, the one with the lowest note played as its root
function harTake(N){const pc=[...new Set(N.map(m=>m%12))],low=Math.min(...N)%12,far=(p,T)=>Math.min(...T.map(t=>{const v=Math.abs(p-t);return Math.min(v,12-v)}));let best=0,bv=-1e9;for(let d=0;d<7;d++){const T=harT(d),v=pc.reduce((s,p)=>s+(T.includes(p)?2:-.3*far(p,T)),0)+(T[0]===low?1:0);if(v>bv+1e-9){bv=v;best=d}}return{d:best,same:pc.every(p=>harT(best).includes(p))}}
function harListen(){if(harOpen()==null||rec||!ctx)return;const L=MEM[MEM.length-1];if(!L||L.m==null||L.t0<=harS.since||L.t0<=harS.heard||ctx.currentTime-L.t0<.07)return;const T=harS.heard=L.t0,H_=MEM.slice(-16).filter(e=>e.m!=null&&e.t0>harS.since&&e.t0<=T&&(e.t1==null||e.t1>T-.03));if(new Set(H_.map(e=>e.m%12)).size<3)return;const{d,same:is}=harTake(H_.map(e=>e.m));harSet(d);say(is?`Bar ${harAt+1} takes ${harN(d)}.`:`The nearest in the key is ${harN(d)}.`)}
