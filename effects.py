"""Palm-local emitters. All light layers use BGR in the camera color space."""
from math import sin,cos,tau,hypot,atan2
from pathlib import Path
from collections import deque
import cv2 as cv
import numpy as np
from rings import spell
from casting import Turn
from motion import edge,ease
from math import exp

MODES=['Dr. Strange','Iron Man','Spider-Man','Dr. Doom']
GUIDE=['Twist palm to open portal','Twist or pinch to fire','Palm or back • Spread, then curl middle + ring','Twist to unleash vortex']
ACCENTS=['#ffac45','#61d8ff','#e4f6ff','#43ff99']
PORTAL=cv.imread(str(Path(__file__).with_name('portal.png')))
TINT=[(16,130,255),(255,188,47),(255,223,172),(89,255,37)]


def allowed(index,hand):
    return bool(hand and hand[-1] in [('Palm',),('Palm','Pinch'),('Web',),('Palm','Pinch')][index])


def circle(points):
    if len(points)<12:
        return False
    p=np.array(points)[:,1:]
    c=(p.max(0)+p.min(0))/2
    r=np.linalg.norm(p-c,axis=1)
    ang=np.unwrap(np.arctan2(p[:,1]-c[1],p[:,0]-c[0]))
    return r.mean()>40 and r.std()<.32*r.mean() and abs(ang[-1]-ang[0])>5.45


def glow(image,ink,energy,bloom):
    small=cv.resize(ink,(160,120),interpolation=cv.INTER_AREA)
    mid=cv.GaussianBlur(small,(7,7),1.5)
    wide=cv.GaussianBlur(cv.resize(small,(64,48)),(13,13),3)
    mid=cv.addWeighted(mid,2.8,cv.resize(wide,(160,120)),3.6,0)
    cv.addWeighted(image,1,cv.resize(mid,(640,480)),energy*bloom,0,image)
    cv.addWeighted(image,1,ink,energy*1.35,0,image)


class Scene:
    def __init__(self):
        self.turn=Turn()
        self.front=1.
        self.cannon=0.
        self.tilt=np.zeros(2)
        self.target=None
        self.manual=None
        self.phase=0.
        self.clock=None
        self.opening=self.shield=self.emission=0.
        self.seed=0
        self.launch=None
        self.path=deque(maxlen=100)
        self.born=None
        self.portal=0
        self.fire=-10
        self.prev=''
        self.shot=None
        self.sparks=[]
        self.last=None

    def pin(self,point):
        self.manual=point
        self.target=None

    def draw(self,frame,index,power,t,gain,detail,calm,settings=None):
        if not power.anchor:
            return
        cfg=settings or {}
        x,y,r,a,g=power.anchor
        dt=min(.085,max(.001,t-self.clock)) if self.clock is not None else .033
        self.clock=t
        duration=cfg.get('fade',320)/1000
        e=power.level*gain
        if e<.012:
            self.turn=Turn()
            self.born=None
            self.target=None
            self.opening=0
            self.path.clear()
            self.sparks.clear()
            self.last=None
            return
        if self.born is None:
            self.born=t
        age=t-self.born
        twist=self.turn.update(t,dt,a,self.tilt,cfg.get('twist',38)*tau/360)
        progress=(t-self.turn.pulse)/1.15
        rush=sin(progress*tau/2)**2 if 0<=progress<=1 else 0
        drive=self.turn.spin
        if index!=2:
            e*=ease(self.front)
        speed=cfg.get('speed',100)/100
        self.phase+=dt*speed*(1+drive*1.45+rush)
        w=self.phase
        light=cfg.get('bloom',90)/100
        rad=int(max(12,r*cfg.get('size',100)/100*(.17+.83*ease(age/duration))*(.35+.65*ease(self.front))*(1+.09*drive)))
        ink=np.zeros_like(frame)
        col=TINT[index]
        white=(245,252,255)
        def pt(angle,d):
            return (round(x+d*cos(angle)),round(y+d*sin(angle)))
        def line(points,c=col,b=1,closed=False):
            cv.polylines(ink,[np.int32(points)],closed,c,b,16)
        def ring(d,c=col,b=1):
            cv.circle(ink,(x,y),max(1,int(d)),c,b,16)
        def bolt(start,end,seed):
            phase=w*(3 if calm else 15)+seed
            points=[]
            for i in range(21):
                f=i/20
                z=sin(f*tau/2)*rad*.085
                points.append((start[0]+(end[0]-start[0])*f+z*sin(i*32+phase),
                               start[1]+(end[1]-start[1])*f+z*cos(i*11-phase)))
            line(points,col,2)
            line(points,white)
            line([points[10],(points[10][0]+z+12,points[10][1]-9),points[14]])
        if index!=2:
            original=frame
            frame=np.zeros_like(original)
        if index==0:
            self.path.append((t,x,y))
            while self.path and t-self.path[0][0]>2.6:
                self.path.popleft()
            if twist or circle(self.path):
                self.portal=t+5
                self.path.clear()
            tile=None
            show=bool(self.portal>t or cfg.get('portal'))
            self.opening+=max(-dt/duration,min(dt/duration,float(show)-self.opening))
            if PORTAL is not None and self.opening>0:
                pad=int(20+17*sin(w))
                tile=PORTAL[pad:-pad,pad:-pad]
            spell(frame,x,y,rad,a,w,e,detail,tile,ease(self.opening))
            for j in range(12):
                angle=a+j*tau/12-w*.4
                line([pt(angle-.026,rad*.94),pt(angle,rad*1.04),pt(angle+.026,rad*.94)],white)
                if detail:
                    cv.ellipse(ink,(x,y),(rad,rad),angle*57.296,3,21,col,1,16)
            if self.opening<.01:
                ring(rad*.115,white,1)
                ring(rad*.05,col,2)
        elif index==1:
            if twist or (g=='Pinch' and self.prev!='Pinch') or (power.shot and power.shot!=self.shot):
                self.fire=t
                self.cannon=a
                self.shot=power.shot
            rad=int(rad*.67)
            for n in range(3):
                d=int(rad*(1-.16*n))
                for i in range(6):
                    cv.ellipse(ink,(x,y),(d,d),w*65*(-1)**n+a*57,i*60,i*60+43,col,2,16)
            for i in range(48):
                angle=a+i*tau/48
                line([pt(angle,rad*1.04),pt(angle,rad*(1.22 if i%4==0 else 1.1))],white)
            for i in range(6):
                angle=a+i*tau/6
                line([pt(angle-.17,rad*.64),pt(angle,rad*.46),pt(angle+.17,rad*.64)],white,2)
            ring(rad*.36,col,-1)
            ring(rad*(.24+.025*sin(w*4)),white,-1)
            line([(x-rad,y),(x+rad,y)],white)
            # Concentric iris vanes feed the luminous center.
            for j in range(12):
                base=j*tau/12+a-w*.85
                line([pt(base,rad*.45),pt(base+.18,rad*.63),pt(base+.23,rad*.69)],(220,130,25),2)
            if 0<=t-self.fire<.68:
                f=(t-self.fire)/.68
                intensity=ease(f/.17)*(1-ease((f-.58)/.42))
                direction=self.cannon-tau/4
                extent=760*ease((f-.09)/.4)
                end=pt(direction,extent)
                width=max(1,round(cfg.get('beam',100)*.26*intensity))
                beam=np.zeros_like(ink)
                line([(x,y),end],col,width)
                line([(x,y),end],white,max(1,width//3))
                for side in (-1,1):
                    offset=direction+side*tau/4
                    start=pt(offset,width*.8)
                    finish=(int(end[0]+width*.45*cos(offset)),int(end[1]+width*.45*sin(offset)))
                    cv.line(beam,start,finish,col,2,16)
                cv.addWeighted(ink,1,beam,intensity,0,ink)
                ring(rad*(.35+f*1.34),tuple(int(c*(1-f)) for c in col),3)
                ring(rad*(.24+.25*intensity),white,-1)
        elif index==2:
            if self.target is None:
                self.target=self.manual or edge(x,y,a,getattr(self,"pad",0))
                self.manual=None
                self.launch=t
            u,v=self.target
            elapsed=t-self.launch
            flight=cfg.get('flight',235)/1000
            k=1-(1-min(1,elapsed/flight))**2
            if power.state in ('RELEASE','COOLDOWN'):
                k*=ease(power.level/.65)
            distance=max(1,hypot(u-x,v-y))
            nx,ny=(y-v)/distance,(u-x)/distance
            flex=cfg.get('flex',85)/100
            for j in range(-2,3):
                strand=[]
                for i in range(41):
                    f=k*i/40
                    bow=sin(f*tau/2)
                    skew=bow*(j*3+flex*(sin(f*15-w*7)*3+19*exp(-elapsed*3)*sin(elapsed*24)))
                    strand.append((x+(u-x)*f+nx*skew,y+(v-y)*f+ny*skew+bow*flex*min(24,distance*.09)))
                line(strand,white if not j else col,2 if not j else 1)
            if k<1:
                cv.circle(ink,tuple(map(int,strand[-1])),4,white,-1,16)
            for i in range(9):
                angle=tau*i/9
                d=ease((elapsed-flight)/.21)*min(55,rad*.4)*ease(power.level/.48)
                if d<1: continue
                line([(u,v),(u+d*cos(angle),v+d*sin(angle))])
                for n in (.3,.6,.9):
                    line([(u+d*n*z*cos(angle+offset),v+d*n*z*sin(angle+offset))
                          for z,offset in [(1,0),(.78,tau/18),(1,tau/9)]])
            ring(rad*.19,white,2)
            for i in range(7):
                angle=a+i*tau/7
                line([pt(angle-.1,rad*.27),pt(angle,rad*.49),pt(angle+.1,rad*.27)])
        else:
            self.shield+=(float(g=='Palm')*(1-rush)-self.shield)*(1-exp(-dt*4/duration))
            vortex=a+self.turn.sign*ease(progress)*tau
            if rush>.01 or drive>.12:
                power_scale=min(1,rush+drive*.55)
                for arm in range(7):
                    spiral=[pt(vortex+arm*tau/7+step*.095*self.turn.sign,
                               rad*(.12+step*.024)*(1+.22*rush)) for step in range(40)]
                    line(spiral,tuple(round(c*power_scale) for c in col),2)
                ring(rad*(.12+1.25*ease(progress)),(int(120*rush),int(255*rush),int(65*rush)),3)
            if self.shield>.01:
                grid=ink
                ink=np.zeros_like(frame)
                for i in range(-3,4):
                    for j in range(-3,4):
                        dx,dy=.28*i,.323*(j+.5*(i%2))
                        if hypot(dx,dy)<.87:
                            line([(x+rad*(dx+.183*cos(q*tau/6)),y+rad*(dy+.183*sin(q*tau/6)))
                                  for q in range(6)],col,1,True)
                ring(rad,white,2)
                ink=cv.warpAffine(ink,cv.getRotationMatrix2D((x,y),-vortex*57.296,1),(640,480))
                cv.addWeighted(grid,1,ink,self.shield,0,grid)
                ink=grid
            for i in range(6):
                angle=i*tau/6+w*.7+vortex
                bolt(pt(angle,rad*.2),pt(angle+.28,rad*(.6+.31*self.shield)*cfg.get("storm",90)/90),i)
                cv.ellipse(ink,(x,y),(int(rad*.62),int(rad*.23)),i*30+w*42,0,360,col,1,16)
            for layer in range(12,0,-1):
                f=layer/12
                hue=(int(235*(1-f)**2),int(255-115*f*f),int(181*(1-f)**2))
                ring(rad*f*(.34-.11*self.shield+.016*sin(w*4)),hue,-1)
            for j in range(3):
                ring(rad*(.45+.21*j+.07*sin(w*2+j)),(54,125,17),1)
        if index!=2 and 0<progress<1:
            for j in range(3):
                q=ease((progress-j*.09)/.8)
                if 0<q<1:
                    ring(rad*(.08+1.35*q),tuple(int(c*(1-q)) for c in col),2)
        self.prev=g
        if self.last:
            px,py=self.last
            if hypot(px-x,py-y)>5:
                self.sparks.append((t,px,py,-1.,-1.,.26))
        self.last=(x,y)
        rate=(178 if index==0 else 40)*cfg.get('particles',105)/100
        self.emission+=dt*(1+drive+1.35*rush)*rate*(1 if detail else .42)
        count=int(self.emission)
        self.emission-=count
        for _ in range(count):
            self.seed+=1
            i=self.seed
            d=i*2.399963+w*.22
            sx,sy=pt(d,rad*(.97 if index==0 else .38))
            velocity=(53+105*(.5+.5*sin(i*47.1)))*cfg.get('scatter',115)/100
            self.sparks.append((t,sx,sy,cos(d)*velocity+32,sin(d)*velocity-55,.64+.34*sin(i*3.8)))
        self.sparks=[p for p in self.sparks[-400:] if t-p[0]<p[5]]
        for start,sx,sy,vx,vy,life in self.sparks:
            f=t-start
            pos=(int(sx+vx*f),int(sy+vy*f+86*f*f))
            value=(1-(f/life)**2)*(.82+.18*sin(f*13+vx))
            hue=tuple(int(c*value) for c in ((39,188,255) if index==0 else col))
            cv.line(ink,pos,(int(pos[0]+vx*.025),int(pos[1]+(vy+172*f)*.025)),hue,2 if life>.66 else 1,16)
            if value>.62 and life>.5:
                cv.circle(ink,pos,1,(139,241,255) if index==0 else white,-1,16)
        if index==2:
            glow(frame,ink,e,light*.48)
            return
        glow(frame,ink,e,light)
        # Project the emitter into the plane of the hand, keeping the palm center fixed.
        tilt=self.tilt
        if np.linalg.norm(tilt)>.06:
            project=np.eye(2)-np.outer(tilt,tilt)*.56
            mat=np.column_stack((project,np.array([x,y])-project@[x,y]))
            frame=cv.warpAffine(frame,mat,(640,480))
        if detail:
            haze=cv.resize(frame,(64,48),interpolation=cv.INTER_AREA)
            haze=cv.GaussianBlur(haze,(17,17),4)
            if index==0:
                heat=cfg.get('heat',85)/100
                haze=cv.transform(haze,np.float32([[.05,0,0],[0,.37,0],[0,0,1.38]]))
                cv.addWeighted(original,1,cv.resize(haze,(640,480)),heat*light,0,original)
            else:
                cv.addWeighted(original,1,cv.resize(haze,(640,480)),.52*light,0,original)
        cv.add(original,frame,original)
