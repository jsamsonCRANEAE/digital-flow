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
  const r=await p.evaluate(()=>({over:document.documentElement.scrollWidth-innerWidth,secs:document.querySelector('#secs').offsetHeight,stage:document.querySelector('#stage').offsetHeight,head:document.querySelector('header').offsetHeight}));console.log(w+'x'+h,JSON.stringify(r));assert(r.over<=0);assert.equal(r.secs,44);assert(r.stage>=300);assert(r.head<=60,'header wraps');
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
assert got==want,(got,want);assert all(0<=x.note<128 for t in m.tracks for x in t if x.type=='note_on')
print('midi',len(m.tracks),'tracks',round(m.length,1),'s',sum(got.values()),'notes; markers',[x.text for x in m.tracks[0] if x.type=='marker'])`,dir]).toString().trim());fs.rmSync(dir,{recursive:true});assert.deepEqual(p.errs,[]);await p.close()});

(async()=>{const pick=process.argv.slice(2),run=Object.keys(T).filter(n=>!pick.length||pick.includes(n));b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});let bad=0;for(const n of run)try{await T[n]();console.log('ok   '+n)}catch(e){bad++;console.log('FAIL '+n+'\n'+(e.stack||e).toString().split('\n').slice(0,9).join('\n'))}await b.close();process.exit(bad?1:0)})();
