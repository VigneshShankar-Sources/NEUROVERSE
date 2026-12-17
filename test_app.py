import unittest
import tempfile
from pathlib import Path
import numpy as np
from fusion import Power,normalize
from effects import Scene,MODES,PORTAL,allowed
from lab import Session
from vision import gesture


class Tests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual([normalize(i,2,8) for i in (0,5,9)],[0,.5,1])
        with self.assertRaises(ValueError):
            normalize(1,1,1)

    def test_release(self):
        p=Power()
        h=(30,40,90,0,'Palm')
        for t,s,state in [(0,0,'READY'),(.1,.8,'CHARGING'),(.4,.9,'ACTIVE'),
                          (.6,0,'RELEASE'),(.8,0,'COOLDOWN'),(1,0,'READY')]:
            p.step(t,h,s,True)
            self.assertEqual(p.state,state)
        self.assertTrue(p.shot)

    def test_loss(self):
        p=Power()
        h=(30,40,90,0,'Palm')
        p.step(1,h,1,True)
        p.step(2,None,1,False)
        self.assertFalse(p.shot)
        p.step(3,h,1,True)
        self.assertEqual(p.state,'READY')

    def test_facing(self):
        from vision import facing
        hand=np.zeros((21,3))
        hand[5]=(-36,-80,0)
        hand[17]=(36,-80,0)
        for side in ('Right','Left'):
            self.assertTrue(facing(hand,side))
            self.assertFalse(facing(hand,side,.6))
            hand[:,0]*=-1
            self.assertFalse(facing(hand,side))
        hand[:,0]=0
        self.assertFalse(facing(hand,'Right'))

    def test_circle(self):
        from effects import circle
        self.assertTrue(circle([(i,80*np.sin(i/5),80*np.cos(i/5)) for i in range(32)]))
        self.assertFalse(circle([(i,i*10,0) for i in range(32)]))

    def test_edge(self):
        from motion import edge
        self.assertEqual(edge(320,240,0),(320,12))
        self.assertEqual(edge(320,240,np.pi/2),(627,240))
        self.assertEqual(edge(320,240,-np.pi/2),(12,240))
        self.assertEqual(edge(320,240,np.pi),(320,467))

    def test_attachment(self):
        s=Scene()
        power=Power('ACTIVE',.9,0,(300,300,100,0,'Web'))
        for i in range(9):
            power.anchor=(300+i*13,300,100,.1*i,'Web')
            s.draw(np.zeros((480,640,3),np.uint8),2,power,i*.05,1,True,True)
            self.assertEqual(s.target,(300,12))
        power.level=0
        s.draw(np.zeros((480,640,3),np.uint8),2,power,1,1,True,True)
        self.assertIsNone(s.target)

    def test_stability(self):
        from motion import Stabilizer
        s=Stabilizer()
        h=(120,200,111,3.12,'Palm')
        s.update(0,h,False,{})
        value=s.update(.03,(125,205,115,-3.12,'Partial'),False,{})
        self.assertTrue(120<value[0]<125 and value[3]>3 and value[-1]=='Palm')
        self.assertEqual(s.update(.12,None,False,{}),value)
        self.assertIsNone(s.update(.21,None,False,{}))
        s.update(.3,h,False,{})
        self.assertIsNone(s.update(.31,None,True,{}))

    def test_web_joints_and_throw(self):
        from casting import web_pose,Throw
        hand=np.zeros((21,3))
        for base,x in zip([5,9,13,17],[-32,-10,10,32]):
            hand[base:base+4,0]=x
            hand[base:base+4,1]=[-70,-110,-130,-153]
        self.assertFalse(web_pose(hand))
        for i in [9,13]:
            hand[i+3,1]=-48
        self.assertTrue(web_pose(hand))
        throw=Throw()
        pose=(320,240,110,0,'Web')
        self.assertFalse(throw.step(0,pose,(320,300),True))
        self.assertFalse(throw.step(.1,(*pose[:4],'Palm'),(320,300),False))
        self.assertTrue(throw.step(.2,pose,(320,300),True))
        self.assertEqual(throw.anchor(pose)[:2],(320,300))
        self.assertFalse(throw.step(.8,pose,(320,300),False))

    def test_twist(self):
        from casting import Turn
        for sign in (-1,1):
            turn=Turn()
            events=[turn.update(i/30,1/30,sign*i*.05,np.zeros(2),.66) for i in range(24)]
            self.assertEqual(sum(events),1)
            self.assertEqual(turn.sign,sign)

    def test_wrist_identity(self):
        from casting import Throw,match_wrists
        throws={k:Throw() for k in ('Left','Right')}
        for key,x in [('Left',100),('Right',500)]:
            throws[key].origin=np.array([x,300])
        hands={'Left':np.array([[490,305]]),'Right':np.array([[120,300]])}
        self.assertEqual(match_wrists(hands,throws),{'Left':'Right','Right':'Left'})

    def test_web(self):
        hand=np.zeros((21,2))
        hand[8,1]=hand[20,1]=50
        self.assertEqual(gesture(hand),'Web')
        self.assertTrue(allowed(2,(0,0,0,0,'Web')))

    def test_clipping(self):
        self.assertIsNotNone(PORTAL)
        for i in range(len(MODES)):
            for x in (-60,0,320,640,720):
                frame=np.zeros((480,640,3),np.uint8)
                Scene().draw(frame,i,Power('ACTIVE',.8,0,(x,230,170,.2,'Palm')),3,.8,True,True)
                if x==320:
                    self.assertTrue(frame.any(),MODES[i])

    def test_replay(self):
        s=Session()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'output.csv'
            s.rows.extend([(10,0),(11,.65),(12,.2)])
            s.export(path)
            s.load(path)
            self.assertEqual(s.replay(1.3),.65)
            self.assertEqual(s.replay(3),0)

    def test_drill(self):
        s=Session()
        s.start(1)
        frame=np.zeros((480,640,3),np.uint8)
        for t in (1,1.5,2):
            s.challenge(t,frame,{'Mouse':(320,240)},{'Mouse':Power(level=.85)})
        self.assertEqual(s.score,1)
        s.challenge(32,frame,{},{})
        self.assertEqual(s.end,0)
