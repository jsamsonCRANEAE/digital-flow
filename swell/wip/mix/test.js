step('mix',async()=>{let p=await open();const w=ms=>p.waitForTimeout(ms),at=id=>p.locator(`#roomL [data-m=${id}]`),lay=async id=>(await p.S()).layers.find(l=>l.id===id),mid=async l=>{await still();const r=await l.boundingBox();return[r.x+r.width/2,r.y+r.height/2]},still=()=>p.waitForFunction(()=>swell.room_.pt.length&&!swell.room_.d&&!swell.room_.go),says=(id,t)=>p.waitForFunction(([i,t])=>new RegExp(t).test(document.querySelector(`#roomL [data-m=${i}]`)?.getAttribute('aria-label')),[id,t],{timeout:5000});
  // the room: a name is dragged, and that is one step back
  await p.click('.tabs [data-v=mix]');const was=JSON.stringify(await p.S());await says('bass','^Bass, centre, near$');
  let[x,y]=await mid(at('hats'));await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+200,y+2,{steps:8});await p.mouse.up();let l=await lay('hats');assert(l.pan>.3&&l.far===undefined&&l.vol===.7,'sideways only: '+JSON.stringify([l.pan,l.far,l.vol]));await says('hats','^Hats, right, near$');await p.click('#undo');assert.equal(JSON.stringify(await p.S()),was);
  [x,y]=await mid(at('bells'));await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x-160,y-70,{steps:8});await p.mouse.up();l=await lay('bells');assert(l.pan<-.2&&l.vol<.5&&l.far>.5,JSON.stringify([l.pan,l.far,l.vol]));
  // the loudness in its editor is the same thing: it shows it, and moves it
  await p.evaluate(()=>swell.openBand('bells'));assert(Math.abs(await p.locator('#vol').inputValue()-l.vol)<.011);await p.locator('#vol').fill('0.9');l=await lay('bells');assert(l.far<.15);await p.click('.tabs [data-v=mix]');await says('bells','left, close up$');
  // twice on a name puts it back, and so does a key
  [x,y]=await mid(at('bells'));await p.mouse.dblclick(x,y);assert.equal(JSON.stringify(await lay('bells')),JSON.stringify(JSON.parse(was).layers.find(l=>l.id==='bells')));
  await at('lead').focus();for(let i=0;i<4;i++)await p.keyboard.press('ArrowRight');for(let i=0;i<6;i++)await p.keyboard.press('ArrowUp');l=await lay('lead');assert.equal(l.pan,.4);assert(l.far>.6);await says('lead','right, further back$');assert.equal(await p.textContent('#mixW'),'right, further back');await p.keyboard.press('Home');assert.equal((await lay('lead')).pan,undefined);
  // an effect on a built-in band, reached from its point
  await at('clap').click();await p.click('#mixF [data-x=Echo]');assert.equal((await lay('clap')).eff.echo,.5);await says('clap','Echo$');await p.click('#mixF [data-x=Clean]');assert.equal(JSON.stringify(await lay('clap')),JSON.stringify(JSON.parse(was).layers.find(l=>l.id==='clap')));
  // while it plays every band shows how loud it is
  await p.evaluate(()=>swell.seek(40*16));await p.click('#play');await p.waitForFunction(()=>swell.S.layers.every(l=>(window.top_??={})[l.id]=Math.max(top_[l.id]||0,swell.room_.lv[l.id]||0))&&Object.values(top_).every(v=>v>.1),null,{timeout:9000});await p.click('#play');
  // what is heard. In the mix: sides, distance, and lows that stay in the middle
  const r=await p.evaluate(async()=>{const go=async(id,o)=>{const S=swell.starter();S.top.fill(0);S.bot.fill(8);S.layers.forEach(l=>{l.ov.fill(0);l.mute=l.id!==id;if(l.id===id)Object.assign(l,o)});const b=await swell.render(S,0,2,null,48000);return[b.getChannelData(0),b.getChannelData(1)]},en=(x,a=0,z=x.length)=>{let e=0;for(let i=a;i<z;i++)e+=x[i]*x[i];return e},dB=(a,b)=>10*Math.log10(a/b),low=x=>{for(let k=0;k<4;k++){const o=new Float32Array(x.length);let a=0;for(let i=0;i<x.length;i++)o[i]=a+=(x[i]-a)*.0117;x=o}return x};
    const h=await go('hats',{}),hl=await go('hats',{pan:-1}),hf=await go('hats',{vol:.2,far:.89}),hq=await go('hats',{vol:.2}),b=await go('bass',{}),bl=await go('bass',{pan:-1}),e=x=>en(x[0])+en(x[1]),tail=x=>en(x[0],2.15e5,2.6e5)/en(x[0],0,2e5);
    return{side:dB(en(hl[0]),en(hl[1])),same:await swell.lufs(hl,48000)-await swell.lufs(h,48000),room:dB(tail(hf),tail(hq)),low:dB(en(low(bl[0])),en(low(bl[1]))),kept:dB(en(low(bl[0]))+en(low(bl[1])),en(low(b[0]))+en(low(b[1])))}});
  console.log('hats hard left',r.side.toFixed(1)+' dB to the left,',r.same.toFixed(1)+' LU louder; far away',r.room.toFixed(1)+' dB more tail; bass hard left: lows',r.low.toFixed(2)+' dB apart,',r.kept.toFixed(2)+' dB changed');assert(r.side>20&&Math.abs(r.same)<1.5&&r.room>6&&Math.abs(r.low)<1.5&&Math.abs(r.kept)<1);
  // the meter, on the two signals the broadcasters’ own test names: 1 kHz at -23 and at -33 dBFS in both channels. And a wave whose peaks fall between the samples
  const m=await p.evaluate(async()=>{const t=(a,f,ph=0,n=48000*8)=>{const x=Float32Array.from({length:n},(_,i)=>a*Math.sin(2*Math.PI*f*i/48000+ph));return[x,x]},o=[];for(const d of[-23,-33])o.push(await swell.lufs(t(10**(d/20),1000),48000));o.push(20*Math.log10((await swell.mixPeaks(t(.5,12000,Math.PI/4).map(x=>x.map((v,i)=>v*Math.min(1,i/4e4,(x.length-i)/4e4))))).top));return o});
  console.log('meter',m.map(v=>v.toFixed(2)).join(', '));assert(Math.abs(m[0]+23)<.1&&Math.abs(m[1]+33)<.1&&Math.abs(m[2]+6.02)<.15);
  // how it leaves: at the loudness asked for, never over -1 dB between the samples either
  const o=await p.evaluate(async()=>{const S=swell.starter(),b=await swell.render(S,38,44,null,48000),out=[];for(const w of[0,-14,-9]){const q=await swell.mixLeave(b,w,{});out.push([w,await swell.lufs(q.ch,48000),20*Math.log10((await swell.mixPeaks(q.ch)).top),q.held])}return out});
  console.log('leaves',o.map(q=>q.map(v=>v.toFixed(2)).join(' / ')).join(', '));for(const q of o)assert(q[2]<=-1);assert(Math.abs(o[0][2]+1.03)<.02&&o[0][3]===0);assert(Math.abs(o[1][1]+14)<.1);assert(Math.abs(o[2][1]+9)<.1||o[2][3]>6.9);
  // each band as its own file, from the Export box: same start, same length, and together they are the mix
  await p.evaluate(()=>{const S=swell.starter();S.layers.forEach(l=>{l.snd=0;l.mute=!['kick','hats','bass','chords'].includes(l.id)});Object.assign(S.layers[5],{pan:.5});swell.S=S;swell.arrange([[38,42]])});await p.click('#export');await p.click('#stems');await p.click('#loudL [data-l="-14"]');assert.equal((await p.S()).loud,-14);
  await p.click('#doLoud');await p.waitForFunction(()=>/This song is −\d/.test(document.querySelector('#loudN').textContent),null,{timeout:40000});console.log(await p.textContent('#loudN'));
  const[d]=await Promise.all([p.waitForEvent('download',{timeout:55000}),p.click('#doExp')]),dir=fs.mkdtempSync(path.join(os.tmpdir(),'swell-'));await d.saveAs(dir+'/s.zip');
  console.log(cp.execFileSync('python3',['-I','-c',`
import sys,zipfile,wave,io,array,math
z=zipfile.ZipFile(sys.argv[1]+'/s.zip');assert z.testzip() is None
def rd(n):
    w=wave.open(io.BytesIO(z.read(n)));b=w.readframes(w.getnframes());a=array.array('i');p=bytearray(len(b)//3*4);p[1::4]=b[0::3];p[2::4]=b[1::3];p[3::4]=b[2::3];a.frombytes(bytes(p));return a
N=sorted(n for n in z.namelist() if n.startswith('bands/'));assert N==['bands/Bass.wav','bands/Chords.wav','bands/Hats.wav','bands/Kick.wav'],N
m=rd('swell-song.wav');B=[rd(n) for n in N];assert all(len(b)==len(m) for b in B)
e=d=0
for i in range(0,len(m),7):
    v=m[i];e+=v*v;q=v-sum(b[i] for b in B);d+=q*q
r=10*math.log10(d/e+1e-20);print('bands add up to the saved mix within %.1f dB'%r);assert r<-25`,dir]).toString().trim());fs.rmSync(dir,{recursive:true});assert(await p.locator('#pExp').isHidden());assert.deepEqual(p.errs,[]);await p.close();
  // twelve bands on a phone: every name can be taken hold of, none on top of another
  p=await open({viewport:{width:390,height:844},hasTouch:true,isMobile:true});await p.evaluate(()=>{const S=swell.starter(),mk=(id,name)=>({id,name,c:'#e9c46a',notes:[],ov:Array(256).fill(0),vol:.7,mute:false,parts:[]});S.layers.push(mk('t1','Voice'),mk('t2','A room with a long name'));S.layers.unshift(mk('t3','Guitar'),mk('t4','Hum'));S.spine=6;swell.S=S});await p.click('.tabs [data-v=mix]');await still();
  const q=await p.evaluate(()=>({over:document.documentElement.scrollWidth-innerWidth,b:[...document.querySelectorAll('#roomL button')].map(b=>{const r=b.getBoundingClientRect();return[r.left,r.top,r.right,r.bottom]})}));assert(q.over<=0);assert.equal(q.b.length,12);q.b.forEach((a,i)=>{assert(a[2]-a[0]>=40&&a[3]-a[1]>=40&&a[0]>=0&&a[2]<=390);q.b.slice(i+1).forEach(b=>assert(a[2]<=b[0]+1||b[2]<=a[0]+1||a[3]<=b[1]+1||b[3]<=a[1]+1,'names overlap'))});assert.deepEqual(p.errs,[]);await p.close()});
