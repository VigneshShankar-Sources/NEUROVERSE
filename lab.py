"""Session logging and replay use elapsed seconds, independent of frame rate."""
from collections import deque
import csv
import math
import random
from bisect import bisect_right
import cv2 as cv


class Session:
    def __init__(self):
        self.rows=deque(maxlen=18000)
        self.timeline=[]
        self.values=[]
        self.end=0
        self.score=0
        self.target=(320,240)
        self.rest=0
        self.hold=None

    def export(self,path):
        with open(path,'w',newline='') as file:
            writer=csv.writer(file)
            writer.writerow(['seconds','signal','charge','effect','gesture','x','y'])
            if self.rows:
                start=self.rows[0][0]
                for t,*data in self.rows:
                    writer.writerow([round(t-start,4),*data])

    def load(self,path):
        times,values=[],[]
        with open(path,encoding='utf-8-sig') as file:
            for row in csv.DictReader(file):
                t,v=float(row['seconds']),float(row['signal'])
                if not math.isfinite(t) or not 0<=v<=1 or t<0 or (times and t<times[-1]):
                    raise ValueError('Expected sorted time and signal in 0–1')
                times.append(t)
                values.append(v)
                if len(times)>100000:
                    raise ValueError('Clip exceeds 100000 rows')
        if len(times)<2 or times[-1]<=0:
            raise ValueError('Empty clip')
        self.timeline,self.values=times,values

    def replay(self,elapsed):
        if not self.timeline or elapsed>self.timeline[-1]:
            return 0.
        return self.values[max(0,bisect_right(self.timeline,elapsed)-1)]

    def start(self,t):
        self.score=0
        self.hold=None
        self.rest=0
        self.end=t+30
        self.target=(320,240)

    def challenge(self,t,frame,poses,powers):
        if t>=self.end:
            self.end=0
            return f'Finished   /   {self.score} hits in 30 s'
        if t<self.rest:
            return f'{self.score} hits   /   Rest for {math.ceil(self.rest-t)} s'
        hit=any(math.dist(hand[:2],self.target)<38 and powers[key].level>.25
                for key,hand in poses.items())
        if not hit:
            self.hold=None
        elif self.hold is None:
            self.hold=t
        elif t-self.hold>=.35:
            self.score+=1
            self.hold=None
            self.target=(random.randint(75,565),random.randint(101,378))
            self.rest=t+(3 if self.score%4==0 else .45)
        cv.circle(frame,self.target,38,(20,24,30),5,16)
        cv.circle(frame,self.target,38,(184,255,76),2,16)
        return f'{self.score} hits   /   {math.ceil(self.end-t)} s left'
