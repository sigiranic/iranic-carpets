"""Step 2: merged tiles -> knots -> whole carpet. Writes map/knot-map.png."""
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

from geometry import HERE, WORK
from carpetkit import io
from carpetkit.knots import NB8 as nb8, S, absorb, classify, clean, comps, dark_lines, grid, near as cnt, redness, ring, vote

R,N,B,G,Y,I,K,O,P,D=range(10)  # same order as the palette in carpet.json
# wool colours as they appear in the photo: (colour, L, a, b)
FA=[(R,31,36,26),(R,38,32,26),(R,27,28,20),(N,27,4,-3),(N,22,4,-5),(B,38,0,-3),(B,45,1,0),(G,32,1,5),(G,38,1,8),(Y,57,10,29),(Y,50,12,28),(I,63,6,18),(I,52,6,14),(K,34,7,11),(K,26,8,8)]
BA=[(R,27,30,22),(R,33,33,25),(N,14,4,-7),(N,20,4,-3),(B,31,0,-5),(B,38,0,-2),(Y,52,11,31),(Y,44,11,27),(I,64,6,20),(I,52,7,15),(O,46,24,30),(O,54,16,36),(O,38,22,22),(K,26,7,8)]
def tidyK(k,border):
    t=k==K
    core=nd.binary_opening(t,nb8); k[nd.binary_dilation(core,nb8)&t]=N
    for _ in range(2):
        t=k==K
        if border: k[t&(cnt(k==N)>=2)&(cnt(k==B)==0)]=N; 
        k[(k==K)&(cnt(k==N)>=3)&(cnt(k==R)==0)]=N
    if not border:
        for y,x in list(comps(k==K)):
            r=ring(k,y,x)
            if len(y)<=7 and r[I]+r[Y]>=.95*r.sum(): k[y,x]=R
    return k
# ---- field
c=classify(np.load(WORK/'FI.npy'),FA,K);cm=classify(np.load(WORK/'FM.npy'),FA,K)
g=lambda c:vote(c,grid(196),grid(181),K)
q=g(c);qm=g(cm)
yy,xx=np.mgrid[:181,:196]
mk=((xx<54)&(yy<48)&(xx+yy<78))|((xx>157)&(yy<44)); q[mk]=qm[mk]
q=clean(q);absorb(q,G,B,14);absorb(q,B,G,6)
for y,x in list(comps(q==G)):
    r=ring(q,y,x)
    if len(y)<=9: q[y,x]=B if r[B]>=2 else (K if r[K] else q[y,x])
tidyK(q,0);clean(q,3,1)
q[:,195]=K
h=np.concatenate([q[::-1],q[1:]],0);h=np.concatenate([h,h[1:]],0);fld=np.concatenate([h[:,::-1],h[:,1:]],1)
# ---- border quarters.
BA2=BA+[(O,36,20,20),(O,42,18,22),(Y,57,9,28)]
def blurL(u): return cv2.GaussianBlur(u[...,0],(0,0),1)
def cl(n):
    u=np.load(WORK/f'{n}.npy');c=classify(u,BA2);hat=dark_lines(u);a=redness(u);L=blurL(u)
    c[(hat>6)&(a<12)]=K;c[(hat>5)&(a>=12)&(L>30)&(c!=R)]=O
    return c
def cell(n,cx,cy,ex,ey,w,rose,rr=13):
    """fold quarter; centre (cx,cy) px, outer corner (ex,ey) px"""
    hw=(w+1)//2
    xs=ex+(np.arange(hw)+(.5 if w%2==0 else 0))*(cx-ex)/(hw-1 if w%2 else hw)
    ys=ey+np.arange(48)*(cy-ey)/47
    k=vote(cl(n),xs,ys,K);clean(k)
    tidyK(k,1)
    Y_,X_=np.mgrid[:48,:hw];d=np.hypot(X_-rose[0],Y_-rose[1])
    m=d<rr
    k[m&(k==R)]=O;k[m&(k==K)]=O;k[m&(k==I)]=P;k[m&(k==Y)&(d>4)]=P;k[(d<2.6)]=O
    for y,x in list(comps(k==O)):
        if len(y)<3 and not m[y,x].any(): k[y,x]=N if ring(k,y,x)[N] else R
    for y,x in list(comps(k==B)):
        if len(y)<40: k[y,x]=N
    k[:2][(k[:2]!=N)&(k[:2]!=R)]=N
    for col in(Y,O):
        for y,x in list(comps(k==col)):
            r=ring(k,y,x);t=r.sum()
            if col==Y and len(y)<14 and r[I]>=.6*t: k[y,x]=I
            if col==O and not m[y,x].any() and len(y)<25 and r[R]+r[K]+r[B]+r[N]>=.85*t and r[Y]==0 and r[I]==0: k[y,x]=R
    for y,x in list(comps(k==I)):
        if len(y)<9 and ring(k,y,x)[N]>=.75*ring(k,y,x).sum(): k[y,x]=N
    clean(k,3,1)
    k=np.concatenate([k,k[:47][::-1]],0)
    return np.concatenate([k,k[:,::-1][:, w%2:]],1)
HA=cell('HA',40+440/6*4.0,52+293/6*366/95,40,52,149,(18.5,17))
VA=cell('VA',40+392/6*4,54+308/6*360/95,40+129*4-2,54,129,(11.5,17))
VB=cell('VB',40+(1178-774)/6*4,42+288/6*374/95,40,42,130,(19,14.5))
for sx in(1,-1):
    a=VA if sx==1 else VA[:,::-1]; b=VB if sx==1 else VB[:,::-1]
    yy,xx=np.mgrid[-14:15,-13:14]
    j,i=np.mgrid[-10:11,-10:11];dd=np.hypot(j,i)
    src=a[np.round(47+j/.78).astype(int),np.round(30+i/.78).astype(int)]
    old=b[47-13:47+14,32-12:32+13];jj,ii=np.mgrid[-13:14,-12:13]
    old[(np.hypot(jj,ii)<12.5)&(old!=R)&(old!=N)|((np.abs(jj)<9)&(np.abs(ii)<11)&(old!=R))]=B
    old=b[37:58,22:43];pick=(dd<=10)&np.isin(src,[Y,O,I,N,K])&(old!=R);old[pick]=src[pick]
# corner (diagonal fold)
c=cl('CO');cx=40+(1221-912)/6*4;cy=40+262/6*4
xs=np.interp(np.arange(95),[0,47,94],[42,cx,420]);ys=np.interp(np.arange(95),[0,47,94],[42,cy,420])
k=vote(c,xs,ys,K);clean(k);tidyK(k,1)
yy,xx=np.mgrid[:95,:95];d=np.hypot(xx-47,yy-47)
k[(d<17)&((k==Y)|(k==O))&(d>6)]=I
for y,x in list(comps(k==B)): k[y,x]=N
k[(d>18)&(d<40)&((k==O))]=Y
k=np.where(xx<=yy,k,k.T)
for y,x in list(comps(k!=N)):
    if y.max()>=93 or x.max()>=93 or y.min()<=1 or x.min()<=1 : k[y,x]=N
clean(k,4,1)
bud=k[2:20,76:93].copy()
k[3:24,3:24]=N; k[4:22,6:23]=bud[:,::-1]
ang=np.degrees(np.arctan2(yy-47,xx-47))%36
fl=(d>7)&(d<17)&(k==I); k[fl&(np.minimum(ang,36-ang)*np.pi/180*d<.6)]=Y
k[d<=7]=O;k[d<=6]=N;k[d<=2.3]=O;k[d<=1.1]=I
CO=k
# ---- guards
def vine(g,pts,col=I):
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
        n=int(max(abs(x1-x0),abs(y1-y0)));
        for t in range(n+1): g[int(round(y0+(y1-y0)*t/n)),int(round(x0+(x1-x0)*t/n))]=col
def rosette():
    # 8-petal rosette, 15x15, fourfold symmetric
    r=np.full((15,15),-1);y,x=np.mgrid[-7:8,-7:8];rad=np.hypot(x,y);th=np.arctan2(y,x)
    lobe=np.cos(8*th)
    r[rad<=7.3]=R
    for a in range(8):
        px,py=5*np.cos(a*np.pi/4),5*np.sin(a*np.pi/4)
        r[np.hypot(x-px,y-py)<=1.6]=N
    r[rad<=2.3]=O;r[rad<=1.1]=Y
    r[(rad>7)&(np.abs(lobe)<.3)]=-1
    return r
RO=rosette()
BUD=["DDD....","DYYYO..","DYYYYYO","DYYYYYO","OYYYYO.","OOOOO.."]
CH={'D':D,'Y':Y,'O':O,'R':R}
def put(g,sp,x,y):
    for j,row in enumerate(sp):
        for i,ch in enumerate(row):
            if ch!='.': g[y+j,(x+i)%g.shape[1]]=CH[ch]
def unit(n):
    g=np.full((19,n),G);s=8  # rosette centre at column 8
    vine(g,[(15,2),(24,2),(26,3),(n-13,15),(n-10,16),(n-2,16)])
    m=RO>=0;sub=g[2:17,1:16];sub[m]=RO[m]
    put(g,BUD[::-1],18,10); put(g,[r[::-1] for r in BUD],n-13,3)
    put(g,["DD.",".DD"],22,3); put(g,["DD.",".DD"],n-10,14)
    return g
def strip(L,base):
    n=round(L/base);ls=[L//n+(1 if i<L%n else 0) for i in range(n)]
    # mirrored about the middle so all four corners agree
    u=[unit(l) for l in ls];s=np.concatenate(u,1)
    h=s[:,:(L+1)//2]
    return np.concatenate([h,h[:,::-1][:,L%2:]],1),ls
def corner():
    g=np.full((19,19),G);m=RO>=0;s=g[2:17,2:17];s[m]=RO[m];return g
H,W=721+302,391+302
A=np.full((H,W),N)
def frame(t,col):
    A[t,t:W-t]=col;A[H-1-t,t:W-t]=col;A[t:H-t,t]=col;A[t:H-t,W-1-t]=col
def ringband(t,fn,d):  # fn(row depth 0=outer, along idx, length)
    for r in range(d):
        q=t+r
        for (L,setter) in((W-2*q,0),(H-2*q,1)):
            i=np.arange(L);e=np.minimum(i,L-1-i)+r;v=fn(r,e)
            if setter==0: A[q,q:W-q]=v;A[H-1-q,q:W-q]=v
            else: A[q:H-q,q]=v;A[q:H-q,W-1-q]=v
def green(t,flip):
    """19-knot band whose outer edge is at offset t. flip: design's row 0 faces inward"""
    a=corner()
    for y in(t,H-t-19):
        for x in(t,W-t-19): A[y:y+19,x:x+19]=a
    s,_=strip(W-2*t-38,50);s=s[::-1] if flip else s
    A[t:t+19,t+19:W-t-19]=s;A[H-t-19:H-t,t+19:W-t-19]=s[::-1]
    s,_=strip(H-2*t-38,49);s=s[::-1] if flip else s
    A[t+19:H-t-19,t:t+19]=s.T;A[t+19:H-t-19,W-t-19:W-t]=s[::-1].T
for t in range(28): frame(t,G)
green(2,False)
frame(0,G)
def rec(r,e): return np.full_like(e,R) if r in(0,5) else np.where((e//2)%2==0,Y,K)
ringband(22,rec,6)
t=28
def tile(seq): return np.concatenate(seq,1)
A[t:t+95,t+95:W-t-95]=tile([HA]*3);A[H-t-95:H-t,t+95:W-t-95]=tile([HA]*3)[::-1]
v=tile([VA,VB]*3).T
A[t+95:H-t-95,t:t+95]=v;A[t+95:H-t-95,W-t-95:W-t]=v[:,::-1]
A[t:t+95,t:t+95]=CO;A[t:t+95,W-t-95:W-t]=CO[:,::-1];A[H-t-95:H-t,t:t+95]=CO[::-1];A[H-t-95:H-t,W-t-95:W-t]=CO[::-1,::-1]
t=123
for r,cx in((0,I),(1,I),(2,R),(3,R)): frame(t+r,cx)
green(t+4,True)
ringband(t+23,lambda r,e: np.full_like(e,D) if r==0 else np.where((e+r)%4==0,K,I),5)
A[151:151+721,151:151+391]=fld
rec=io.load(HERE)
Image.fromarray(io.rgb(rec['palette'])[A]).save(HERE/rec['map']['file'],optimize=True)
print(A.shape[1],'x',A.shape[0],'knots, map',io.map_sha256(A)[:16])
