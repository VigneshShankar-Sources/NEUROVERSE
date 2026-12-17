import time
import sys
from pathlib import Path
import cv2 as cv
from vision import Camera,pose
from effects import MODES,PORTAL


def verify(studio,folder):
    folder=Path(folder)
    with (folder/'results.txt').open('w') as out:
        def log(*args):
            print(*args,file=out,flush=True)
        assert PORTAL is not None
        for i,name in enumerate(MODES):
            studio.mode.setCurrentIndex(i)
            start=time.monotonic()
            for j in range(24):
                studio.tick()
            log(name,round((time.monotonic()-start)*1000/24,2),'ms')
            assert studio.frame.sum()>studio.bg.sum()
            cv.imwrite(str(folder/f'mode{i}.png'),studio.frame)
            if not i:
                studio.grab().save(str(folder/'preview.png'))
        cam=Camera(str(folder/'hands.jpg'))
        cam.start()
        cam.join(35)
        log(cam.status)
        assert cam.latest
        log([pose(v)[-1] for v in cam.latest[2].values()])
        from types import SimpleNamespace
        import numpy as np
        base=studio.bg.copy()
        points=np.zeros((21,2))
        points[:]=(300,200)
        points[4]=(200,200)
        points[[8,12,16,20]]=(300,100)
        studio.mode.setCurrentIndex(0)
        studio.cam=SimpleNamespace(latest=(time.monotonic(),base,{'Left':points},{'Left'}),status='test')
        for _ in range(5):
            studio.tick()
        assert studio.frame.sum()>base.sum()
        studio.cam.latest=(time.monotonic(),base,{'Left':points},set())
        studio.tick()
        assert np.array_equal(studio.frame,base)
        log('Palm-to-back suppression passed')
        studio.cam=None
        studio.close()
        log('closed')
