#!/usr/bin/env python3
"""Draws icon.png and icon.ico (a red mitten holding a snowball under a dusk sky). needs: pillow"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); N=1024; random.seed(4)
bg=Image.new('RGBA',(N,N)); d=ImageDraw.Draw(bg)
for y in range(N):
    t=y/N; a,b=((46,62,128),(150,118,186)) if t<.6 else ((150,118,186),(255,186,150)); k=t/.6 if t<.6 else (t-.6)/.4
    d.line([(0,y),(N,y)],fill=tuple(int(a[i]+(b[i]-a[i])*k) for i in range(3))+(255,))
for _ in range(46):
    x,y,r=random.randint(0,N),random.randint(0,int(N*.8)),random.randint(5,17); d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255,random.randint(120,235)))
d.ellipse([-250,770,820,1500],fill=(226,234,250,255)); d.ellipse([350,810,1400,1500],fill=(242,246,255,255))
m=Image.new('RGBA',(N,N)); q=ImageDraw.Draw(m); red=(217,83,74,255); dk=(184,62,60,255); cream=(255,246,230,255)
q.rounded_rectangle([318,250,690,760],186,fill=red); q.ellipse([600,430,860,640],fill=red)
q.polygon([(640,470),(700,640),(640,740),(560,560)],fill=red); q.rounded_rectangle([280,690,730,850],78,fill=cream)
for i in range(5): q.line([(345+i*80,715),(345+i*80,825)],fill=(228,210,186,255),width=13)
cx,cy=490,480
for k in range(6):
    a=k*math.pi/3+math.pi/6; x,y=cx+math.cos(a)*112,cy+math.sin(a)*112; q.line([(cx,cy),(x,y)],fill=cream,width=21)
    for s in (-1,1):
        p=(cx+math.cos(a)*68,cy+math.sin(a)*68); q.line([p,(p[0]+math.cos(a+s*.9)*44,p[1]+math.sin(a+s*.9)*44)],fill=cream,width=17)
m=m.rotate(12,resample=Image.BICUBIC,center=(500,560)); sh=Image.new('RGBA',(N,N),(40,30,80,0)); sh.putalpha(m.getchannel('A').filter(ImageFilter.GaussianBlur(22)).point(lambda v:int(v*.45)))
bg.alpha_composite(sh,(0,22)); bg.alpha_composite(m)
b=ImageDraw.Draw(bg); b.ellipse([690,170,920,400],fill=(206,219,244,255)); b.ellipse([696,168,908,384],fill=(250,252,255,255))
mask=Image.new('L',(N,N),0); ImageDraw.Draw(mask).rounded_rectangle([22,22,N-22,N-22],220,fill=255); bg.putalpha(mask)
bg.resize((256,256),Image.LANCZOS).save(os.path.join(R,'icon.png')); bg.save(os.path.join(R,'icon.ico'),sizes=[(s,s) for s in (16,24,32,48,64,128,256)])
