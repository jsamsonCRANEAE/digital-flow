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

# --- end
json.dump(P,open('patch.json','w'),ensure_ascii=False,indent=1)
sys.exit(subprocess.run([sys.executable,T+'apply.py',BASE,'page.html','.']).returncode or subprocess.run([T+'chk.sh','page.html']).returncode)
