import time,sys
from vision import Camera,pose
from fusion import Power,normalize
from rings import spell
import numpy as np

def check():
    assert normalize(55,10,100)==.5
    power=Power()
    hand=(320,240,144,0,'Palm')
    for i in range(20):
        power.step(i/30,hand,1,True)
    assert power.state=='ACTIVE'
    power.step(1,None,1,False)
    assert power.state=='IDLE' and not power.shot
    power.step(2,hand,1,True)
    assert power.state=='READY'
    for i in range(60):
        im=np.zeros((480,640,3),np.uint8)
        spell(im,i*12-30,240,144,0,i/30,.85)
        assert im.any()
    print('logic and compositing passed')
    for arg in sys.argv[1:]:
        cam=Camera(0 if arg=='live' else arg)
        cam.start()
        limit=time.monotonic()+25
        while cam.is_alive() and time.monotonic()<limit and cam.latest is None:
            time.sleep(.05)
        if cam.latest:
            time.sleep(.6)
            print(arg,cam.latest[1].shape,[pose(v)[-1] for v in cam.latest[2].values()])
        else:
            print(cam.status)
        cam.stop.set()
        cam.join(4)
        assert not cam.is_alive() and cam.latest
if __name__=='__main__':
    check()

