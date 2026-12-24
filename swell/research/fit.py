# python3 fit.py 2   (block size in bars)
import glob,pickle,sys,numpy as np,collections
from multiprocessing import Pool
from arrangement import *
def one(a):
    k,(M,bars)=a
    rng=np.random.default_rng(k);n,T=M.shape;sil=int((M==0).sum());o={}
    e2,ord2=search(M,err_two,rng,3);e1,_=search(M,err_one,rng,3)
    S=np.array([np.roll(r,rng.integers(T)) for r in M]);n2,_=search(S,err_two,rng,3)
    c=clips(M);mv,ru=edits(M,ord2,2.)
    return dict(n=n,T=T,bars=bars,sil=sil,cells=n*T,e2=int(e2),e1=int(e1),null2=int(n2),clips=c,moves=mv,exc=ru)
if __name__=='__main__':
    bars=int(sys.argv[1]);seen=set();J=[];tot=dup=few=0;info=collections.Counter()
    for f in sorted(glob.glob('slakh/*.tfrecord*.p')):
        for r in pickle.load(open(f,'rb')):
            tot+=1;h=hash(b''.join(sorted(r['note_sequences'])))
            M,nt=matrix(r,bars);info['has tempo' if nt else 'no tempo']+=1
            if M is None:few+=1;continue
            hh=(M.shape,M.tobytes())
            if h in seen or hh in seen:dup+=1;continue
            seen|={h,hh}
            if M.shape[0]<4 or M.shape[1]<8 or M.shape[0]>14:few+=1;continue
            J.append((len(J),(M,bars)))
    print(bars,'bars/block: songs',tot,'dups',dup,'outside 4-14 layers or too short',few,'used',len(J),dict(info),flush=True)
    with Pool(2) as p:R=p.map(one,J,chunksize=4)
    A={k:np.array([r[k] for r in R],float) for k in R[0]}
    s=A['sil'].sum();q=A['sil']>=.05*A['cells']
    print('layers median',np.median(A['n']),' silent cells',round(s/A['cells'].sum(),3),' songs with >=5% silence',int(q.sum()))
    for k in('e2','e1','null2'):
        v=1-A[k][q]/A['sil'][q]
        print(f"{k:6} silence explained: pooled {1-A[k].sum()/s:.3f}  song median {np.median(v):.3f}  IQR {np.percentile(v,25):.3f}-{np.percentile(v,75):.3f} | cell accuracy {1-A[k].sum()/A['cells'].sum():.3f}")
    print('songs exactly two-line',(A['e2']==0).mean().round(3),' two-line beats null in',(A['e2']<A['null2']).mean().round(3),' ties',(A['e2']==A['null2']).mean().round(3))
    ed=A['moves']+A['exc'];print('median clips',np.median(A['clips']),' line moves',np.median(A['moves']),' exceptions',np.median(A['exc']),' total edits',np.median(ed),' ratio median',np.median(A['clips']/ed).round(2),'pooled',(A['clips'].sum()/ed.sum()).round(2))
