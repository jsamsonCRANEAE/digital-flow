# How much of a real arrangement can two lines (or one) describe?
import numpy as np,struct,random
from slakh import fields
def notes(ns):
    N=[];T=[];S=[]
    for f,v in fields(ns):
        if f==8:
            d={g:x for g,x in fields(v)}
            s=struct.unpack('<d',d[3])[0] if 3 in d else 0.;e=struct.unpack('<d',d[4])[0] if 4 in d else s
            N.append((s,e))
        if f==7:
            d={g:x for g,x in fields(v)};T.append((struct.unpack('<d',d[1])[0] if 1 in d else 0.,struct.unpack('<d',d[2])[0]))
        if f==5:
            d={g:x for g,x in fields(v)};S.append((struct.unpack('<d',d[1])[0] if 1 in d else 0.,d.get(2,4),d.get(3,4)))
    return N,T,S
def matrix(rec,bars=2):
    """layers x blocks of `bars` bars; 1 = the layer starts or holds a note in the block"""
    P=[notes(b) for b in rec['note_sequences']]
    T=next((p[1] for p in P if p[1]),[(0.,120.)]);S=next((p[2] for p in P if p[2]),[(0.,4,4)])
    end=max((e for p in P for _,e in p[0]),default=0)
    if end<=0:return None,0
    T=sorted(T);S=sorted(S);g=[0.];t=0.
    while t<end and len(g)<4000:
        q=[x for x in T if x[0]<=t+1e-6] or T[:1];s=[x for x in S if x[0]<=t+1e-6] or S[:1]
        t+=60/max(q[-1][1],20)*4*s[-1][1]/max(s[-1][2],1);g.append(t)
    g=np.array(g[::bars]+([g[-1]] if (len(g)-1)%bars else []));M=[]
    for N,_,_ in P:
        r=np.zeros(len(g)-1,int)
        for a,b in N:
            i=np.searchsorted(g,a+.03,'right')-1;j=np.searchsorted(g,max(a,b-.1),'right')-1
            r[max(i,0):min(max(i,j),len(r)-1)+1]=1
        M.append(r)
    M=np.array(M);c=np.flatnonzero(M.any(0));M=M[:,c[0]:c[-1]+1]
    return M[M.any(1)],len(T)
def err_two(U,w):   # best interval per column: total - (hits - misses) by max-subarray
    x=2*U-1;cur=np.zeros(U.shape[1],int);best=cur.copy()
    for r in x:cur=np.maximum(cur+r,0);best=np.maximum(best,cur)
    return ((U.sum(0)-best)*w).sum()
def err_one(U,w):   # best prefix per column
    c=np.vstack([np.zeros(U.shape[1],int),np.cumsum(2*U-1,0)]);return ((U.sum(0)-c.max(0))*w).sum()
def search(M,f,rng,tries=6):
    U,w=np.unique(M,axis=1,return_counts=True);n=len(U);B=None
    starts=[np.argsort(-M.sum(1))]+[rng.permutation(n) for _ in range(tries-1)]
    for o in starts:
        o=list(o);e=f(U[o],w);imp=True
        while imp and e:
            imp=False
            for i in range(n):
                for j in range(n):
                    if i==j:continue
                    p=o[:];p.insert(j,p.pop(i));z=f(U[p],w)
                    if z<e:o,e,imp=p,z,True
        if B is None or e<B[0]:B=(e,o)
        if e==0:break
    return B
def edits(M,o,lam):
    """fewest edits: line moves + runs of exceptions, by Viterbi over (lo,hi)"""
    X=M[o];n,T=X.shape;st=[(0,0)]+[(a,b) for a in range(n) for b in range(a+1,n+1)]
    P=np.zeros((len(st),n),int)
    for k,(a,b) in enumerate(st):P[k,a:b]=1
    E=np.abs(P[:,:,None]-X[None]).sum(1)
    lo=np.array([s[0] for s in st]);hi=np.array([s[1] for s in st])
    C=lam*((lo[:,None]!=lo)*1+(hi[:,None]!=hi)*1);D=E[:,0].astype(float);bk=[]
    for t in range(1,T):
        Q=D[:,None]+C;k=Q.argmin(0);bk.append(k);D=Q[k,np.arange(len(st))]+E[:,t]
    s=[int(D.argmin())]
    for k in bk[::-1]:s.append(int(k[s[-1]]))
    s=s[::-1];mv=int((np.diff(lo[s])!=0).sum()+(np.diff(hi[s])!=0).sum())+2
    R=np.abs(P[s].T-X);runs=int((np.diff(np.pad(R,((0,0),(1,0))),axis=1)==1).sum())
    return mv,runs
def clips(M):return int((np.diff(np.pad(M,((0,0),(1,0))),axis=1)==1).sum())
