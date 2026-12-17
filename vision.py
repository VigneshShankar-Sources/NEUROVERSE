"""One worker owns the device and detector. Only the newest result is published."""
from casting import web_pose
import threading
import time
import math
import cv2
import numpy as np


def gesture(p: np.ndarray) -> str:
    length = lambda v: np.linalg.norm(v)
    spread = max(1, length(p[5]-p[17]))
    fingers = tuple(length(p[i]-p[0]) > 1.14*length(p[i-2]-p[0])
                    for i in (8,12,16,20))
    if fingers == (True,False,False,True):
        return 'Web'
    if length(p[4]-p[8]) < spread*.32:
        return 'Pinch'
    if sum(fingers) >= 3:
        return 'Palm'
    if fingers == (True,False,False,False):
        return 'Point'
    return 'Fist' if not any(fingers) else 'Partial'


def pose(p: np.ndarray):
    x,y = p[[0,5,9,13,17]].mean(0)
    dx,dy = p[9]-p[0]
    return (int(x),int(y),int(np.clip(math.hypot(dx,dy)*1.55,44,170)),
            math.atan2(dx,-dy),gesture(p))


def facing(points, side, score=1., threshold=.33):
    """Signed projected area divided by estimated 3D palm area, in mirrored input."""
    u,v=points[5]-points[0],points[17]-points[0]
    normal=np.cross(u,v)
    area=np.linalg.norm(normal)
    if area<100 or score<.72:
        return False
    return bool(normal[2]*(1 if side=='Right' else -1)>threshold*area)


class Camera(threading.Thread):
    def __init__(self, source=0, resolution=(1280,720)):
        super().__init__(daemon=True)
        self.source = source
        self.resolution=resolution
        self.stop = threading.Event()
        self.latest = None
        self.visible=set()
        self.threshold=.33
        self.status = 'Starting tracker'

    def run(self):
        cap = None
        try:
            import mediapipe as mp
            with mp.solutions.hands.Hands(max_num_hands=2, model_complexity=1,
                    min_detection_confidence=.6,min_tracking_confidence=.55) as detect:
                cap = cv2.VideoCapture(self.source)
                if not cap.isOpened():
                    raise RuntimeError('Cannot open video source')
                if isinstance(self.source,int):
                    cap.set(3,self.resolution[0])
                    cap.set(4,self.resolution[1])
                last = {}
                streak={}
                while not self.stop.is_set():
                    start = time.monotonic()
                    ok, frame = cap.read()
                    if not ok:
                        self.status = 'Stream ended'
                        break
                    hd=frame.shape[:2]==(720,1280)
                    height=360 if hd else 480
                    offset=(480-height)//2
                    frame=cv2.flip(frame if hd else cv2.resize(frame,(640,480)),1)
                    small=cv2.resize(frame,(640,height),interpolation=cv2.INTER_AREA) if hd else frame
                    result=detect.process(cv2.cvtColor(small,cv2.COLOR_BGR2RGB))
                    hands = {}
                    passed=set()
                    slopes={}
                    webs={}
                    opened=set()
                    for hand,label in zip(result.multi_hand_landmarks or [],result.multi_handedness or []):
                        key = label.classification[0].label
                        xyz=np.array([(v.x*640,v.y*height+offset,v.z*640) for v in hand.landmark])
                        if key in hands and getattr(self,'web_mode',False):
                            key='Left' if key=='Right' else 'Right'
                        webs[key]=web_pose(xyz)
                        if gesture(xyz)=='Palm':
                            opened.add(key)
                        continuing=key in self.visible
                        threshold=self.threshold*(.72 if continuing else 1)
                        confidence=label.classification[0].score
                        if facing(xyz,key,confidence+(.09 if continuing else 0),threshold):
                            passed.add(key)
                            n=np.cross(xyz[5]-xyz[0],xyz[17]-xyz[0])
                            slopes[key]=n[:2]/np.linalg.norm(n)*np.sign(n[2])
                        points=xyz[:,:2]
                        if key in last and np.linalg.norm(last[key][0]-points[0]) < 130:
                            points = .84*points+.16*last[key]
                        hands[key] = points
                    streak={k:streak.get(k,0)+1 for k in passed}
                    self.visible={k for k,n in streak.items() if n>=2}
                    last = hands
                    self.latest = time.monotonic(),frame,hands,self.visible,slopes,webs,opened
                    self.status = 'Palm facing camera' if self.visible else ('Turn palm toward camera' if hands else 'Show a hand')
                    if isinstance(self.source,str):
                        self.stop.wait(max(0,1/max(cap.get(5),1)-time.monotonic()+start))
        except Exception as e:
            self.status = str(e)[:85]
        finally:
            if cap is not None:
                cap.release()


def debug(frame, points):
    for chain in [[0,5,9,13,17,0],[0,1,2,3,4]]+[list(range(i,i+4)) for i in (5,9,13,17)]:
        cv2.polylines(frame,[points[chain].astype('int32')],False,(150,230,70),1,16)
    for xy in points.astype('int32'):
        cv2.circle(frame,tuple(xy),3,(250,255,210),-1,16)
