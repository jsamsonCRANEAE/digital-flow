"""Laser points -> roof shapes in the plant's own frame (u across, v along the halls), metres."""
import laspy,numpy as np,json,sys
from scipy import ndimage as nd
from rasterio import features
from affine import Affine
from shapely.geometry import shape,box,Polygon
FT=.3048006096; A=np.radians(6.9); OX,OY=5269604.14,3983900.0      # US survey feet, Kentucky Single Zone (EPSG:3089)
G=.5; U0,U1,V0,V1=-760.,560.,-1330.,1130.; W,H=int((U1-U0)/G),int((V1-V0)/G)
top=np.full((H,W),-1e9,'f4'); gsum=np.zeros((H//20+1,W//20+1)); gmin=np.full_like(gsum,1e9)
for n in('N075E298','N075E299','N076E298','N076E299','N077E298','N077E299'):
    p=laspy.read(f'laz/{n}.laz'); c=np.asarray(p.classification); x=(np.asarray(p.x)-OX)*FT; y=(np.asarray(p.y)-OY)*FT; z=np.asarray(p.z)*FT
    u=x*np.cos(A)+y*np.sin(A); v=-x*np.sin(A)+y*np.cos(A); k=(u>U0)&(u<U1)&(v>V0)&(v<V1)&(c!=7)&(c!=18)&(z<330); u,v,z,c=u[k],v[k],z[k],c[k]
    i=((V1-v)/G).astype(int).clip(0,H-1); j=((u-U0)/G).astype(int).clip(0,W-1); np.maximum.at(top,(i,j),z); g=c==2; np.minimum.at(gmin,(i[g]//20,j[g]//20),z[g])
hole=top<0; print('empty cells',round(hole.mean(),3)); q=nd.distance_transform_edt(hole,return_distances=False,return_indices=True); top=top[tuple(q)]
b=gmin>1e8; q=nd.distance_transform_edt(b,return_distances=False,return_indices=True); gr=nd.gaussian_filter(gmin[tuple(q)],1.5); gr=nd.zoom(gr,20,order=1)[:H,:W]
z=nd.median_filter(top,3); np.savez_compressed('out/grid.npz',z=z.astype('f4'),ground=gr.astype('f4'))
h=z-gr; rough=nd.generic_filter if 0 else np.sqrt(np.maximum(nd.uniform_filter(z**2,5,mode='nearest')-nd.uniform_filter(z,5,mode='nearest')**2,0))
flat=nd.uniform_filter((rough<.35).astype('f4'),21)>.55; b=(h>4.2)&flat; b=nd.binary_opening(b,np.ones((9,9))); L,n=nd.label(b); s=nd.sum(b,L,range(1,n+1))*G*G; b=np.isin(L,[i+1 for i in range(n) if s[i]>400])
b=nd.binary_dilation(b,np.ones((3,3)),iterations=2)&(h>3.5)
# split into roof levels: neighbours within 0.3 m belong together
gy,gx=np.gradient(z.astype('f8')); step=np.maximum(np.abs(z-np.roll(z,1,0)),np.abs(z-np.roll(z,1,1))); core=b&(nd.maximum_filter(step,3)<.32); L,n=nd.label(core); s=nd.sum(core,L,range(1,n+1))*G*G
keep=[i+1 for i in range(n) if s[i]>=30]; R=np.zeros(n+1,int); R[keep]=range(1,len(keep)+1); L=R[L]
q=nd.distance_transform_edt(L==0,return_distances=False,return_indices=True); near=L[tuple(q)]; zn=np.zeros(len(keep)+1); 
P=[]; T=Affine(G,0,U0,0,-G,V1)
vv,uu=np.mgrid[0:H,0:W]; uu=U0+(uu+.5)*G; vv=V1-(vv+.5)*G
for i in range(1,len(keep)+1):
    m=L==i; M=np.c_[np.ones(m.sum()),uu[m],vv[m]]; k,*_=np.linalg.lstsq(M,z[m],rcond=None); r=z[m]-M@k; P.append((k,float(np.sqrt((r**2).mean())),float(np.abs(r).max())))
np.savez_compressed('out/seg.npz',L=L.astype('i4'),b=b,near=near.astype('i4')); json.dump([[list(map(float,k)),r,x] for k,r,x in P],open('out/planes.json','w'))
print('roof pieces',len(keep),'built area m2',round(b.sum()*G*G),'fit rms: median',round(np.median([p[1] for p in P]),3),'worst',round(max(p[1] for p in P),3))
