/* ---- moves: a dial or a place that changes through the song ---- */
// S.moves['bone.open'] says where a dial stands on every beat, four to a bar, and S.moves['lead.pan'] where a band does. From one beat to the next it goes in a straight line. An empty place (null) is the dial's own value, the one for the whole song.
// A dial moves only while a band plays that instrument, so nothing ever moves that can't be seen
const MVQ=['mix','hit','open','drift','halo','toss','space'],mvPlays=(s,k)=>s.layers.some(l=>l.snd===k&&!own(l)),
 // what a movement is about: whose it is (k), which dial (q), the value it has without moving, and how far it can go
 mvWhat=(s,key)=>{const j=key.lastIndexOf('.'),k=key.slice(0,j),q=key.slice(j+1),l=q==='vol'||q==='pan'?s.layers.find(l=>l.id===k):null;return l?{k,q,l,own:q==='vol'?l.vol:l.pan||0,lo:q==='vol'?.1:-1,hi:1}:MVQ.includes(q)&&mvPlays(s,k)&&dialOf(k,s)[q]!=null?{k,q,own:dialOf(k,s)[q],lo:0,hi:1}:null},
 mvLine=(A,p,own_)=>{p=clamp(p,0,A.length-1);const i=Math.floor(p),a=A[i]??own_;return i+1<A.length?a+((A[i+1]??own_)-a)*(p-i):a},
 // which moment of the song a moment of the audio engine is, in sixteenths. Just after a loop has gone round, what sounds now is still from before it
 mvAt=(G,t)=>{const R=G.root||G;let A=R.at;if(!A)return G.song&&G.song!==S?0:pos();t+=G.late||0;if(t<A[1]-1e-6&&R.at0)A=R.at0;return Math.max(0,A[0]+(t-A[1])/A[2])},
 // a hand that is writing is heard at once, but only in what is playing, never in an export that is being made meanwhile
 mvHand=(G,k,q)=>!G.song&&mvH?.w&&mvH.k===k?mvH.v[q]??null:null;
// where every dial of an instrument stands at that moment
function dialAt(G,k,t){const s=G.song||S,d=dialOf(k,s);if(!s.moves||!mvPlays(s,k))return d;const p=mvAt(G,t)/4;for(const q of MVQ){const A=s.moves[k+'.'+q];if(A&&d[q]!=null)d[q]=mvHand(G,k,q)??mvLine(A,p,d[q])}return d}
// the furthest a dial is ever turned, so that everything it will need is cast
const mvMost=(k,s,d)=>{if(s.moves&&mvPlays(s,k))for(const q of['hit','halo'])for(const v of s.moves[k+'.'+q]||[])if(v>d[q])d[q]=v;return d};
// How the dials go while one note sounds. X: where dial q stands s seconds into it. Nothing, if none of them moves in that time, and then the note is made exactly as it always was
function mvOf(G,k,t,len,all){const s=G.song||S;if(!all&&(!s.moves||!mvPlays(s,k)))return null;const d=dialOf(k,s),on=mvPlays(s,k),p=mvAt(G,t)/4,u=1/(4*((G.root||G).at?.[2]||sd(s))),L={},move={};let any=all;
 for(const q of MVQ){const A=on&&s.moves?.[k+'.'+q],h=mvHand(G,k,q);if(h!=null){d[q]=h;continue}if(!A||d[q]==null)continue;const a=clamp(Math.floor(p),0,A.length-1),z=Math.min(A.length-1,Math.ceil(p+len*u)),V=[];for(let i=a;i<=z;i++)V.push(A[i]??d[q]);if(V.some(v=>v!==V[0])){L[q]=[A,d[q]];move[q]=Math.max(...V);/* a strike is over at once, and the space is not in the note */if(q!=='hit'&&q!=='space')any=true}else d[q]=V[0]??d[q]}
 return any?{move,X:(q,s)=>L[q]?mvLine(L[q][0],p+s*u,L[q][1]):d[q],most:q=>move[q]??d[q]}:null}
const mvStill=(p,a)=>p.cancelAndHoldAtTime?p.cancelAndHoldAtTime(a):p.cancelScheduledValues(a);
// Ties a note to its dials. Each part: a parameter, what it is worth s seconds in for given dials, and which dials those are. It is written down as a line for the whole note, so that playing and exporting do the very same.
// On the speakers the note stays tied: if a hand changes a dial while it sounds, the rest of the line is written again from there, starting where it stands
function mvTie(G,H,k,t,z,M,d,parts){const R=G.root||G,W=parts.filter(o=>o[0]).map(([p,f,Q,must])=>({p,f,Q,must})),E=t+z,
  write=(o,X,a,again)=>{const g=o.f(X),was=o.L?mvLine(o.L,(a-o.a)/o.h,0):a>t?o.f(M?M.X:q=>d[q])(a-t):null,n=Math.max(2,Math.ceil((E-a)/.03)+1),h=(E-a)/(n-1),L=new Float32Array(n),off=was==null?0:was-g(a-t);for(let i=0;i<n;i++)L[i]=g(a-t+i*h)+(off&&off*Math.exp(-i*h/.03));
   // A filter that is worked out anew for every sample costs three times as much, and only a quick sweep needs it. Below this speed the steps between blocks lie 74 dB under the note
   if(o.p===H.tone){let m=0;for(let i=1;i<n;i++)m=Math.max(m,Math.abs(L[i]-L[i-1]));o.p.automationRate=m/h>G.ctx.sampleRate/74?'a-rate':'k-rate'}
   if(again)a>t&&a!==o.a?mvStill(o.p,a):o.p.cancelScheduledValues(a);o.p.setValueCurveAtTime(L,a,E-a);o.L=L;o.a=a;o.h=h};
 if(M)for(const o of W)if(o.must||o.Q.some(q=>M.move[q]!=null))write(o,M.X,t);
 if(!R.an)return;H.k=k;H.z=E;H.out=[];(R.sung??=new Set()).add(H);
 H.steer=(a,Q)=>{a=Math.max(a,t);if(E-a<.05)return;const N=H.M=mvOf(G,k,t,z,true);for(const o of W)if(o.Q.some(q=>Q.includes(q)))write(o,N.X,a,true);if(Q.includes('toss')&&H.till>a){for(const[q,y]of H.out)if(q>a)try{y.stop(0);y.disconnect()}catch{}H.out=[];H.gap=undefined;H.toss(a,H.till)}}}

/* the space around an instrument belongs to all its notes, so it moves in a place of its own behind them, a sixteenth at a time */
const mvSend=x=>x**1.4*1.1,mvBerths=(R,k)=>[R,...Object.values(R.seats||{}).map(T=>T.G)].filter(X=>X.ins?.[k]);
function mvSpace(G,B,k,t,x){const s=G.song||S,R=G.root||G,A=R.at&&mvPlays(s,k)&&s.moves?.[k+'.space'],h=mvHand(G,k,'space');if(!B.mv){if(!A&&h==null)return false;const c=G.ctx,from=mvSend(B.set?B.space:x),n=B.mv=c.createGain();B.v0=Math.max(.05,from);n.gain.setValueAtTime(from/B.v0,B.set?c.currentTime:Math.max(t,c.currentTime));const v=B.v0*(G.seat?.s??1);if(!B.set)B.far.gain.value=v;else if(from<.05)B.far.gain.setTargetAtTime(v,t,.05);B.set=true;B.far.disconnect();B.far.connect(n);if(B.to)n.connect(B.to);B.space=null;if(A&&h==null)mvSlide(B,mvLine(A,(R.at[0]+1)/4,dialOf(k,s).space),R.at[1]+R.at[2])}
 if(!A&&h==null&&B.space!==x){B.space=x;B.mv.gain.setTargetAtTime(mvSend(x)/B.v0,t,.05)}return true}
const mvSlide=(B,x,t)=>{B.mv.gain.linearRampToValueAtTime(mvSend(x)/B.v0,t);B.space=null};
/* So does the place of a band. As in the room, a band that gets quieter also gets further away. One that never moved in depth starts from where everyone stands */
const mvBands=s=>s.moves?s.layers.filter(l=>s.moves[l.id+'.vol']||s.moves[l.id+'.pan']):[];
function mvBand(l,s,p,G={}){const V=s.moves?.[l.id+'.vol'],A=s.moves?.[l.id+'.pan'],hv=mvHand(G,l.id,'vol'),hp_=mvHand(G,l.id,'pan');if(!V&&!A&&hv==null&&hp_==null)return l;const o=Object.create(l),vol=hv??(V?mvLine(V,p,l.vol):l.vol),far=V||hv!=null?l.far!=null?farOf({vol}):clamp(farOf({vol})-farOf(l)+ROOM0,0,1):l.far;for(const[k,value]of Object.entries({vol,pan:hp_??(A?mvLine(A,p,l.pan||0):l.pan),far,mv:true}))Object.defineProperty(o,k,{value});return o}
// answers whether this band moves. If it does, its seat is kept up to date from here
function mvSeat(T,l){const R=T.root,s=R.song||S,A=R.at,o=mvBand(l,s,A?A[0]/4:pos()/4,R);if(o===l)return false;if(!A)seatSet(T,o);else if(!T.mv||T.key===undefined){/* it sets off from where it stands now, not from when it was last set */if(T.key!==undefined)T.key=null;seatSet(T,o);T.mv=true;T.key=null;seatSet(T,mvBand(l,s,(A[0]+1)/4,R),A[1]+A[2])}return true}
// called for every sixteenth before its notes: where in the song this is, and where the spaces and the bands are on their way to
function mvStep(G,S_,step,t){const q=sd(S_);G.at0=G.at;G.at=[step,t,q];if(G.sung&&step%16===0)for(const H of G.sung)if(H.z<G.ctx.currentTime)G.sung.delete(H);if(!S_.moves)return;
 for(const key in S_.moves)if(key.endsWith('.space')){const k=key.slice(0,-6);if(mvPlays(S_,k)&&mvHand(G,k,'space')==null)for(const X of mvBerths(G,k)){const B=X.ins[k];if(B.mv)mvSlide(B,mvLine(S_.moves[key],(step+1)/4,dialOf(k,S_).space),t+q)}}
 if(G.tap)for(const l of mvBands(S_))for(const k in G.seats)if(G.seats[k].id===l.id&&G.seats[k].mv)seatSet(G.seats[k],mvBand(l,S_,(step+1)/4,G),t+q)}

/* a hand on a dial */
// mvH: what is in a hand now. w: it is being written into the song. mvC: the dial whose line is shown
let mvH=null,mvC=null,mvO=false,mvW=0,mvL=null,mvPtr=false,mvT=0,mvSeen=null,mvS=null;
const mvWho=()=>view_==='play'?play_.k:view_==='mix'?L().id:null,mvKey=()=>mvWho()+'.'+mvC,mvName=(k,q)=>q==='vol'?'near and far':q==='pan'?'left and right':q==='mix'?insOf(k).ends.join(' to '):DIAL.find(d=>d[0]===q)[1],mvP=()=>pos()/4;
// always a new list, so that whoever looks can tell that it changed
const mvSet=(key,A)=>{S.moves={...S.moves,[key]:A}};
// Turning a dial changes what you hear. With Keep on, that is the song from here on, for as long as the hand is on it. Without, it is the dial for the whole song, or, where the song moves it, all of that movement up or down.
// V: the new values, by dial. Answers which of them are still to be set for the whole song. marked: the step back has been made already
function mvTurn(k,V,by,marked){const top=()=>hist[hist.length-1];if(!mvH||mvH.k!==k||mvH.S!==S||mvH.h!==top()||mvH.by!==by||!marked&&Object.keys(V).some(q=>!(q in mvH.v))){if(mvH)mvLet();if(!marked)mark();mvH={k,S,by,h:top(),w:!!(keep&&P),v:{},u:{},was:S.moves||{},run:{}};if(mvH.w)keep.done=false}
 const h=mvH,left={};clearTimeout(mvT);if(by!=='hand')mvT=setTimeout(mvLet,600);
 for(const q in V){const key=k+'.'+q,w=mvWhat(S,key),A=h.was[key];if(h.w&&w){if(!(q in h.v))h.u[q]=V[q];h.v[q]=V[q];continue}/* the song ended under the hand: it was never meant for the whole song */if(h.dead)continue;h.v[q]=V[q];
  if(!(q in h.run)){h.run[q]=null;if(w&&A){const p=mvP();let a=[Math.floor(p),Math.floor(p)+1].find(i=>A[i]!=null);if(a!=null){let z=a;while(A[a-1]!=null)a--;while(A[z+1]!=null)z++;h.run[q]=[a,z]}}}
  if(h.run[q]){const[a,z]=h.run[q],d=V[q]-mvLine(A,clamp(mvP(),Math.max(0,a-1),z+1),w.own);mvSet(key,A.map((x,i)=>i<a||i>z?x:+clamp(x+d,w.lo,w.hi).toFixed(3)))}else left[q]=V[q]}
 if(h.w){mvWrite();mvNow()}return left}
const mvDial=(k,q,v,by)=>{const l=mvTurn(k,{[q]:v},by);if(q in l)(S.dial??={})[k]={...S.dial[k],[q]:v};changed()};
// every beat the song passes takes the value the hand has then. The next one takes it too once it is nearer than the last
function mvWrite(){const h=mvH;if(!h?.w)return;if(!P||!keep||S!==h.S){h.w=false;h.dead=true;return}const p=pos()/4,N_=S.bars*4,n=Math.round(p);let any=false;
 for(const q in h.v){const key=h.k+'.'+q,w=mvWhat(S,key),was=S.moves?.[key],v1=h.v[q],v0=h.u[q];let A=null;if(!w)continue;const from=h.p?.[q],set=(i,v)=>{v=+clamp(v,w.lo,w.hi).toFixed(3);if(i<0||i>=N_||(A||was)?.[i]===v)return;A??=[...(was||Array(N_).fill(null))];A[i]=v};
  if(from!=null&&p<from&&loop&&p>=loop[0]*4){/* round the loop: to its end, and on from where it starts */for(let i=Math.floor(from)+1;i<loop[1]*4;i++)set(i,v0);for(let i=loop[0]*4;i<=p;i++)set(i,v1)}else if(from==null||p<from||p-from>4)set(n,v1);else for(let i=Math.floor(from)+1;i<=p;i++)set(i,v0+(v1-v0)*(i-from)/(p-from));if(n>p)set(loop&&n===loop[1]*4&&p>=loop[0]*4?loop[0]*4:n,v1);(h.p??={})[q]=p;h.u[q]=v1;if(A){if(h.h!==hist[hist.length-1]){mark();h.h=hist[hist.length-1]}mvSet(key,A);any=true}}
 if(any)changed()}
// let go: what was there before carries on
function mvLet(){clearTimeout(mvT);const h=mvH;if(!h)return;mvWrite();mvH=null;if(h.S===S){mvNow();playUI()}}
// what is sounding goes along with whatever was changed
function mvNow(){const h=mvH?.w?mvH:null,a=mvSeen,b=mvSeen={d:S.dial,m:{...S.moves},k:h?.k,v:{...h?.v}},hv=(x,k,q)=>x.k===k?x.v[q]:undefined;if(!a||!P||!G||!G.at)return;if(a.d===b.d&&a.k===b.k&&![...new Set([...Object.keys(a.m),...Object.keys(b.m)])].some(k=>a.m[k]!==b.m[k])&&![...Object.keys(a.v),...Object.keys(b.v)].some(q=>a.v[q]!==b.v[q]))return;
 // the order of the song was changed under it
 if(P.next!==G.at[0]+1&&!(loop&&P.next===loop[0]*16)){G.at=[P.next,P.t,sd(S)];G.at0=null}
 const by={},of=k=>by[k]??=MVQ.filter(q=>a.m[k+'.'+q]!==b.m[k+'.'+q]||a.d?.[k]?.[q]!==b.d?.[k]?.[q]||hv(a,k,q)!==hv(b,k,q)),now=ctx.currentTime;
 for(const H of G.sung||[]){if(H.z<now){G.sung.delete(H);continue}const Q=of(H.k);if(Q.length)H.steer(now+.006,Q)}
 for(const k of new Set([G,...Object.values(G.seats).map(T=>T.G)].flatMap(X=>Object.keys(X.ins))))if(of(k).includes('space')){const v=hv(b,k,'space');for(const X of mvBerths(G,k)){const B=berth(X,k,now);if(v!=null&&B.mv){mvStill(B.mv.gain,now);B.mv.gain.setTargetAtTime(mvSend(v)/B.v0,now,.03);B.space=null}}}
 // a band in a hand is where the hand is, at once
 if(h&&(h.v.vol!=null||h.v.pan!=null)){const l=S.layers.find(l=>l.id===h.k);if(l)for(const k in G.seats){const T=G.seats[k];if(T.id===l.id){T.key=null;seatSet(T,mvBand(l,S,pos()/4,G));T.mv=true;T.key=null}}}}
// a movement that is empty is not there at all, nor is one of a band or an instrument that is gone
function mvTidy(){if(!S.moves)return;const n=S.bars*4;for(const k in S.moves){const A=S.moves[k];if(A.length!==n)S.moves[k]=Array.from({length:n},(_,i)=>A[i]??null);if(A.every(v=>v==null)||(/\.(vol|pan)$/.test(k)?!mvWhat(S,k):!insOf(k.slice(0,k.lastIndexOf('.')))))delete S.moves[k]}if(!Object.keys(S.moves).length)delete S.moves}
// a damaged value costs only itself
function mvMend(s){for(const k in s.moves||{}){const q=/^[^.]+\.(mix|hit|open|drift|halo|toss|space|vol|pan)$/.exec(k)?.[1],lo=q==='vol'?.1:q==='pan'?-1:0;if(!q){delete s.moves[k];continue}s.moves[k]=Array.from({length:s.bars*4},(_,i)=>{const v=s.moves[k][i];return typeof v==='number'&&isFinite(v)?clamp(v,lo,1):null})}if(s.moves&&!Object.keys(s.moves).length)delete s.moves;
 for(const d of Object.values(s.dial||{}))for(const q in d)if(q==='room'?!ROOM[d[q]]:!(typeof d[q]==='number'&&isFinite(d[q])))delete d[q]}
// Another shape writes other sections. A movement goes along to the sections of the name it was made for, as loops and chords do, and is stretched if they are longer
function mvGo(Q0){if(!S.moves)return'';const by={},at={},used=new Set();for(const q of Q0)(by[q.n]??=[]).push(q);const to=sections(S).map(q=>{const A=by[q.n],i=at[q.n]=(at[q.n]??-1)+1,s=A?.[Math.min(i,A.length-1)];if(s)used.add(s);return[q,s]}),lost=Q0.filter(q=>!used.has(q)&&Object.values(S.moves).some(A=>A.slice(q.a*4,q.b*4).some(v=>v!=null))),M={};
 for(const k in S.moves){const A=S.moves[k],o=M[k]=Array(S.bars*4).fill(null);for(const[q,s]of to)if(s){const n=(q.b-q.a)*4,m=(s.b-s.a)*4;for(let i=0;i<n;i++){const x=n>1?i*(m-1)/(n-1):0,j=Math.floor(x),a=A[s.a*4+j],b=A[s.a*4+Math.min(m-1,j+1)];o[q.a*4+i]=x===j||a==null||b==null?A[s.a*4+Math.round(x)]:+(a+(b-a)*(x-j)).toFixed(3)}}}
 S.moves=M;return lost.length?`What moved in ${[...new Set(lost.map(q=>q.n))].join(' and ')} had no section to go to. Undo brings it back.`:'What moved went along too.'}
// what a tap on Clear takes away in these bars: the line on show, if it moves there, or else all of them
const mvIn=(a,b)=>{const K_=Object.keys(S.moves||{}).filter(k=>mvWhat(S,k)&&S.moves[k].slice(a*4,b*4).some(v=>v!=null)),c=mvShown()&&K_.find(k=>k===mvKey());return c?[c]:K_},
 mvClear=(K_,a,b)=>{for(const k of K_)mvSet(k,S.moves[k].map((v,i)=>i>=a*4&&i<b*4?null:v))};

/* the panels */
// The line of the dial you touched last is on show if the song moves it, while Keep is on, or if you asked for it to draw one (mvO). So a dial that is only turned leaves the song as it looks
const mvShown=()=>!!mvC&&!!mvWho()&&!!(mvO||keep||S.moves?.[mvKey()])&&!!mvWhat(S,mvKey()),mvPick=q=>{if(mvC===q)return;mvC=q;mvO=false;mvUI()},mvBig=t=>t[0].toUpperCase()+t.slice(1);
function mvUI(){const k=mvWho();if(!k)return;const kp=!!keep,on=view_==='mix'||mvPlays(S,k);for(const b of[$('mvK'),$('mvK2')])b.setAttribute('aria-pressed',kp);
 if(view_==='play'){$('mvR').hidden=!on;for(const e of $('dials').querySelectorAll('input')){const q=e.dataset.d,m=on&&!!S.moves?.[k+'.'+q];e.parentElement.classList.toggle('mv',m);e.parentElement.classList.toggle('sel',q===mvC&&mvShown());m?e.setAttribute('aria-description','Moves during the song'):e.removeAttribute('aria-description')}
  const x=$('mvX'),can=on&&mvC&&dialOf(k)[mvC]!=null,has=can&&!!S.moves?.[mvKey()];x.hidden=!can||!has&&kp;if(can)x.textContent=`${has?'Clear':'Draw'} ${mvName(k,mvC)}`;has?x.removeAttribute('aria-pressed'):x.setAttribute('aria-pressed',mvO)}
 else for(const b of $('mvM').querySelectorAll('[data-q]')){b.setAttribute('aria-pressed',b.dataset.q===mvC&&mvShown());b.classList.toggle('mv',!!S.moves?.[k+'.'+b.dataset.q])}
 $('song').setAttribute('aria-label',mvShown()?`Song shape, with the line of ${mvName(k,mvC)}. Left and right arrows move by one bar. Up and down arrows move the line in that bar. Delete gives the bar back to the dial. Escape puts the line away.`:mvUI.al);ui()}
const mvHint=()=>keep&&mvWho()?view_==='mix'?'Move a sound, and the song remembers it for as long as your hand is on it.':'Turn a dial, and the song remembers it for as long as your hand is on it.':mvShown()?`Draw on the song to change ${view_==='mix'?K(L()).name+' '+mvName('',mvC):mvName(play_.k,mvC)} as it goes on. Escape puts the line away.`:'';
{const D=$('dials'),keepIt=()=>{if(keep)setKeep(false);else if(rec)say('Finish the take first.');else{if(!P&&!ready_)play();keep={};if(!$('hint').offsetParent&&!mvUI.told){mvUI.told=true;say(mvHint())}}mvUI()};mvUI.al=$('song').getAttribute('aria-label');
 D.addEventListener('pointerdown',e=>{const i=e.target.closest('.f')?.querySelector('input');if(i)mvPick(i.dataset.d);mvPtr=e.target.matches('input');/* a hand that wanders off the dial does not play the strings beside it */if(mvPtr)e.target.setPointerCapture(e.pointerId)});
 D.addEventListener('focusin',e=>{if(e.target.dataset.d&&e.target.matches(':focus-visible'))mvPick(e.target.dataset.d)});
 $('room').addEventListener('pointerdown',()=>{mvPtr=true});
 for(const t of['pointerup','pointercancel','blur'])addEventListener(t,()=>{if(mvPtr){mvPtr=false;/* the last bit of the movement may still be on its way */setTimeout(()=>{if(!mvPtr)mvLet()},0)}});
 $('mvK').onclick=$('mvK2').onclick=keepIt;
 $('mvX').onclick=()=>{const k=mvKey();if(!S.moves?.[k]){mvO=!mvO;if(mvO&&!$('hint').offsetParent)say(mvHint())}else{mark();mvO=false;mvClear([k],0,S.bars);changed();playUI()}mvUI()};
 $('mvM').onclick=e=>{const q=e.target.closest('[data-q]')?.dataset.q;if(!q)return;if(q===mvC&&mvShown()){mvC=null;mvO=false;mvUI.no=mvWho()}else{mvC=q;mvO=true;mvUI.no=null;if(!$('hint').offsetParent)say(mvHint())}mvUI()};
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&mvShown()&&pops.every(([p])=>$(p).hidden)){mvUI.no=mvWho();mvC=null;mvO=false;mvUI()}},true)}
// A band dragged in the room. What is left to change is its place in the whole song
function mvPlace(l,p,d){if(!keep&&!S.moves&&!mvH)return[p,d];const V={};if(p!=null)V.pan=Math.abs(p)<.035?0:+clamp(p,-1,1).toFixed(2);if(d!=null)V.vol=volAt(clamp(d,0,1));const left=mvTurn(l.id,V,mvPtr?'hand':'key',true);if(!mvC||mvO===false&&!S.moves?.[mvKey()])mvC=d!=null?'vol':'pan';changed();return[left.pan!=null?p:null,left.vol!=null?d:null]}

// where a band stands right now, for the picture of the room. And the loudness slider of an open sound, which is the same movement
const mvHere=l=>mvBand(l,S,(P?seen():cur)/4),mvVol=(l,v)=>!!(S.moves?.[l.id+'.vol']||keep&&P)&&!('vol'in mvTurn(l.id,{vol:v},'hand',true)),mvOwn=l=>['vol','pan'].map(q=>l.id+'.'+q).filter(k=>S.moves?.[k]),
 // the first Put back stops it moving, the next one puts it back
 mvBack=l=>{const K_=mvOwn(l);if(!K_.length)return false;mark();mvClear(K_,0,S.bars);mvC=null;mvO=false;changed();labs();return true};

/* the line on the song */
const mvCv=$('mvC'),mvX2=mvCv.getContext('2d');
// the bands it is heard in, joined where they lie side by side
const mvRects=(k,q)=>{const o=[],mine=q==='vol'||q==='pan';S.layers.forEach((l,i)=>{if(mine?l.id!==k:l.snd!==k||own(l))return;const r=o[o.length-1];if(r&&r.i===i-1&&i!==S.spine){r.i=i;r.b=yb[i]}else o.push({i,a:yt[i],b:yb[i]})});return o},
 // chosen, it opens out over its whole side of the song, so there is room to draw
 mvSides=(k,q)=>{const o=[];for(const r of mvRects(k,q)){const up=r.i<S.spine,s=o.find(s=>s.i<S.spine===up),a=up?yt[0]:hy+HZ,b=up?hy:yb[N()-1];if(s)s.of.push(r);else o.push({i:r.i,a:r.a+(a-r.a)*mvW,b:r.b+(b-r.b)*mvW,of:[r]})}return o},
 // left is up, right is down
 mvY=(r,v,w)=>{const n=w.q==='pan'?(1-v)/2:(v-w.lo)/(w.hi-w.lo);return r.b-6-(r.b-r.a-12)*n},mvV=(r,y,w)=>{const n=clamp((r.b-6-y)/(r.b-r.a-12),0,1);return w.q==='pan'?1-2*n:w.lo+(w.hi-w.lo)*n},
 // the other line of a band in the room lies beside the one on show
 mvBeside=key=>view_==='mix'&&mvShown()&&key!==mvKey()&&key.startsWith(mvWho()+'.')&&/\.(vol|pan)$/.test(key);
let mvK_='';
function mvFrame(red,slid){if(mvH?.w)mvWrite();if(keep&&!P&&!ready_)keep=null;const rest=inp&&P,who=mvWho();
 if(who){if(view_==='mix'&&mvFrame.who!==who){if(mvFrame.who!=null){mvC=null;mvO=false}mvUI.no=null}mvFrame.who=who;/* a band that moves shows it when it is chosen */if(view_==='mix'&&!mvC&&mvUI.no!==who)mvC=['vol','pan'].find(q=>S.moves?.[who+'.'+q])||null;
  const u=[!!keep,view_,who,mvC,mvShown(),mvPlays(S,who),...Object.keys(S.moves||{})].join();if(mvFrame.u!==u){mvFrame.u=u;mvUI();room_.d=true}
  // what moves is seen moving
  if(S.moves&&!(rest&&(mvFrame.n=((mvFrame.n||0)+1)%12))){if(view_==='mix'){if(P&&!rest&&mvBands(S).length)room_.d=true}else if(mvPlays(S,who)){const own_=dialOf(who),q_=(P?seen():cur)/4;for(const e of $('dials').querySelectorAll('.mv input')){const q=e.dataset.d,A=S.moves[who+'.'+q];if(!A||mvH?.k===who&&q in mvH.v||mvPtr&&document.activeElement===e)continue;const v=mvLine(A,q_,own_[q]).toFixed(2);if(e.t!==v||e.value!==e.t2){e.value=e.t=v;e.t2=e.value}}}}}
 else if(mvFrame.who!=null){mvFrame.who=null;mvFrame.u='';mvC=mvUI.no=null;mvO=false;$('song').setAttribute('aria-label',mvUI.al)}
 const C=mvShown()?mvKey():null,T=view_==='edit'||rest&&!C?[]:Object.keys(S.moves||{}).filter(k=>k!==C&&!(C&&k.startsWith(who+'.')&&!mvBeside(k)));if(!C&&!T.length){mvW=0;if(!mvCv.hidden){mvCv.hidden=true;mvK_=''}return}
 mvW=C?calm.matches||rest?1:Math.min(1,mvW+.09):0;const key=[C,T.length,W,H,dpr,!!mvH?.w,mvW,mvL].join();if(!red&&!slid&&key===mvK_&&!mvCv.hidden)return;mvK_=key;mvCv.hidden=false;mvDraw(C,T)}
function mvDraw(C,T){const g=mvX2,w_=Math.round(W*dpr),h_=Math.round(H*dpr);if(mvCv.width!==w_||mvCv.height!==h_){mvCv.width=w_;mvCv.height=h_}g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H);g.lineJoin=g.lineCap='round';const ink='#f0e9dd',bg='#110d14',bs=[];for(let x=IN;x<=W+2;x+=2)bs.push([x,B(x)*4]);
 // moves: only where the song moves it. Otherwise the dial's own value too
 const run=(w,A,r,moves)=>{g.beginPath();let on=false;for(const[x,p]of bs){if(p<0||p>S.bars*4)continue;const i=Math.floor(p),m=A&&(A[i]!=null||A[i+1]!=null);if(moves&&!m){on=false;continue}const y=mvY(r,A?mvLine(A,p,w.own):w.own,w);on?g.lineTo(x,y):g.moveTo(x,y);on=true}},
  quiet=key=>{const w=mvWhat(S,key);if(w)for(const r of mvBeside(key)?mvSides(w.k,w.q):mvRects(w.k,w.q)){run(w,S.moves[key],r,true);g.strokeStyle=bg;g.globalAlpha=.55;g.lineWidth=3.5;g.stroke();g.strokeStyle=ink;g.globalAlpha=key===mvL?1:.45;g.lineWidth=key===mvL?1.8:1.1;g.stroke()}};
 for(const key of T)if(!mvBeside(key))quiet(key);if(C){const w=mvWhat(S,C),A=S.moves?.[C];for(const r of mvSides(w.k,w.q)){/* the other bands of this side step back */g.globalAlpha=.6*mvW;g.fillStyle=bg;let y0=r.i<S.spine?0:hy+HZ-8;for(const q of[...r.of,{a:r.i<S.spine?r.b+4:H}]){g.fillRect(0,y0,W,q.a-y0);y0=q.b}g.globalAlpha=1;
   run(w,A,r,false);g.strokeStyle=ink;g.globalAlpha=.6;g.lineWidth=1.2;g.stroke();run(w,A,r,true);g.strokeStyle=mvH?.w?'#ff5a4f':ink;g.globalAlpha=1;g.lineWidth=2.4;g.stroke();
   const y=mvY(r,A?mvLine(A,B(IN+40)*4,w.own):w.own,w),t=mvBig(mvName(w.k,w.q)),ty=y-14<r.a+2?y+15:y-14,put=(t,ty)=>{g.lineWidth=5;g.strokeStyle=bg;g.strokeText(t,IN+8,ty);g.fillStyle=ink;g.fillText(t,IN+8,ty)};g.font='500 14px "Swell Text",system-ui,sans-serif';g.textBaseline='middle';put(t,ty)}
  for(const key of T)if(mvBeside(key))quiet(key)}
 g.globalAlpha=1}

/* reshaping it: drawn along by hand, or pulled up and down like a cord. While it is open that side of the song belongs to it, all but a ring that is touched right on the spot */
const mvOver=(x,y)=>mvShown()&&tool!=='flip'&&x>=IN&&mvSides(mvWho(),mvC).find(r=>y>=r.a&&y<r.b)||null,mvFar=(x,y)=>{if(!mvOver(x,y))return false;const c=clamp(Math.floor(pos()*CPB/16),0,S.bars*CPB-1);return['top','bot'].every(e=>Math.hypot(x-X(pos()/16),y-grip(e,c))>14)};
function mvGrab(e,x,y,shut_){const r=mvOver(x,y);if(!r)return false;const key=mvKey();mvS={id:e.pointerId,S,key,w:mvWhat(S,key),r,x,y,xs:x,ys:y,shut:shut_,A:S.moves?.[key]||Array(S.bars*4).fill(null),m:S.moves};hov={x,y,e:null};return true}
// a quiet line under the pointer lights up, and a tap on it opens its dial
const mvNear=(x,y,d)=>{if(view_==='edit'||mvCv.hidden||x<IN)return null;const p=B(x)*4,i=Math.floor(p),C=mvShown()?mvKey():null,over=!!mvOver(x,y);let b=null;for(const key in S.moves||{}){const w=mvWhat(S,key),A=S.moves[key],by=mvBeside(key);if(!w||key===C||A[i]==null&&A[i+1]==null||(over?!by:C&&w.k===mvWho()))continue;for(const r of by?mvSides(w.k,w.q):mvRects(w.k,w.q)){const v=Math.abs(mvY(r,mvLine(A,p,w.own),w)-y);if(v<d){d=v;b=key}}}return b};
function mvTap(a){const key=mvNear(a.xs,a.ys,a.fat?10:7);if(!key)return false;const{k,q}=mvWhat(S,key),v=q==='vol'||q==='pan'?'mix':'play';if(v==='mix')sel=k;else if(play_.k!==k){for(const id of[...play_.on.keys()])unpluck(id,true);setHold(false);play_.k=k;play_.oct=0}if(view_!==v)panel(v);else if(v==='play')playUI();mvFrame.who=k;mvUI.no=null;mvC=q;mvO=false;room_.d=true;mvUI();return true}
function mvMove(e,x,y){const a=mvS;if(!a){if(!stroke&&e.pointerType!=='touch'){const n=S.moves?mvNear(x,y,7):null,on=!!mvOver(x,y);if(n!==mvL){mvL=n;cv.style.cursor=n?'pointer':''}if(on||n){hov={x,y,e:null};return true}}return false}if(a.id!==e.pointerId)return true;if(a.S!==S){mvS=null;return true}const n=S.bars*4,w=a.w;if(!a.mode){if(Math.hypot(x-a.xs,y-a.ys)<4)return true;mark();a.h=hist[hist.length-1];a.mode=tool==='draw'?'pull':'paint'}if(a.mode==='pull'&&Math.abs(x-a.xs)>10){a.mode='paint';a.x=a.xs;a.y=a.ys;a.N=null}
 const N_=a.mode==='pull'?[...a.A]:[...(a.N||a.A)],set=(i,v)=>{if(i>=0&&i<n)N_[i]=+clamp(v,w.lo,w.hi).toFixed(3)},at=y=>mvV(a.r,y,w),v=at(y);
 if(a.mode==='pull'){const b=Math.floor(clamp(B(a.xs),0,S.bars-1e-3))*4,z=clamp(Math.abs(y-a.ys)*.22/(W/vb()),.5,3)*4;for(let i=Math.floor(b-z);i<=b+3+z;i++){const c=i<b?b-i:i>b+3?i-b-3:0,k=1-c/(z+1);if(i>=0&&i<n&&k>0){const u=a.A[i]??w.own;set(i,u+(v-u)*k*k*(3-2*k))}}}
 else if(tool==='step'){const p=Math.floor(B(a.x)/2),q=Math.floor(B(x)/2);for(let i=Math.min(p,q)*8;i<(Math.max(p,q)+1)*8;i++)set(i,v)}
 else{const p=B(a.x)*4,q=B(x)*4;if(!a.N)set(Math.round(p),at(a.y));for(let i=Math.ceil(Math.min(p,q));i<=Math.max(p,q);i++)set(i,at(a.y+(y-a.y)*(q===p?1:(i-p)/(q-p))));set(Math.round(q),v)}
 a.N=N_;a.lo=Math.min(a.lo??a.xs,x);a.hi=Math.max(a.hi??a.xs,x);a.x=x;a.y=y;hov={x,y,e:null};mvSet(a.key,N_);changed();return true}
function mvUp(e){const a=mvS;if(!a||a.id!==e.pointerId)return false;mvS=null;if(e.pointerType==='touch')hov=null;if(!a.mode){if(e.type==='pointerup'){const near=mvNear(a.xs,a.ys,7);if(near)mvTap(a);else tapped({xs:a.xs,ys:a.ys,shut:a.shut,line:true})}}else{/* a stroke that ends on a bar line ends before it, as with the cords: the next bar is on its own again */const b=a.mode==='paint'&&tool==='draw'?barAt(a.hi):null;if(b!=null&&B(a.hi)-B(a.lo)>.5&&a.S===S){a.N=a.N.map((v,i)=>i===b*4?a.A[i]:v);mvSet(a.key,a.N);changed()}playUI()}dirty=true;return true}
// a second finger came down: it was going to be a stretch of time, not a line
function mvDrop(){const a=mvS;mvS=null;if(!a?.mode||a.S!==S)return;if(a.m)S.moves=a.m;else delete S.moves;if(hist[hist.length-1]===a.h){hist.pop();btns()}changed()}
function mvKeys(e){if(!mvShown()||e.ctrlKey||e.metaKey||e.altKey)return false;const d={ArrowUp:1,ArrowDown:-1}[e.key],del=e.key==='Delete'||e.key==='Backspace';if(!d&&!del)return false;e.preventDefault();const b=clamp(Math.floor(pos()/16),0,S.bars-1),key=mvKey(),w=mvWhat(S,key),A=S.moves?.[key]||Array(S.bars*4).fill(null),n=mvBig(mvName(w.k,w.q));if(del&&!A.slice(b*4,b*4+4).some(v=>v!=null))return true;
 markRun('mv'+key+b+del);const N_=A.map((v,i)=>i>>2!==b?v:del?null:+clamp((v??w.own)+(w.q==='pan'?-2:1)*d*(e.shiftKey?.01:.05),w.lo,w.hi).toFixed(3));mvSet(key,N_);changed();playUI();say(del?`${n} in bar ${b+1} is back to the dial.`:`${n} ${Math.round(Math.abs(N_[b*4])*100)}%${w.q==='pan'?N_[b*4]<0?' left':N_[b*4]>0?' right':'':''} in bar ${b+1}`);return true}
