"""Copy to your folder and edit. Builds patch.json and page.html from the shared base, and stops at the first edit that does not fit.
Give every edit as small a piece of the existing text as is unique. Others will change other parts of the same long lines."""
import json,subprocess,sys
T='/tmp/claude-0/s/337729974684/scratchpad/team/';BASE=T+'base.html'
P=[]
def r(old,new,why=''):P.append({'old':old,'new':new,'why':why})
def after(old,new,why=''):r(old,old+new,why)
def before(old,new,why=''):r(old,new+old,why)
# --- where new things go. These four markers stay in the page exactly once, so everyone can use them
def css(t):before('</style>',t+'\n','css')
def html(t):before('<div id="say" role="status"></div>',t+'\n','html')          # popups. Panels go inside #dock
def js(t):before('/* ---- boot ---- */',t+'\n\n','js')                          # one block that starts with /* ---- your feature, in words ---- */
def expose(names):before('get casting(){',names+',','for tests')
# --- your edits below. Long new code is easier to keep in its own file: js(open('feature.js').read())

after('<button id="dice">New idea</button>','<button id="hum">Hum it</button><button id="humS" hidden>Share with the other drums</button>','the button')
r("$('dice').hidden=!!c;","$('dice').hidden=!!c;humUI();",'its words follow the band')
r("ev=events(S,step).filter(e=>!G.skip","ev=events(S,step).filter(e=>e.l.id!==G.hush&&!G.skip",'what is being written is not heard meanwhile')
r("for(const e of ranked(l,shown.bar).all){const h=fat*","humDraw(g,off,cw,y0,rh);for(const e of hm&&hm.id===l.id?[]:ranked(l,shown.bar).all){const h=fat*",'empty strings, filling up as someone sings')
r("const busy=()=>{const b=rec||roll.on;","const busy=()=>{const b=rec||roll.on||hm;",'')
r("async function roll(ins){","async function roll(ins){if(hm)humStop();",'')
r("const mark=()=>{","const mark=()=>{humOver();",'')
css('''/* while it listens, only that matters */
#ef.hears #sounds,#ef.hears label,#ef.hears #dice,#ef.hears #clear,#ef.hears #mute,#ef.hears #up,#ef.hears #down{visibility:hidden}#ef.hears #hum{min-width:164px;background:var(--rec);color:var(--bg)}
@media(max-width:600px){#ef>span.row{flex-wrap:nowrap;gap:2px;width:100%}#ef>span.row button{padding:0 7px;font-size:14px;flex:0 0 auto}#ef>span.row #up,#ef>span.row #down{min-width:44px;padding:0}#ef.hears #dice{display:none}#ef>span.row #humS:not([hidden])~*{display:none}}''')
js(open('feature.js',encoding='utf8').read().rstrip())
expose('pitch,humTrack,humMelody,humFit,tapHits,tapKind,humAir,get hm(){return hm}')

# --- end
json.dump(P,open('patch.json','w'),ensure_ascii=False,indent=1)
sys.exit(subprocess.run([sys.executable,T+'apply.py',BASE,'page.html','.']).returncode or subprocess.run([T+'chk.sh','page.html']).returncode)
