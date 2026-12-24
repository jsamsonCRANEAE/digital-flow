# python3 order.py
import glob,pickle,numpy as np,collections
from multiprocessing import Pool
from arrangement import *
F=[('Drums','Drum'),('Bass','Bass'),('Guitar','Guitar'),('Piano','Piano'),('Organ','Organ'),('Choir','Choir'),('Synth Pad','Pad'),('Synth Lead','Lead'),('Strings','String'),('Brass','Brass'),('Brass','Trumpet'),('Brass','Trombone'),('Brass','Horn'),('Reed','Sax'),('Reed','Oboe'),('Reed','Clarinet'),('Pipe','Flute')]
def fam(x):return next((a for a,b in F if b in x),'Other')
def lab(r):return [fam(x.decode()) for x in r.get('inst_names',[])]
def job(a):
    k,M,L=a;rng=np.random.default_rng(k);e,o=search(M,err_two,rng,3);n=len(M);w=np.ones(M.shape[1],int);d=M.mean(1)
    f=lambda p:int(err_two(M[list(p)],w))
    dens=list(np.argsort(-d));core=dens[::2][::-1]+dens[1::2]
    W=['Drums','Bass','Guitar','Piano','Organ','Brass','Reed','Pipe','Synth Lead','Other','Strings','Choir','Synth Pad']
    wt=sorted(range(n),key=lambda i:W.index(L[i]) if L[i] in W else 9)
    rnd=np.mean([f(rng.permutation(n)) for _ in range(10)])
    pos=[(L[i],abs(2*j/(n-1)-1)) for j,i in enumerate(o)]
    return dict(best=int(e),core=f(core),dens=f(dens),weight=f(wt),rnd=rnd,sil=int((M==0).sum())),pos,list(zip(L,d))
if __name__=='__main__':
    seen=set();J=[]
    for f in sorted(glob.glob('slakh/*.tfrecord*.p')):
        for r in pickle.load(open(f,'rb')):
            M,_=matrix(r,2)
            if M is None or len(M)!=len(lab(r)) or not 4<=len(M)<=14 or M.shape[1]<8:continue
            h=(M.shape,M.tobytes())
            if h in seen:continue
            seen.add(h);J.append((len(J),M,lab(r)))
    with Pool(4) as p:R=p.map(job,J,chunksize=4)
    s=sum(r[0]['sil'] for r in R);print(len(R),'songs')
    for k in('best','core','dens','weight','rnd'):print(f"{k:7} silence explained pooled {1-sum(r[0][k] for r in R)/s:.3f}")
    P=collections.defaultdict(list);D=collections.defaultdict(list)
    for _,p,d in R:
        for c,v in p:P[c].append(v)
        for c,v in d:D[c].append(v)
    print('class: n, mean distance from middle of best stack (0 centre, 1 edge), share of song playing')
    for c in sorted(P,key=lambda c:np.mean(P[c])):print(f'{c:22}{len(P[c]):5}{np.mean(P[c]):6.2f}{np.mean(D[c]):6.2f}')
