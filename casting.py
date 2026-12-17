"""Per-hand motion events in camera coordinates."""
from math import sin,cos,atan2,exp,hypot
import numpy as np


def web_pose(p):
    """Check joint bends, not just apparent tip height in the image."""
    span=max(1.,np.linalg.norm(p[5]-p[17]))
    def finger(base):
        u=p[base+1]-p[base]
        v=p[base+3]-p[base+1]
        straight=np.dot(u,v)/max(1.,np.linalg.norm(u)*np.linalg.norm(v))
        reach=np.linalg.norm(p[base+3]-p[0])/max(1.,np.linalg.norm(p[base+1]-p[0]))
        return straight>.46 and reach>1.08, straight<.38 or reach<.99
    return bool(finger(5)[0] and finger(17)[0] and finger(9)[1] and finger(13)[1]
                and np.linalg.norm(p[8]-p[20])>.58*span)


def match_wrists(hands,throws):
    """Preserve the casting wrist across a handedness label flip."""
    slots={}
    pairs=sorted((np.linalg.norm(points[0]-cast.origin),key,slot)
                 for key,points in hands.items() for slot,cast in throws.items()
                 if cast.origin is not None)
    for distance,key,slot in pairs:
        if distance<125 and key not in slots and slot not in slots.values():
            slots[key]=slot
    for key in hands:
        if key not in slots:
            slots[key]=key if key not in slots.values() else next(k for k in throws if k not in slots.values())
    return slots


class Throw:
    def __init__(self):
        self.armed=-10.
        self.active=False
        self.start=-10.
        self.origin=None
        self.last=-10.

    def step(self,t,hand,wrist,web):
        if wrist is not None:
            v=np.asarray(wrist,dtype=float)
            self.origin=v if self.origin is None else self.origin+.58*(v-self.origin)
        if hand[-1]=='Palm' and not web:
            self.armed=t
        if web:
            if not self.active and t-self.armed<1.65:
                self.active=True
                self.start=t
                self.armed=-10.
            self.last=t
        if t-self.start>.38 and t-self.last>.1:
            self.active=False
        return self.active

    def anchor(self,hand):
        if self.origin is None:
            return hand
        return (*map(round,self.origin),*hand[2:])


class Turn:
    def __init__(self):
        self.angle=None
        self.spin=0.
        self.travel=0.
        self.pulse=-10.
        self.sign=1
        self.slope=np.zeros(2)

    def update(self,t,dt,a,slope,threshold):
        d=0 if self.angle is None else atan2(sin(a-self.angle),cos(a-self.angle))
        self.angle=a
        # Ignore sudden pose reassignments or discontinuities.
        if abs(d)>.95:
            d=0
        change=np.linalg.norm(slope-self.slope)
        self.slope=slope.copy()
        self.travel=self.travel*exp(-dt*.65)+d
        velocity=min(1.,(abs(d)+.42*change)/max(.01,dt)/3.6)
        self.spin+=(velocity-self.spin)*(1-exp(-dt*10))
        if abs(self.travel)>threshold and t-self.pulse>.8:
            self.sign=1 if self.travel>0 else -1
            self.pulse=t
            self.travel=0.
            return True
        return False
