"""Roof pieces -> square-cornered shapes on measured wall lines, roof units, and a check against the scan."""
import numpy as np,json
from scipy import ndimage as nd
from shapely.geometry import box,mapping
from shapely.ops import unary_union
G=.5;U0,U1,V0,V1=-760.,560.,-1330.,1130.
s=np.load('out/seg.npz'); near,b=s['near'],s['b']; g=np.load('out/grid.npz'); z,gr=g['z'].astype('f8'),g['ground'].astype('f8'); H,W=b.shape
B=nd.binary_fill_holes(b); hole=B&~b; Lh,n=nd.label(hole); a=nd.sum(hole,Lh,range(1,n+1)); big=[i+1 for i in range(n) if a[i]*G*G>120]; B&=~np.isin(Lh,big)
B=nd.binary_opening(nd.binary_closing(B,np.ones((5,5))),np.ones((7,7))); lab=np.where(B,near,0)
def lines(L,ax):
    a=np.moveaxis(L,ax,0); d=a[1:]!=a[:-1]; r=nd.binary_opening(d,np.ones((1,8)))|nd.binary_opening(d|np.roll(d,1,0),np.ones((1,8)))&d; w=r.sum(1).astype(float); w=w+.6*np.r_[0,w[:-1]]+.6*np.r_[w[1:],0]; out=[]
    while 1:
        k=int(w.argmax())
        if w[k]<9: break
        out.append(k+1); w[max(0,k-2):k+3]=0
    return np.array(sorted({0,*out,a.shape[0]}))
r=lines(lab,0); c=lines(lab,1); print('wall lines',len(r),len(c))
ri=np.zeros(H,int); ri[r[1:-1]]=1; ri=ri.cumsum(); ci=np.zeros(W,int); ci[c[1:-1]]=1; ci=ci.cumsum(); N=lab.max()+1; cell=ri[:,None]*(len(c)-1)+ci[None]
cnt=np.zeros(((len(r)-1)*(len(c)-1),N),'i4'); np.add.at(cnt,(cell.ravel(),lab.ravel()),1); win=cnt.argmax(1).reshape(len(r)-1,len(c)-1); snap=win[ri[:,None],ci[None]]
out=[]; model=gr.copy(); vv,uu=np.mgrid[0:H,0:W]; uu=U0+(uu+.5)*G; vv=V1-(vv+.5)*G; core=nd.binary_erosion(B,np.ones((3,3)))
obj=nd.find_objects(snap,max_label=N)
for i in range(1,N):
    if obj[i-1] is None: continue
    w0=obj[i-1]; m=snap[w0]==i; zc,cc,lc,uc,vc=z[w0],core[w0],lab[w0],uu[w0],vv[w0]
    if m.sum()*G*G<25: continue
    q=m&cc&(lc==i); q=q if q.sum()>30 else m; X=np.c_[np.ones(q.sum()),uc[q],vc[q]]; Z=zc[q]; w=np.ones(len(Z),bool)
    for _ in range(4):
        k,*_=np.linalg.lstsq(X[w],Z[w],rcond=None); e=Z-X@k; w=np.abs(e)<max(.08,2.5*np.median(np.abs(e)))
    model[w0][m]=k[0]+k[1]*uc[m]+k[2]*vc[m]
    R,C=np.nonzero(win==i); P=unary_union([box(U0+c[x]*G,V1-r[y+1]*G,U0+c[x+1]*G,V1-r[y]*G) for y,x in zip(R,C)]); P=P.simplify(.01)
    for p in (P.geoms if P.geom_type=='MultiPolygon' else [P]):
        if p.area>=20: out.append(dict(id=i,area=round(p.area,1),poly=[[round(x,2),round(y,2)] for x,y in p.exterior.coords[:-1]],holes=[[[round(x,2),round(y,2)] for x,y in h.coords[:-1]] for h in p.interiors if box(*h.bounds).area>6],plane=[round(float(k[0]),4),round(float(k[1]),7),round(float(k[2]),7)]))
S=snap>0; e=(z-model)[S&nd.binary_erosion(S,np.ones((3,3)))]
print('shapes',len(out),'corners',sum(len(o['poly']) for o in out),'area',round(sum(o['area'] for o in out)),'scan building area',round(B.sum()*G*G),'overlap',round((S&B).sum()/(S|B).sum(),4))
print('height difference scan-model: median %.3f, within 10 cm %.1f%%, within 30 cm %.1f%%'%(np.median(e),100*(np.abs(e)<.1).mean(),100*(np.abs(e)<.3).mean()))
u=(z-model>.7)&S; u=nd.binary_opening(u,np.ones((3,3))); Lu,n=nd.label(u); U=[]
for i,sl in enumerate(nd.find_objects(Lu),1):
    m=Lu[sl]==i; A=m.sum()*G*G
    if A<3: continue
    y,x=sl; U.append([round(U0+x.start*G,2),round(V1-y.stop*G,2),round(U0+x.stop*G,2),round(V1-y.start*G,2),round(float(np.median((z-model)[sl][m])),2),round(float(m.mean()),2)])
print('roof units',len(U)); json.dump(dict(shapes=out,units=U),open('out/shapes.json','w')); np.savez_compressed('out/model.npz',model=model.astype('f4'),snap=snap.astype('i4'))
