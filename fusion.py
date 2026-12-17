import math
from dataclasses import dataclass


def normalize(value: float, rest: float, moderate: float) -> float:
    if not math.isfinite(value) or moderate <= rest:
        raise ValueError('Invalid range or sample')
    return min(1.,max(0.,(value-rest)/(moderate-rest)))


@dataclass
class Power:
    state: str = 'IDLE'
    level: float = 0
    since: float = 0
    anchor: tuple = ()
    shot: tuple = ()
    blocked: bool = False
    previous: float | None = None
    transition: float = .32

    def step(self, t: float, hand: tuple | None, signal: float, allowed: bool):
        def enter(name):
            if name != self.state:
                self.state,self.since = name,t
        if not hand:
            self.blocked |= self.state in ('ACTIVE','CHARGING') and signal>.18
            enter('IDLE')
            self.shot = ()
        else:
            self.anchor = hand
            if signal < .18:
                self.blocked = False
            if self.state == 'IDLE':
                enter('READY')
            if self.state == 'READY' and allowed and signal>.32 and not self.blocked:
                enter('CHARGING')
            elif self.state in ('CHARGING','ACTIVE'):
                if not allowed or signal<.18:
                    if allowed and self.level>.1:
                        self.shot = (t,*hand[:4],self.level)
                    enter('RELEASE')
                elif t-self.since>.24:
                    enter('ACTIVE')
            elif self.state=='RELEASE' and t-self.since>.16:
                enter('COOLDOWN')
            elif self.state=='COOLDOWN' and t-self.since>.18:
                enter('READY')
        target = signal if self.state in ('CHARGING','ACTIVE') else 0
        dt=.033 if self.previous is None else min(.1,max(0,t-self.previous))
        self.previous=t
        rate=(2.5 if target else 4)/self.transition
        self.level+=(target-self.level)*(1-math.exp(-dt*rate))
