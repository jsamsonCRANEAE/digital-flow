"""Read only the note data of Slakh2100 songs from the public MT3 bucket with HTTP range requests (the audio is skipped)."""
import urllib.request,urllib.parse,struct,re,pickle,time
from concurrent.futures import ThreadPoolExecutor
B='https://storage.googleapis.com/mt3/'
def rng(u,a,b):
    for k in range(5):
        try:
            r=urllib.request.Request(u,headers={'Range':f'bytes={a}-{b}'});return urllib.request.urlopen(r,timeout=60).read()
        except Exception as e:
            err=e;time.sleep(1.5*(k+1))
    raise err
def vi(b,i):
    s=v=0
    while True:
        c=b[i];i+=1;v|=(c&127)<<s;s+=7
        if c<128:return v,i
def fields(b):
    i=0
    while i<len(b):
        t,i=vi(b,i);w=t&7;f=t>>3
        if w==0:v,i=vi(b,i)
        elif w==1:v=b[i:i+8];i+=8
        elif w==5:v=b[i:i+4];i+=4
        elif w==2:n,i=vi(b,i);v=b[i:i+n];i+=n
        else:raise ValueError(w)
        yield f,v
def blist(entry):
    # map entry -> value Feature -> BytesList -> [bytes]
    out=[]
    for f,v in fields(entry):
        if f==2:
            for g,x in fields(v):
                if g==1:out+=[y for h,y in fields(x) if h==1]
                if g==3:out.append(x)
    return out
def shard(key,size):
    u=B+urllib.parse.quote(key);pos=0;recs=[]
    while pos<size:
        L=struct.unpack('<Q',rng(u,pos,pos+7))[0];p=pos+12;end=p+L
        b=rng(u,p,p+20);t,i=vi(b,0);n,i=vi(b,i);p+=i;rec={}
        while p<end:
            b=rng(u,p,min(p+300,end-1));t,i=vi(b,0);n,i=vi(b,i);e=p+i+n
            _,j=vi(b,i);kl,j=vi(b,j);name=b[j:j+kl].decode()
            if n<20_000_000 and name in('note_sequences','inst_names','track_id','slakh_class','midi_class'):
                rec[name]=blist(rng(u,p+i,e-1))
            p=e
        recs.append(rec);pos=end+4
    return recs
def ls(pref):
    m='';o=[]
    while True:
        s=urllib.request.urlopen(B[:-1]+f'?prefix={pref}&marker='+urllib.parse.quote(m),timeout=60).read().decode()
        ks=re.findall(r'<Key>(.*?)</Key>.*?<Size>(\d+)</Size>',s)
        if not ks:return o
        o+=[(k,int(z)) for k,z in ks];m=ks[-1][0]
        if '<IsTruncated>true' not in s:return o
