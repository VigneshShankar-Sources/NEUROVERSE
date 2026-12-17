"""Offscreen control and capture checks with temporary files only."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from main import Studio,QApplication,QFileDialog,cv
from time import monotonic

app=QApplication([])
studio=Studio()
studio.show()
app.processEvents()
studio.clock.stop()
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    clip=str(root/'clip.avi')
    with patch.object(QFileDialog,'getSaveFileName',return_value=(clip,'')):
        studio.capture()
        assert studio.writer
        for _ in range(20):
            studio.next_frame=monotonic()-0.01
            studio.tick()
        studio.capture()
    movie=cv.VideoCapture(clip)
    assert movie.isOpened() and movie.read()[0]
    movie.release()
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(root/'shot.png'),'')):
        studio.snap()
        assert (root/'shot.png').is_file()
    log=str(root/'activity.csv')
    with patch.object(QFileDialog,'getSaveFileName',return_value=(log,'')):
        studio.export()
    with patch.object(QFileDialog,'getOpenFileName',return_value=(log,'')):
        studio.replay()
        assert studio.drive.currentIndex()==3
        studio.tick()
    studio.challenge()
    studio.tick()
    studio.challenge()
    studio.full()
    studio.full()
    from types import SimpleNamespace
    import numpy as np
    from motion import edge
    studio.drive.setCurrentIndex(0)
    base=np.random.default_rng(1).integers(0,128,(720,1280,3),dtype=np.uint8)
    studio.cam=SimpleNamespace(status='Synthetic',latest=(monotonic(),base,{},set()))
    studio.tick()
    assert np.array_equal(studio.frame,base)
    assert edge(320,240,0,studio.pad)==(320,72)
    assert edge(320,240,np.pi,studio.pad)==(320,407)
    hd=str(root/'hd.avi')
    with patch.object(QFileDialog,'getSaveFileName',return_value=(hd,'')):
        studio.capture()
        for i in range(6):
            studio.cam.latest=(monotonic(),base,{},set())
            studio.next_frame=monotonic()-.01
            studio.tick()
        studio.capture()
    movie=cv.VideoCapture(hd)
    assert movie.read()[1].shape==base.shape
    movie.release()
    photo=str(root/'hd.png')
    with patch.object(QFileDialog,'getSaveFileName',return_value=(photo,'')):
        studio.snap()
    assert np.array_equal(cv.imread(photo),base)
    points=np.zeros((21,2))
    points[:]=(320,200)
    points[0]=(320,300)
    points[4]=(180,150)
    points[[8,12,16,20]]=(320,100)
    for mode in range(4):
        studio.mode.setCurrentIndex(mode)
        studio.reset()
        for j in range(6):
            studio.cam.latest=(monotonic(),base,{'Right':points},{'Right'},{},{'Right':mode==2 and j>1})
            studio.tick()
        assert studio.frame.shape==base.shape and not np.array_equal(studio.frame,base)
    studio.cam=None
    print('HD background, AVI, lossless PNG, web edges and all four HD effects passed')
    studio.close()
    assert not studio.clock.isActive()
print('AVI readback, snapshot, CSV replay, training, fullscreen and shutdown passed')
