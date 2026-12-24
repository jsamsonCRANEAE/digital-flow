# python3 fetch.py [part of]   e.g. three at once: 0 3, 1 3, 2 3
import sys,os,pickle,threading
from concurrent.futures import ThreadPoolExecutor
from slakh import *
part,of=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (0,1)
os.makedirs('slakh',exist_ok=True)
if not os.path.exists('slakh/keys%d.pkl'%part):
    ks=ls('data/datasets/slakh/slakh_multi_full_test')+ls('data/datasets/slakh/slakh_multi_full_validation')
    pickle.dump(ks,open('slakh/keys%d.pkl'%part,'wb'))
ks=pickle.load(open('slakh/keys%d.pkl'%part,'rb'))
def go(k):
    f='slakh/'+k[0].split('/')[-1].replace(':','_')+'.p'
    if os.path.exists(f):return 'ok'
    try:r=shard(*k)
    except Exception as e:return f'{k[0][-60:]} size={k[1]} {e!r}'
    pickle.dump(r,open(f,'wb'));return 'ok'
with ThreadPoolExecutor(16) as ex:res=list(ex.map(go,ks[part::of]))
bad=[r for r in res if r!='ok'];print(part,len(res),'shards',len(bad),'bad');print(*bad[:4],sep='\n')
