"""Time based motion filtering and viewport ray intersection."""
from math import atan2, sin, cos, exp, hypot


def edge(x,y,angle,pad=0):
    dx,dy=sin(angle),-cos(angle)
    x,y=min(627,max(12,x)),min(467-pad,max(12+pad,y))
    times=[(bound-origin)/d for origin,d,low,high in [(x,dx,12,627),(y,dy,12+pad,467-pad)]
           if abs(d)>1e-6 for bound in [high if d>0 else low]]
    distance=min(times)
    return round(x+distance*dx),round(y+distance*dy)


class Stabilizer:
    def __init__(self):
        self.value=None
        self.last=self.seen=self.since=0
        self.candidate=None

    def update(self,t,hand,blocked,cfg):
        if blocked or (not hand and t-self.seen>cfg.get('hold',135)/1000):
            self.value=None
            self.candidate=None
            return None
        if not hand:
            return self.value
        dt=max(.001,min(.1,t-self.last))
        self.last=self.seen=t
        x,y,r,a,g=hand
        if not self.value or hypot(x-self.value[0],y-self.value[1])>190:
            self.value=hand
            self.candidate=g
            self.since=t
            return hand
        px,py,pr,pa,pg=self.value
        if g!=self.candidate:
            self.candidate=g
            self.since=t
        if t-self.since<cfg.get('debounce',90)/1000:
            g=pg
        tau=.012+cfg.get('steady',55)*.0016
        k=1-exp(-dt*(1+min(5,hypot(x-px,y-py)/14))/tau)
        smooth=1-exp(-dt/tau)
        self.value=(px+k*(x-px),py+k*(y-py),pr+smooth*(r-pr),
                    pa+smooth*atan2(sin(a-pa),cos(a-pa)),g)
        return self.value


def ease(f):
    f=min(1,max(0,f))
    return f*f*(3-2*f)
