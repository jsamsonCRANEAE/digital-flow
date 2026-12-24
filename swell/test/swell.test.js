// Run: node swell/test/swell.test.js [gestures|audio|files]   (needs playwright; `files` also needs python3 with mido)
const {chromium}=require('playwright'),assert=require('assert'),path=require('path'),fs=require('fs'),os=require('os'),cp=require('child_process');
const url='file://'+path.resolve(__dirname,'../index.html'),T={};let b;
const open=async(o={})=>{const p=await b.newPage({viewport:{width:1280,height:860},acceptDownloads:true,...o});p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));await p.goto(url);await p.waitForTimeout(300);
  p.at=async(bar,unit)=>{const q=await p.evaluate(([a,u])=>[swell.X(a),swell.Y(u)],[bar,unit]),r=await p.locator('#song').boundingBox();return[r.x+q[0],r.y+q[1]]};
  p.drag=async(...pts)=>{const q=[];for(const a of pts)q.push(await p.at(...a));await p.mouse.move(...q[0]);await p.mouse.down();for(const a of q.slice(1))await p.mouse.move(...a,{steps:12});await p.mouse.up()};
  p.S=()=>p.evaluate(()=>JSON.parse(JSON.stringify(swell.S)));p.count=(id,a,z)=>p.evaluate(([id,a,z])=>{let n=0;for(let s=a*16;s<z*16;s++)n+=swell.events(swell.S,s).filter(e=>e.l.id===id).length;return n},[id,a,z]);return p};
const step=(n,f)=>(T[n]=f);

step('gestures',async()=>{let p=await open();
  // Rule: an event sounds only if its height is inside the edges (no exceptions set)
  const bad=await p.evaluate(()=>{const S=swell.starter();S.layers.forEach(l=>l.ov.fill(0));let bad=0,tot=0;for(let s=0;s<S.bars*16;s++){const c=s>>1;for(const e of swell.events(S,s)){tot++;if(S.top[c]>e.i+1||S.bot[c]<e.i)bad++}}return[bad,tot]});console.log('notes checked against the edges:',bad[1]);assert.equal(bad[0],0);assert(bad[1]>1000);
  // A rising edge thins a loop to its skeleton: downbeats survive longest
  const thin=await p.evaluate(()=>{const S=swell.starter(),o=[];for(const t of[5,5.25,5.5,5.75,6]){S.bot.fill(t);S.top.fill(4);const a=[];for(let s=0;s<32;s++)if(swell.events(S,s).some(e=>e.l.id==='hats'))a.push(s);o.push(a)}return o});
  assert.equal(thin[0].length,0);for(let i=1;i<5;i++){assert(thin[i].length>thin[i-1].length);assert(thin[i-1].every(s=>thin[i].includes(s)))}assert(thin[1].includes(0)&&thin[1].includes(16));
  // Draw: pull the top edge up over the intro
  assert.equal(await p.count('bells',0,8),0);await p.drag([1,4],[1.5,0],[7,0]);assert(await p.count('bells',2,7)>10);assert((await p.S()).top.every((t,i,a)=>t>=0&&t<=8));
  await p.click('#undo');assert.equal(await p.count('bells',0,8),0);await p.click('#redo');assert(await p.count('bells',2,7)>10);await p.click('#undo');
  // Edges never cross
  await p.drag([18,2],[20,8],[26,8]);let S=await p.S();assert(S.top.every((t,i)=>t<=S.bot[i]));await p.click('#undo');
  // Step: snaps to 2-bar blocks and whole bands
  await p.click('[data-tool=step]');await p.drag([1,4],[1.2,2.1],[5,2.1]);S=await p.S();for(let c=0;c<48;c++)assert.equal(S.top[c],2);assert.equal(S.top[48],4);
  // Flip: hole inside, island outside, tap again to clear
  await p.click('[data-tool=flip]');const k0=await p.count('kick',12,13),k1=await p.count('kick',13,14);assert(k0>=4);await p.drag([12.5,4.5],[12.5,4.5]);assert.equal(await p.count('kick',12,13),0);assert.equal(await p.count('kick',13,14),k1);
  await p.drag([12.5,4.5],[12.5,4.5]);assert.equal(await p.count('kick',12,13),k0);await p.drag([10.1,.5],[11.9,.5]);assert(await p.count('bells',10,12)>=10);
  // Sections: duplicate, delete, reshape
  let q=await p.locator('#secs button').first();const n0=(await p.S()).bars;await q.click();await p.click('[data-a=dup]');S=await p.S();assert(S.bars>n0);assert.equal(S.top.length,S.bars*8);assert(S.layers.every(l=>l.ov.length===S.bars*4));
  await p.click('#undo');assert.equal((await p.S()).bars,n0);await p.locator('#secs button').nth(1).click();await p.click('[data-m=Silence]');assert((await p.evaluate(()=>swell.sections(swell.S).map(s=>s.n))).includes('Silence'));
  // Reordering a band moves it in the song
  const lb=await p.locator('.lab[data-id=bells]').boundingBox(),t=await p.at(0,3.5);await p.mouse.move(lb.x+20,lb.y+10);await p.mouse.down();await p.mouse.move(lb.x+20,t[1],{steps:8});await p.mouse.up();assert.equal((await p.S()).layers[3].id,'bells');
  // Loop editor
  await p.locator('.lab[data-id=kick]').click();const g=await p.locator('#grid').boundingBox(),k=(await p.S()).layers.find(l=>l.id==='kick').notes.length;await p.mouse.click(g.x+58+(g.width-62)/32*2.5,g.y+20);assert.equal((await p.S()).layers.find(l=>l.id==='kick').notes.length,k+1);
  // Keyboard
  await p.locator('#song').focus();const a=(await p.S()).top[0];await p.keyboard.press('ArrowUp');assert(Math.abs((await p.S()).top[0]-Math.max(0,a-.5))<.01);
  // Autosave
  await p.waitForTimeout(600);const was=JSON.stringify(await p.S());await p.reload();await p.waitForTimeout(300);assert.equal(JSON.stringify(await p.S()),was);
  // Length and tempo changes keep arrays consistent
  await p.click('#setup');await p.selectOption('#bars','32');S=await p.S();assert.equal(S.top.length,256);assert.equal(S.layers[0].ov.length,128);assert.deepEqual(p.errs,[]);
  // Every preset and "New idea" stays valid
  for(const x of await p.locator('#shapes button').all())await x.click();for(const id of['bells','lead','chords','bass','kick','hats','clap','perc']){await p.locator(`.lab[data-id=${id}]`).click();for(let i=0;i<6;i++)await p.click('#dice');const l=(await p.S()).layers.find(l=>l.id===id);assert(l.notes.length&&l.notes.every(([s,r,n])=>s>=0&&s+n<=32&&r>=0&&n>0),id)}assert.deepEqual(p.errs,[]);await p.close()});

step('ride',async()=>{const p=await open();await p.click('#play');await p.waitForTimeout(900);assert(await p.evaluate(()=>swell.playing&&swell.pos>3));
  await p.click('#ride');const x0=(await p.S()).top.slice(0,40),[x,y]=await p.at(10,.02);await p.mouse.move(x,y);await p.mouse.down();await p.waitForTimeout(1500);await p.mouse.up();const S=await p.S();const ch=S.top.slice(0,40).filter((v,i)=>v!==x0[i]&&v===0).length;assert(ch>=3,'rode '+ch);
  await p.click('#play');assert.equal(await p.evaluate(()=>swell.playing),false);
  // looping a section keeps the playhead inside it
  await p.locator('#secs button').first().click();await p.click('[data-a=loop]');await p.evaluate(()=>{swell.S.bpm=180});await p.click('#play');let mx=0;for(let i=0;i<14;i++){await p.waitForTimeout(450);mx=Math.max(mx,await p.evaluate(()=>swell.pos))}const end=await p.evaluate(()=>swell.sections(swell.S)[0].b*16);assert(mx<=end&&mx>end*.6,`${mx} ${end}`);assert.deepEqual(p.errs,[]);await p.close()});

step('layout',async()=>{for(const[w,h,o]of[[360,740,{hasTouch:true,isMobile:true}],[390,844,{hasTouch:true,isMobile:true}],[720,800,{}],[1000,640,{}],[1280,860,{}]]){const p=await open({viewport:{width:w,height:h},...o});
  const r=await p.evaluate(()=>({over:document.documentElement.scrollWidth-innerWidth,secs:document.querySelector('#secs').offsetHeight,stage:document.querySelector('#stage').offsetHeight,head:document.querySelector('header').offsetHeight}));console.log(w+'x'+h,JSON.stringify(r));assert(r.over<=0);assert.equal(r.secs,44);assert(r.stage>=300);for(const v of['loops','pad','edit']){await p.click(`.tabs [data-v=${v}]`);assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),v+' is too wide');if(v==='pad')for(const b of await p.locator('#pad button').all()){const q=await b.boundingBox();assert(q.width>=44&&q.height>=44,'small target '+JSON.stringify(q))}};assert(r.head<=60,'header wraps');
  await p.locator('#secs button').nth(1).click();const q=await p.locator('#pSec').boundingBox();assert(q.x>=0&&q.x+q.width<=w&&q.y>=0&&q.y+q.height<=h);await p.keyboard.press('Escape');assert.deepEqual(p.errs,[]);await p.close()}});

step('audio',async()=>{const p=await open();const r=await p.evaluate(async()=>{const S=swell.starter(),st=b=>{let pk=0,e=0,nan=0;for(let c=0;c<2;c++)for(const v of b.getChannelData(c)){pk=Math.max(pk,Math.abs(v));e+=v*v;if(v!==v)nan++}return{pk:+pk.toFixed(3),db:+(10*Math.log10(e/b.length/2+1e-12)).toFixed(1),nan}};const o={sec:{},lay:{}};
    for(const[n,a,b]of[['intro',0,4],['groove',18,22],['break',26,30],['full',38,42]])o.sec[n]=st(await swell.render(S,a,b));
    for(let i=0;i<8;i++)for(let k=0;k<3;k++){const Q=swell.starter();Q.top.fill(0);Q.bot.fill(8);Q.layers.forEach((l,j)=>{l.ov.fill(0);l.mute=j!==i});Q.layers[i].snd=k;o.lay[Q.layers[i].id+k]=st(await swell.render(Q,0,2))}
    const Z=swell.starter();Z.top.fill(4);Z.bot.fill(4);Z.layers.forEach(l=>l.ov.fill(0));o.silence=st(await swell.render(Z,0,2));return o});
  console.log(JSON.stringify(r.sec),'\n',Object.entries(r.lay).map(([k,v])=>`${k} ${v.db}dB pk${v.pk}`).join(', '));
  for(const v of[...Object.values(r.sec),...Object.values(r.lay)]){assert.equal(v.nan,0);assert(v.db>-50);assert(v.pk<=1,'clips '+v.pk)}assert(r.sec.full.db>r.sec.intro.db&&r.sec.full.db>r.sec.break.db);assert(r.silence.pk<1e-4);await p.close()});

step('files',async()=>{const p=await open();await p.click('#export');const t=Date.now(),[d]=await Promise.all([p.waitForEvent('download',{timeout:55000}),p.click('#doExp')]);const dir=fs.mkdtempSync(path.join(os.tmpdir(),'swell-'));await d.saveAs(dir+'/s.zip');console.log('export took',((Date.now()-t)/1000).toFixed(1)+'s',(fs.statSync(dir+'/s.zip').size/1e6).toFixed(1)+' MB');
  const want=await p.evaluate(()=>{const c={};for(let s=0;s<swell.S.bars*16;s++)for(const e of swell.events(swell.S,s))c[e.l.id]=(c[e.l.id]||0)+1;return c});fs.writeFileSync(dir+'/want.json',JSON.stringify(want));
  console.log(cp.execFileSync('python3',['-I','-c',`
import sys,json,zipfile,wave,io,mido
d=sys.argv[1];z=zipfile.ZipFile(d+'/s.zip');assert z.testzip() is None
w=wave.open(io.BytesIO(z.read('swell-song.wav')));print('wav',w.getnchannels(),'ch',w.getframerate(),'Hz',round(w.getnframes()/w.getframerate(),1),'s')
m=mido.MidiFile(file=io.BytesIO(z.read('swell-song.mid')));want=json.load(open(d+'/want.json'));got={t.name.lower():sum(x.type=='note_on' and x.velocity>0 for x in t) for t in m.tracks[1:]}
assert got==want,(got,want);assert w.getsampwidth()==3 and w.getframerate()==48000;assert all(0<=x.note<128 for t in m.tracks for x in t if x.type=='note_on')
print('midi',len(m.tracks),'tracks',round(m.length,1),'s',sum(got.values()),'notes; markers',[x.text for x in m.tracks[0] if x.type=='marker'])`,dir]).toString().trim());fs.rmSync(dir,{recursive:true});assert.deepEqual(p.errs,[]);await p.close()});

// A stand-in for a Bluetooth game controller with the standard layout
const PAD=()=>{window.buzzes=[];window.gp={id:'Test Pad',connected:true,mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0})),vibrationActuator:{playEffect:(t,o)=>{buzzes.push(o);return Promise.resolve()}}};window.gpOn=false;navigator.getGamepads=()=>gpOn?[gp,null]:[null,null];window.btn=(i,v)=>{gp.buttons[i]={pressed:v>.1,value:v}}};
step('pad',async()=>{const p=await open();await p.addInitScript(PAD);await p.reload();await p.waitForTimeout(300);const w=ms=>p.waitForTimeout(ms),btn=(i,v)=>p.evaluate(([i,v])=>btn(i,v),[i,v]),ax=(...a)=>p.evaluate(a=>{gp.axes=a},a),lit=id=>p.locator(`.lab[data-id=${id}]`).evaluate(e=>e.classList.contains('on'));
  await p.evaluate(()=>gpOn=true);await w(150);assert.equal(await p.locator('#dock').getAttribute('data-v'),'pad');
  // Plays without the song running, in key, and stops when released
  const loud=()=>p.evaluate(async()=>{const a=swell.ctx.createAnalyser();a.fftSize=4096;swell.G.out.connect(a);let m=0;for(let i=0;i<5;i++){await new Promise(r=>setTimeout(r,60));const f=new Float32Array(4096);a.getFloatTimeDomainData(f);m=Math.max(m,...f.map(Math.abs))}return m});
  await ax(0,1,0,0);await w(200);const on=await loud();assert(on>.02,'stick is silent '+on);assert.equal(await p.locator('.ring span.on').first().textContent(),'A');await ax(0,0,0,0);await w(1800);assert(await loud()<on/8,'note hangs');
  // Squeezing without Keep changes what you hear, not the song
  await p.evaluate(()=>swell.seek(37*16));await btn(9,1);await w(120);await btn(9,0);await w(300);assert(await p.evaluate(()=>swell.playing));assert(await lit('bells'));const before=JSON.stringify(await p.S());
  await btn(6,1);await w(200);assert(!(await lit('bells'))&&!(await lit('bass'))&&await lit('kick'));await btn(6,0);await btn(7,1);await w(200);assert(await lit('bells')&&!(await lit('kick')));await btn(7,0);await w(100);assert.equal(JSON.stringify(await p.S()),before);assert((await p.evaluate(()=>buzzes.filter(b=>b.duration===55&&b.startDelay<200).length))>=1,'no rumble');
  // Keep writes the squeeze and the release, and one Undo takes it all back
  await p.evaluate(()=>swell.seek(8*16));await w(150);await btn(5,1);await w(80);await btn(5,0);assert(await p.evaluate(()=>swell.keep));const to=s=>p.waitForFunction(s=>swell.pos>=s,s);await to(8*16+3);await btn(6,1);await btn(7,1);await to(8*16+14);await btn(6,0);await btn(7,0);await to(8*16+28);await btn(5,1);await w(80);await btn(5,0);
  let S=await p.S();const seg=S.top.slice(64,64+24),sb=S.bot.slice(64,64+24);assert(seg.filter(v=>v===4).length>=3&&seg.includes(0),'squeeze then swell '+seg);assert(sb.includes(8)&&sb.includes(4));assert(S.top.every((t,i)=>t<=S.bot[i]));await btn(4,1);await w(80);await btn(4,0);assert.equal(JSON.stringify(await p.S()),before);
  // Keep writes notes into the loop on the sixteenth grid, and effects into the song
  const lead0=S.layers.find(l=>l.id==='lead').notes.length;await btn(15,1);await w(60);await btn(15,0);await btn(5,1);await w(80);await btn(5,0);await ax(.0,-1,-1,0);await w(500);await ax(0,0,0,0);await btn(3,1);await w(60);await btn(3,0);await w(200);await btn(5,1);await w(80);await btn(5,0);S=await p.S();
  const ld=S.layers.find(l=>l.id==='lead').notes;assert(ld.some(n=>n[1]===4&&n[2]>=2),'held note '+JSON.stringify(ld));assert(ld.every(([a,,n])=>Number.isInteger(a)&&a+n<=32));assert(S.fx.x.filter(v=>v<-.9).length>=2,'dark effect kept');assert(S.fx.y.every(v=>Math.abs(v)<.1));
  // Hold keeps the effect after the stick springs back
  await ax(0,0,0,-1);await w(60);await btn(11,1);await w(60);await btn(11,0);await ax(0,0,0,0);await w(100);assert(await p.evaluate(()=>swell.G.fx[1]>.9));await btn(11,1);await w(60);await btn(11,0);await w(60);assert(await p.evaluate(()=>Math.abs(swell.G.fx[1])<.1));
  await btn(9,1);await w(60);await btn(9,0);
  // Teaching a non-standard controller: button 12 becomes Kick, an axis becomes a trigger, the rest is skipped
  await p.click('#teach');await w(60);await btn(12,1);await w(60);await btn(12,0);await w(60);for(let i=1;i<8;i++){await p.click('#skip')}await p.evaluate(()=>gp.axes=[0,0,0,0,-1]);await p.click('#teach');await p.click('#teach');await w(60);await btn(12,1);await w(60);await btn(12,0);await w(60);for(let i=1;i<8;i++)await p.click('#skip');await p.evaluate(()=>gp.axes=[0,0,0,0,1]);await w(60);await p.evaluate(()=>gp.axes=[0,0,0,0,-1]);await w(60);while(await p.locator('#skip').isVisible()){await p.click('#skip');await w(60)}
  await btn(12,1);await w(60);assert(await p.evaluate(()=>swell.C.kick===1&&!swell.C.bells));await btn(12,0);await p.evaluate(()=>gp.axes=[0,0,0,0,0]);await w(60);assert(await p.evaluate(()=>Math.abs(swell.C.lt-.5)<.05));assert.deepEqual(p.errs,[]);await p.close()});

step('fx',async()=>{const p=await open();
  // The exported mix starts exactly on bar 1, so it lines up with the MIDI
  const at=await p.evaluate(async()=>{const S=swell.starter();S.layers.forEach(l=>{l.mute=l.id!=='kick';l.ov.fill(0)});S.top.fill(0);S.bot.fill(8);const x=(await swell.render(S,0,1,null,96000)).getChannelData(0);let m=0;for(let i=0;i<20000;i++)m=Math.max(m,Math.abs(x[i]));return x.findIndex(v=>Math.abs(v)>m*.1)/96});console.log('first kick reaches 10% at',at.toFixed(2),'ms');assert(at<1.5);
  const r=await p.evaluate(async()=>{const band=(b,lo,hi,a=0,z=1)=>{const x=b.getChannelData(0),n=8192;let e=0;for(let o=Math.floor(x.length*a);o+n<x.length*z;o+=n*3)for(let k=0;k<14;k++){const f=lo*(hi/lo)**(k/13),w=2*Math.cos(2*Math.PI*f/b.sampleRate);let s=0,t=0;for(let i=0;i<n;i++){const v=x[o+i]*(.5-.5*Math.cos(2*Math.PI*i/n))+w*s-t;t=s;s=v}e+=s*s+t*t-w*s*t}return 10*Math.log10(e+1e-9)};
    const go=async(x,y)=>{const S=swell.starter();S.top.fill(0);S.bot.fill(8);S.fx.x.fill(x);S.fx.y.fill(y);const b=await swell.render(S,0,2);let pk=0;for(const v of b.getChannelData(0))pk=Math.max(pk,Math.abs(v));return{lo:band(b,50,150,0,.6),hi:band(b,3000,9000,0,.6),tail:band(b,200,2000,.72,1),pk}};return{dry:await go(0,0),dark:await go(-1,0),thin:await go(1,0),space:await go(0,1),grit:await go(0,-1)}});
  for(const[k,v]of Object.entries(r))console.log(k.padEnd(6),Object.entries(v).map(([a,b])=>a+' '+b.toFixed(1)).join('  '));assert(r.dark.hi<r.dry.hi-20&&r.dark.lo>r.dry.lo-8);assert(r.thin.lo<r.dry.lo-20&&r.thin.hi>r.dry.hi-8);assert(r.space.tail>r.dry.tail+10);assert(r.grit.hi>r.dry.hi+3);for(const v of Object.values(r))assert(v.pk<=1);await p.close()});

const wavFile=(sr,ch,bits)=>{const n=ch[0].length,w=bits/8,b=Buffer.alloc(44+n*ch.length*w);b.write('RIFF',0);b.writeUInt32LE(36+n*ch.length*w,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(bits===32?3:1,20);b.writeUInt16LE(ch.length,22);b.writeUInt32LE(sr,24);b.writeUInt32LE(sr*ch.length*w,28);b.writeUInt16LE(ch.length*w,32);b.writeUInt16LE(bits,34);b.write('data',36);b.writeUInt32LE(n*ch.length*w,40);let o=44;for(let i=0;i<n;i++)for(const c of ch){if(bits===32)b.writeFloatLE(c[i],o);else b.writeIntLE(Math.round(c[i]*(2**(bits-1)-1)),o,w);o+=w}return b};
step('loops',async()=>{const p=await open(),sr=96000,L=sr*4,t=Float64Array.from({length:L},(_,i)=>i/sr); // two bars at 120 BPM
  const beat=t.map((x,i)=>{const d=x%.5;return .8*Math.exp(-d*60)*Math.sin(2*Math.PI*900*d)}),tone=t.map(x=>.4*Math.sin(2*Math.PI*440*x)+.2*Math.sin(2*Math.PI*30000*x));
  const evs=()=>p.evaluate(()=>{const o=[];for(let s=0;s<1024;s++)for(const e of swell.events(swell.S,s))o.push([s+e.l.id+e.row,e.v]);return o}),ev0=await evs(),top0=(await p.S()).top;
  await p.click('.tabs [data-v=loops]');await p.setInputFiles('#files',[{name:'beat 120bpm.wav',mimeType:'audio/wav',buffer:wavFile(sr,[beat],24)}]);await p.waitForFunction(()=>swell.S.layers.length===9&&swell.ready.size);
  let S=await p.S();let l=S.layers.find(l=>l.clip);assert.equal(l.clip.bars,2);assert.equal(l.clip.sr,96000);assert.equal(S.spine,5);assert.equal(S.layers.indexOf(l),4);
  // The rest of the song sounds exactly as before, and taking the loop out restores the shape
  const ev1=await evs();assert.equal(ev1.length,ev0.length);assert(ev1.every(([k,v],i)=>k===ev0[i][0]&&Math.abs(v-ev0[i][1])<.011));
  // 120 BPM material in a 112 BPM song: right length, beats on the grid
  const q=await p.evaluate(()=>{const b=[...swell.ready.values()].pop(),x=b.getChannelData(0),bl=b.length/8,o=[];for(let k=0;k<8;k++){let m=0,at=0;const a=Math.round(k*bl);for(let j=-1500;j<3000;j++){const v=Math.abs(x[(a+j+x.length)%x.length]);if(v>m)m=v}for(let j=-1500;j<3000;j++)if(Math.abs(x[(a+j+x.length)%x.length])>m*.5){at=j;break}o.push(+(at/b.sampleRate*1000).toFixed(1))}return{len:b.length,rate:b.sampleRate,o}});assert.equal(q.len,Math.round(480/112*q.rate));console.log('stretched beats off the grid by (ms):',q.o.join(' '));assert(q.o.every(v=>Math.abs(v)<2));
  // Pitch is kept when stretching, and the loop is untouched when the tempo matches
  const z=await p.evaluate(async()=>{const x=Float32Array.from({length:384000},(_,i)=>.4*Math.sin(2*Math.PI*440*i/96000)),[y]=swell.stretch([x],411429,96000),g=(a,f)=>{let s=0,c=0;for(let i=0;i<a.length;i++){s+=a[i]*Math.sin(2*Math.PI*f*i/96000);c+=a[i]*Math.cos(2*Math.PI*f*i/96000)}return Math.hypot(s,c)/a.length*2};let pk=0;for(const v of y)pk=Math.max(pk,Math.abs(v));let e=0,n=0;const N=8192;for(let o=0;o+N<y.length;o+=N*4){e+=g(y.subarray(o,o+N),440);n++}return{at440:e/n,at411:g(y.subarray(0,N*4),411.4),pk,n:y.length}});console.log('stretch',JSON.stringify(z));assert.equal(z.n,411429);assert(z.at440>.33&&z.at411<.06&&z.pk<.5);
  const J=await p.evaluate(()=>{const sr=48000,n=sr*2,x=new Float32Array(n);for(let k=0;k<16;k++)for(let i=0;i<4000;i++)x[Math.round(k*n/16)+i]+=(k%4?.45:.8)*Math.exp(-i/600)*Math.sin(2*Math.PI*(k%2?1800:180)*i/sr);const o={};for(const r of[.8,.93,1.07,1.25]){const out=Math.round(n*r),[y]=swell.stretch([x],out,sr);let w=0,miss=0;for(let k=0;k<16;k++){const a=Math.round(k*out/16);let m=0;for(let j=-500;j<1500;j++)m=Math.max(m,Math.abs(y[(a+j+out)%out]));if(m<.3)miss++;for(let j=-500;j<1500;j++)if(Math.abs(y[(a+j+out)%out])>m*.4){w=Math.max(w,Math.abs(j)/sr*1000);break}}o[r]=[+w.toFixed(1),miss]}return o});console.log('sixteenths, worst timing error in ms and lost hits by stretch ratio:',JSON.stringify(J));assert(Object.values(J).every(([w,m])=>w<4&&!m));
  await p.click('.tabs [data-v=edit]');await p.click('#match');await p.waitForTimeout(500);assert.equal((await p.S()).bpm,120);const same=await p.evaluate(async()=>{const l=swell.S.layers.find(l=>l.clip);await swell.prepAll();const b=[...swell.ready].filter(([k])=>k.includes('|120|96000')).pop()[1].getChannelData(0),a=swell.AUD.get(l.clip.id).ch[0];let d=0;for(let i=0;i<a.length;i++)d=Math.max(d,Math.abs(a[i]-b[i]));return d});assert.equal(same,0);
  // The shape thins your audio slice by slice: with the edge halfway only the beats remain, with it closed nothing does
  const thin=await p.evaluate(async()=>{const S=JSON.parse(JSON.stringify(swell.S)),i=S.layers.findIndex(l=>l.clip),out={};S.layers.forEach((l,j)=>{l.mute=j!==i;l.ov.fill(0)});S.bot.fill(9);for(const[n,u]of[['open',i],['quarter',i+.75],['tenth',i+.9],['shut',i+1]]){S.top.fill(u);const b=await swell.render(S,0,2),x=b.getChannelData(0);out[n]=Array.from({length:8},(_,k)=>{let m=0;for(let j=Math.floor(k*22050);j<k*22050+9000;j++)m=Math.max(m,Math.abs(x[j]));return m>.05?1:0}).join('')}return out});console.log('beats heard',JSON.stringify(thin));assert.equal(thin.open,'11111111');assert.equal(thin.shut,'00000000');assert.equal(thin.quarter,'11111111');const n4=[...thin.tenth].filter(c=>c==='1').length;assert(n4>0&&n4<8);
  // Tap a slice to silence it; undo brings it back
  const g=await p.locator('#grid').boundingBox();await p.mouse.click(g.x+4+(g.width-8)/32*.5,g.y+60);assert.deepEqual((await p.S()).layers.find(l=>l.clip).clip.off,[0]);await p.click('#undo');assert.deepEqual((await p.S()).layers.find(l=>l.clip).clip.off,[]);
  // Survives closing the page, and 30 kHz content survives import
  await p.click('.tabs [data-v=loops]');await p.click('[data-side=r]');await p.setInputFiles('#files',[{name:'Tone.wav',mimeType:'audio/wav',buffer:wavFile(sr,[tone,tone],32)}]);await p.waitForFunction(()=>swell.S.layers.length===10);S=await p.S();assert.equal(S.spine,5);assert(S.layers[5].clip);assert.equal(await p.evaluate(()=>{const a=swell.AUD.get(swell.S.layers[5].clip.id);return swell.ceiling(a.ch,a.sr)}),96000);
  assert.equal(await p.evaluate(()=>{const a=swell.AUD.get(swell.S.layers[5].clip.id),N=a.ch[0].length;let x=a.ch[0].map((v,i)=>.4*Math.sin(2*Math.PI*440*i/96000)+(Math.random()-.5)*.05);const k=Array.from({length:255},(_,i)=>{const n=i-127,h=.5-.5*Math.cos(2*Math.PI*(i+.5)/255),f=23500/96000;return h*(n?Math.sin(2*Math.PI*f*n)/(Math.PI*n):2*f)}),y=new Float32Array(120000);for(let i=255;i<y.length;i++){let s=0;for(let j=0;j<255;j++)s+=k[j]*x[i-j];y[i]=s}return swell.ceiling([y.subarray(300)],96000)}),48000);
  await p.waitForTimeout(700);await p.reload();await p.waitForFunction(()=>swell.AUD.size===2);await p.click('.tabs [data-v=loops]');await p.waitForTimeout(200);assert.equal(await p.locator('#lib > div').count(),2);
  // Taking both loops out returns the original edges
  await p.click('.tabs [data-v=edit]');for(let i=0;i<2;i++){await p.locator('.lab').nth(await p.evaluate(()=>swell.S.layers.findIndex(l=>l.clip))).click();await p.click('#drop')}S=await p.S();assert.equal(S.spine,4);assert.deepEqual(S.top,top0);
  // Unreadable files are refused politely; songs saved by the first version still open
  await p.click('.tabs [data-v=loops]');await p.setInputFiles('#files',[{name:'notes.wav',mimeType:'audio/wav',buffer:Buffer.from('not audio')}]);await p.waitForFunction(()=>/Couldn’t read/.test(document.querySelector('#say').textContent));
  await p.evaluate(()=>{const o=swell.starter();delete o.fx;delete o.spine;window.onbeforeunload=null;localStorage.setItem('swell.v1',JSON.stringify(o))});await p.reload();await p.waitForTimeout(300);assert.equal((await p.S()).fx.x.length,512);assert.deepEqual(p.errs,[]);await p.close()});

(async()=>{const pick=process.argv.slice(2),run=Object.keys(T).filter(n=>!pick.length||pick.includes(n));b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});let bad=0;for(const n of run)try{await T[n]();console.log('ok   '+n)}catch(e){bad++;console.log('FAIL '+n+'\n'+(e.stack||e).toString().split('\n').slice(0,9).join('\n'))}await b.close();process.exit(bad?1:0)})();
