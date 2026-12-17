"""Procedural line art, composited with two scales of amber bloom."""
import cv2 as cv
import numpy as np
from math import sin,cos,tau


def layer(outer: bool):
    a = np.zeros((512,512),np.uint8)
    def xy(r,w):
        return round(256+r*cos(w)),round(256+r*sin(w))
    def path(p,c=255,b=1,closed=True):
        cv.polylines(a,[np.int32(p)],closed,c,b,cv.LINE_AA)
    for r,b in ([(228,2),(221,1),(198,2),(192,1),(175,1)] if outer else [(145,2),(106,1),(81,1),(43,2),(21,1)]):
        cv.circle(a,(256,256),r,245,b,cv.LINE_AA)
    if outer:
        rng=np.random.default_rng(42)
        for i in range(156):
            w=i*tau/156
            for base in (180,201):
                h=9 if base==180 else 15
                pts=[xy(base+h*j/2,w+k*.013) for k,j in [(0,0),(0,2),(1,1),(2,2),(2,0)]]
                path([pts[k] for k in rng.permutation(5)[:4]],int(rng.integers(155,255)),1,False)
                cv.circle(a,xy(base+3,w+.032),1,230,-1,16)
            path([xy(230,w),xy(236 if i%3==0 else 232,w)],195)
        for i in range(4):
            path([xy(173,j*tau/4+i*tau/16) for j in range(4)],244,2)
    else:
        for r,n,m in [(134,3,3),(101,4,3),(66,3,3),(38,4,3)]:
            for i in range(m):
                path([xy(r,j*tau/n+i*tau/(n*m)) for j in range(n)],255,2 if r>120 else 1)
        for i in range(12):
            w=i*tau/12
            path([xy(147,w),xy(164,w+.035),xy(173,w),xy(164,w-.035)],220)
    return a


ART = layer(True),layer(False)


def spell(frame,x,y,r,angle,t,level,quality=True,portal=None,opening=0):
    size = max(24,int(r*(.9+.45*level)))
    def spin(mask,w):
        mat=cv.getRotationMatrix2D((256,256),w-angle*57.296,size/304)
        mat[:,2]+=size-256
        return cv.warpAffine(mask,mat,(2*size,2*size))
    lines = spin(ART[0],t*17)
    lines=cv.addWeighted(lines,1,spin(ART[1],-t*27),1-opening,0)
    small=cv.resize(lines,(size//3,)*2,interpolation=cv.INTER_AREA)
    halo=cv.resize(cv.GaussianBlur(small,(0,0),2,borderType=cv.BORDER_CONSTANT),(2*size,)*2)
    core=cv.GaussianBlur(lines,(5,5),1) if quality else lines
    lum=cv.addWeighted(lines,1,core,.7,0)
    effect=cv.merge([cv.convertScaleAbs(lines,alpha=.64),
                     cv.addWeighted(lines,.94,halo,.85,0),
                     cv.addWeighted(lum,1.25,halo,4.2,0)])
    paste(frame,effect,x,y,level**.72*1.18,portal,opening)


def paste(frame,effect,x,y,strength,portal=None,opening=1):
    h,w=frame.shape[:2]
    n=len(effect)//2
    l,b=max(0,x-n),max(0,y-n)
    dest=frame[b:max(b,y+n),l:max(l,x+n)]
    if not dest.size:
        return
    i,j=b-y+n,l-x+n
    a,c=dest.shape[:2]
    if portal is not None:
        tile=cv.resize(portal,(2*n,2*n))[i:i+a,j:j+c]
        mask=np.zeros((a,c),np.uint8)
        cv.circle(mask,(x-l,y-b),int(n*.595*opening),255,-1)
        cv.copyTo(cv.addWeighted(dest,1-min(1,strength),tile,min(1,strength),0),mask,dest)
    cv.addWeighted(dest,1,effect[i:i+a,j:j+c],strength,0,dest)
