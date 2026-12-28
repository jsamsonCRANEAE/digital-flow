/* ---- hum it, or tap it: a voice or a hand writes the loop ---- */
// How high the voice is, a hundred times a second, by how well the sound matches itself one swing later (YIN). In: one channel at 16 kHz. Gives way often, so a song that plays goes on
function*humTrack(x,sr=16000){const H=sr/100|0,W=Math.round(sr*.025),lo=Math.floor(sr/1050),hi=Math.ceil(sr/68),y=new Float32Array(x.length),n=Math.max(0,Math.floor((x.length-W-hi)/H)),m=new Float32Array(n).fill(NaN),c=new Float32Array(n),e=new Float32Array(n),d=new Float32Array(hi+2);
 // breath and hiss sit above the voice's own swing
 let a=0,b=0;const k=1-Math.exp(-2*Math.PI*1400/sr);for(let i=0;i<x.length;i++){a+=(x[i]-a)*k;b+=(a-b)*k;y[i]=b}
 for(let f=0;f<n;f++){const s=f*H;let r=0;for(let i=0;i<W;i++)r+=x[s+i]*x[s+i];e[f]=Math.sqrt(r/W);if(e[f]>1e-4){let sum=0,at=0,best=9,low=0;d[0]=1;for(let t=1;t<=hi;t++){let q=0;for(let i=0;i<W;i++){const v=y[s+i]-y[s+i+t];q+=v*v}sum+=q;d[t]=sum?q*t/sum:1}
   for(let t=lo;t<hi;t++){if(d[t]<best){best=d[t];low=t}if(!at&&d[t]<.16&&d[t]<=d[t+1]){at=t;break}}if(!at)at=low;if(at){const p=d[at-1],q=d[at],z=d[at+1],w=p-2*q+z,u=at+(w>0?Math.max(-1,Math.min(1,.5*(p-z)/w)):0);m[f]=69+12*Math.log2(sr/u/440);c[f]=Math.max(0,1-q)}}
  if(f%12===11)yield f/n}
 return{H:.01,m,c,e,mid:W/2/sr}}
const humSort=A=>Float32Array.from(A).sort(),humPart=(A,q)=>A.length?humSort(A)[Math.min(A.length-1,Math.floor(A.length*q))]:0;
// From the track to notes. key and sc: the key of the song
function humMelody(T,{key,sc}){const n=T.m.length,E=T.e,floor=humPart(E,.12),top=humPart(E,.97),gate=Math.max(floor*2.8,top*.07,8e-4),on=i=>E[i]>gate&&T.c[i]>.62&&T.m[i]===T.m[i],V=[];for(let i=0;i<n;i++)if(on(i)&&i&&on(i-1)&&Math.abs(T.m[i]-T.m[i-1])<.2)V.push(T.m[i]);if(V.length<8)return[];
 // nobody sings exactly at 440: find the shift, a small one if it will do, at which most of it falls onto the key
 const set=new Set(sc.map(s=>(s+key)%12)),off=v=>{const r=Math.round(v);let b=9;for(let k=-2;k<=2;k++)if(set.has(((r+k)%12+12)%12))b=Math.min(b,Math.abs(v-r-k));return b},cost=t=>V.reduce((a,v)=>a+Math.min(.6,off(v+t)),0)/V.length+Math.abs(t)*.09;let sh=0,bc=1e9;for(let t=-6;t<=6;t+=.05){const c=cost(t);if(c<bc-1e-9){bc=c;sh=t}}
 // the most likely line of notes: staying on one costs what the voice is off by, and going to another costs something too, so neither a shake nor a slide makes notes of its own
 const lo=Math.floor(humPart(V,.01)+sh)-2,hi=Math.ceil(humPart(V,.99)+sh)+2,P=[];for(let p=lo;p<=hi;p++)if(set.has((p%12+12)%12))P.push(p);const K=P.length,C=new Float32Array(K+1),back=[];for(let i=0;i<n;i++){const v=on(i),m=T.m[i]+sh;let b=0;for(let k=1;k<=K;k++)if(C[k]<C[b])b=k;const pb=new Int16Array(K+1),N=new Float32Array(K+1);
  for(let k=0;k<=K;k++){const go=C[b]+(k===K||b===K?1.6:4.2);const stay=C[k]<=go;pb[k]=stay?k:b;let q;if(k===K)q=v?1.1:0;else if(!v)q=.45;else{const d=Math.abs(m-P[k]);q=Math.min(d,Math.abs(d-12)+.9,2.6)}N[k]=(stay?C[k]:go)+q}C.set(N);back.push(pb)}
 let k=0;for(let j=1;j<=K;j++)if(C[j]<C[k])k=j;const L=new Int16Array(n);for(let i=n-1;i>=0;i--){L[i]=k;k=back[i][k]}
 let S=[];for(let i=0;i<n;){let j=i;while(j<n&&L[j]===L[i])j++;if(L[i]<K)S.push({a:i,b:j,p:P[L[i]]});i=j}
 // what is passed through on the way from one note to the next is not a note
 S=S.filter((s,i)=>{if(s.b-s.a>=7)return true;const p=S[i-1],q=S[i+1];if(p&&q&&p.b===s.a&&q.a===s.b){p.b=q.a=s.a+s.b>>1;return false}if(q&&q.a===s.b){q.a=s.a;return false}if(p&&p.b===s.a){p.b=s.b;return false}return s.b-s.a>=5});
 // the same note struck again: the voice dips between the two
 const e=E.map((v,i)=>(v+(E[i-1]??v)+(E[i+1]??v))/3),peak=(a,b)=>{let m=0;for(let i=Math.max(0,a);i<Math.min(n,b);i++)m=Math.max(m,e[i]);return m};
 S=S.flatMap(s=>{const o=[];let a=s.a;for(let i=s.a+6;i<s.b-6;i++){if(i-a<6||e[i]>e[i-1]||e[i]>e[i+1])continue;const q=Math.min(peak(Math.max(a,i-14),i),peak(i,Math.min(s.b,i+14)));if(e[i]<q*.5){o.push({a,b:i,p:s.p});a=i}}o.push({...s,a});return o});
 const loud=Math.max(...S.map(s=>peak(s.a,s.b)),1e-9);return S.map(s=>({t:s.a*T.H+T.mid,d:(s.b-s.a)*T.H,p:s.p,v:peak(s.a,s.b)/loud}))}
// Onto the grid. t0: where bar one is, sd: a sixteenth, both in seconds. People come in a little late, all by about the same, so that is taken out first: the lateness that brings most notes onto a line, and more of them onto the strong ones, and that is likely in itself. Half a step late and half a step early look alike, but people are late. at(step): the pitches the band has strings for there
function humFit(N,{t0,sd,sw=0,steps=32,at,kit,lag=.055}){const line=s=>s+(s%2?sw:0),near=u=>{let b=0,d=9;for(let s=Math.floor(u)-1;s<u+2;s++){const q=Math.abs(line(s)-u);if(q<d){d=q;b=s}}return b},u=N.map(n=>(n.t-t0)/sd),late=(()=>{let b=0,c0=1e9;for(let L=-.05;L<=.17;L+=.004){let c=((L-lag)/.05)**2*.055;for(const v of u){const w=v-L/sd,s=near(w);c+=(Math.min(.5,Math.abs(w-line(s)))+(s%2?.07:s%4?.02:0))/u.length}if(c<c0){c0=c;b=L}}return b/sd})();
 let o=N.map((n,i)=>({...n,s:near(u[i]-late),e:u[i]-late+n.d/sd})).filter(n=>n.s>=0&&n.s<steps);if(!o.length)return[];
 if(!kit){// one octave for the whole melody, the one in which most of it has strings, so that its shape stays. Where two fit, the one nearer the middle. What still lies outside is folded back in
  const far=(p,s)=>Math.min(...at(s).map(q=>Math.abs(q-p)));const mid=humPart(o.map(n=>n.p),.5),A0=at(0),heart=(Math.min(...A0)+Math.max(...A0))/2;let K=0,b=1e9;for(let k=-6;k<=6;k++){const c=o.reduce((a,n)=>a+Math.min(far(n.p+12*k,n.s),7)*Math.min(n.d,.5),0)+Math.abs(mid+12*k-heart)*2e-3;if(c<b-1e-9){b=c;K=k}}
  o=o.map(n=>{const A=at(n.s);let p=n.p+12*K;const lo=Math.min(...A)-1.5,hi=Math.max(...A)+1.5;while(p>hi&&p-12>=lo)p-=12;while(p<lo&&p+12<=hi)p+=12;let r=0;A.forEach((q,i)=>{if(Math.abs(q-p)<Math.abs(A[r]-p))r=i});return{...n,r}})}
 // one voice sings one note at a time
 if(!kit)o=o.filter((n,i)=>!o.some((q,j)=>j!==i&&q.s===n.s&&(q.d>n.d||q.d===n.d&&j<i)));o.sort((a,b)=>a.s-b.s);
 return o.map((n,i)=>{const z=kit?n.s+1:Math.min(o[i+1]?.s??steps,steps),len=kit?1:Math.max(1,Math.min(z-n.s,Math.round(n.e-n.s))),v=Math.round(Math.max(.3,Math.min(1,.3+.75*n.v**.8))*20)/20;return[n.s,n.r,len,...(v<.95?[v]:[])]})}
// Hits: each sudden rise, how low or high it is, and how long it takes to die away
function*tapHits(x,sr){const H=Math.round(sr*.003),n=Math.floor(x.length/H),e=new Float32Array(n),B=[new Float32Array(n),new Float32Array(n),new Float32Array(n)];const kl=1-Math.exp(-2*Math.PI*220/sr),kh=1-Math.exp(-2*Math.PI*4200/sr);let a=0,a2=0,h=0,h2=0;
 for(let f=0;f<n;f++){let r=0,l=0,u=0,m=0;for(let i=f*H;i<(f+1)*H;i++){const v=x[i];a+=(v-a)*kl;a2+=(a-a2)*kl;h+=(v-h)*kh;h2+=(v-h-h2)*kh;const w=v-h;r+=v*v;l+=a2*a2;u+=w*w;m+=(h-a)*(h-a)}e[f]=Math.sqrt(r/H);B[0][f]=l;B[1][f]=m;B[2][f]=u;if(f%200===199)yield f/n}
 const floor=humPart(e,.3),top=humPart(e,.995),gate=Math.max(floor*4,top*.09,1.5e-3),O=[];let last=-99;
 for(let f=2;f<n-2;f++){if(e[f]<gate||f-last<26)continue;let q=0,w=0;for(let i=Math.max(0,f-10);i<f-1;i++){q+=e[i];w++}q/=w||1;const pk=Math.max(e[f],e[f+1],e[f+2]);if(pk<q*2.2||e[f]<pk*.35)continue;let p=0;for(let i=f;i<Math.min(n,f+12);i++)p=Math.max(p,e[i]);const s=[0,0,0],z=Math.min(n,f+20);for(let i=f;i<z;i++)for(let k=0;k<3;k++)s[k]+=B[k][i];const t=s[0]+s[1]+s[2]+1e-12;let j=f+3;while(j<n&&j<f+150&&(e[j]>Math.max(p*.12,floor*2.5)))j++;O.push({t:f*H/sr,v:p,lo:s[0]/t,hi:s[2]/t,d:(j-f)*H/sr});last=f}
 const loud=Math.max(...O.map(o=>o.v),1e-9);return O.map(o=>({...o,v:o.v/loud}))}
// a hat is mostly hiss. Of the rest, a kick has hardly any brightness for how low it is, a clap about as much of both
const tapKind=h=>h.hi>.45?'hats':Math.log((h.hi+.004)/(h.lo+.02))<-1.2?'kick':'clap';
