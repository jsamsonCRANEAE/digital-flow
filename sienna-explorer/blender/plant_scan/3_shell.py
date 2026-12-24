import numpy as np,json,sys
from scipy import ndimage as nd
from shapely.geometry import Polygon,box
G=.5; D=json.load(open('out/shapes.json')); M=np.load('out/model.npz'); m,sn=M['model'].astype('f8'),M['snap']; g=np.load('out/grid.npz'); z,gr=g['z'].astype('f8'),g['ground'].astype('f8')
px=lambda x,y:(x+150-760,1130-(y+280))                                  # small-picture metres -> plant frame
Z=[('assembly2','Assembly 2 (Building 3000)',240,530,110,536),('link','Link hall between Plant 2 and the body shop',411,566,512,597),('paint2','Paint 2 (Building 2000)',285,450,597,1002),
   ('plastics','Plastics (Buildings 400 and 400A)',560,745,180,556),('paint1','Paint 1 of the time (since replaced)',755,917,110,557),('assembly1','Assembly 1 (Building 300)',917,1150,110,757),
   ('body','Body weld shop (Buildings 100 and 100A)',500,917,556,803),('stamping','Stamping (tall south part of Buildings 100 and 100A)',560,945,800,1018),('powertrain','Powertrain (Building 800)',695,960,1055,1570)]
def zone(s):
    P=Polygon(s['poly']); best=None
    for k,_,x0,x1,y0,y1 in Z:
        a=P.intersection(box(*px(x0,y1),*px(x1,y0))).area
        if a>.5*P.area and (not best or a>best[0]): best=(a,k)
    return best[1] if best else ('after2002' if P.centroid.y<px(0,1640)[1] else 'other')
# the big shape that runs over body shop and assembly 1 is one roof: cut it on the wall line between them
S=[]
wall=px(917.5,0)[0]
for s in D['shapes']:
    P=Polygon(s['poly'],s['holes'])
    if P.area>150000:
        for q in (P.intersection(box(-1e4,-1e4,wall,1e4)),P.intersection(box(wall,-1e4,1e4,1e4))):
            for c in (q.geoms if hasattr(q,'geoms') else [q]):
                if c.area>20: S.append(dict(s,area=round(c.area,1),poly=[[round(x,2),round(y,2)] for x,y in c.exterior.coords[:-1]],holes=[[[round(x,2),round(y,2)] for x,y in h.coords[:-1]] for h in c.interiors]))
    else: S.append(s)
# gaps: roof too cluttered to be flat, closed with a flat piece at its middle height
B=sn>0; C=nd.binary_closing(B,np.ones((61,61)))&~B&((z-gr)>5); C=nd.binary_opening(C,np.ones((9,9))); L,n=nd.label(C); add=0
for i,(y,x) in enumerate(nd.find_objects(L),1):
    k=L[y,x]==i
    if k.sum()*G*G<60 or k.mean()<.6: continue
    zz=float(np.median(z[y,x][k])); b=(-760+x.start*G,1130-y.stop*G,-760+x.stop*G,1130-y.start*G); S.append(dict(id=0,area=round((b[2]-b[0])*(b[3]-b[1]),1),poly=[[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]]],holes=[],plane=[round(zz,3),0,0],gap=True)); add+=1; m[y,x][k]=zz; sn[y,x][k]=9999
# roof units and fans
e=z-m; u=(e>.5)&(sn>0)&nd.binary_erosion(sn>0,np.ones((5,5))); L,n=nd.label(u); fans=[]; units=[]
for i,(y,x) in enumerate(nd.find_objects(L),1):
    k=L[y,x]==i; a=k.sum()*G*G; b=[round(-760+x.start*G,2),round(1130-y.stop*G,2),round(-760+x.stop*G,2),round(1130-y.start*G,2)]; t=round(float(np.median(e[y,x][k])),2)
    if a>=6 and k.mean()>.45: units.append(b+[t])
    elif .75<=a<6 and max(b[2]-b[0],b[3]-b[1])<=3.5: fans.append([round((b[0]+b[2])/2,2),round((b[1]+b[3])/2,2),t])
for s in S:
    P=Polygon(s['poly']); s['zone']=zone(s); c=P.representative_point(); i,j=int((1130-c.y)/G),int((c.x+760)/G); s['above_ground']=round(s['plane'][0]+s['plane'][1]*c.x+s['plane'][2]*c.y-float(np.median(gr[max(0,i-40):i+40,max(0,j-40):j+40])),2); s.pop('id')
rows={}
for k,nm,*_ in Z:
    q=[s for s in S if s['zone']==k]; A=sum(Polygon(s['poly'],s['holes']).area for s in q); xs=[p[0] for s in q for p in s['poly']]; ys=[p[1] for s in q for p in s['poly']]; h=sorted((s['above_ground'],s['area']) for s in q); w=np.array([a for _,a in h]).cumsum(); main=h[int(np.searchsorted(w,w[-1]/2))][0]
    top=max(x for x,a in h if a>300); rows[k]=dict(name=nm,floor_area_m2=round(A),across_m=round(max(xs)-min(xs),1),along_m=round(max(ys)-min(ys),1),roof_height_m=round(main,1),highest_part_m=round(top,1),pieces=len(q)); print(k,rows[k])
base=round(float(np.median(gr[sn>0])),2); print('gaps closed',add,'units',len(units),'fans',len(fans),'ground datum',base)
json.dump(dict(note='Building shapes of the Georgetown, Kentucky plant, worked out from the State of Kentucky laser scan (KyFromAbove, Phase 1). Metres. u runs across the halls, v along them; the plant is turned 6.9 degrees from the state grid. A roof piece is z = plane[0] + plane[1]*u + plane[2]*v, height above sea level.',
  frame=dict(epsg=3089,origin_ft=[5269604.14,3983900.0],turn_degrees=6.9,ground_m=base),buildings=rows,shapes=[{k:s[k] for k in('zone','area','above_ground','poly','holes','plane')}|({'gap':True} if s.get('gap') else {}) for s in S],units=units,fans=fans),open(sys.argv[1],'w'),separators=(',',':'))
full=m.copy()
for q in units: full[int((1130-q[3])/G):int((1130-q[1])/G),int((q[0]+760)/G):int((q[2]+760)/G)]+=q[4]
for q in fans: i,j=int((1130-q[1])/G),int((q[0]+760)/G); full[i-1:i+2,j-1:j+2]+=q[2]
k=nd.binary_erosion(sn>0,np.ones((5,5))); e=np.abs(z-full)[k]; print('scan vs model: within 10 cm %.1f%%, 30 cm %.1f%%, 1 m %.1f%%'%tuple(100*(e<t).mean() for t in(.1,.3,1)))
