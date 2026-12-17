import sys
import csv
import time
from collections import deque
from pathlib import Path
import cv2 as cv
import numpy as np
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QComboBox,
    QCheckBox,QSlider,QHBoxLayout,QVBoxLayout,QFileDialog,QProgressBar,QSizePolicy)
from PySide6.QtCore import Qt,QTimer,QEvent
from PySide6.QtGui import QImage,QPixmap
from motion import edge,Stabilizer
from casting import Throw
from lab import Session
from studio_tools import editor,load,sound
from fusion import Power
from vision import Camera,pose,debug
from effects import Scene,MODES,ACCENTS,GUIDE,allowed
cv.setNumThreads(2)


def pix(frame):
    return QPixmap.fromImage(QImage(frame.data,frame.shape[1],frame.shape[0],
        frame.strides[0],QImage.Format_BGR888))


def button(text,callback):
    w=QPushButton(text)
    w.clicked.connect(callback)
    w.setFocusPolicy(Qt.NoFocus)
    return w


def slider(value):
    w=QSlider(Qt.Horizontal)
    w.setRange(0,100)
    w.setValue(value)
    return w


class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('NEUROVERSE')
        self.resize(1100,710)
        self.session=Session()
        self.looks=load()
        self.last_cast=0
        self.replay_at=0
        self.cam=None
        self.workers=[]
        self.pointer=(320,240)
        self.keys=False
        self.writer=None
        self.times=deque(maxlen=45)
        self.trace=deque([0]*240,maxlen=240)
        self.bg=np.full((480,640,3),(20,13,11),np.uint8)
        self.bg[::32,::32]=(85,68,57)
        self.frame=self.bg.copy()
        outer=QHBoxLayout(self)
        outer.setContentsMargins(20,18,20,18)
        outer.setSpacing(22)
        left=QVBoxLayout()
        outer.addLayout(left,1)
        self.header=QWidget()
        top=QHBoxLayout(self.header)
        top.setContentsMargins(0,0,0,5)
        top.addWidget(QLabel('<b style="font-size:21px">N E U R O V E R S E</b>'))
        self.fps=QLabel()
        self.fps.setMinimumWidth(155)
        self.arena=button('Aim drill',self.challenge)
        top.addWidget(button('Effects',lambda:editor(self)))
        top.addWidget(self.arena)
        top.addWidget(button('Save CSV',self.export))
        top.addWidget(button('Replay',self.replay))
        top.addStretch()
        top.addWidget(self.fps)
        left.addWidget(self.header)
        self.view=QLabel()
        self.view.setAlignment(Qt.AlignCenter)
        self.view.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.view.setStyleSheet('background:#080910')
        self.view.setMouseTracking(True)
        self.view.mouseMoveEvent=self.move_pointer
        self.view.mousePressEvent=self.place
        left.addWidget(self.view,1)
        self.foot=QWidget()
        row=QHBoxLayout(self.foot)
        row.setContentsMargins(0,5,0,0)
        self.quality=QComboBox()
        self.quality.addItems(['720p HD','480p'])
        self.quality.setToolTip('Choose resolution before starting the webcam')
        self.pad=0
        row.addWidget(self.quality)
        self.camera=button('Start camera',self.toggle)
        self.record=button('Record',self.capture)
        for widget in (self.camera,button('Video file',self.video),button('Snapshot',self.snap),
                       self.record,button('Full screen   F',self.full)):
            row.addWidget(widget)
        left.addWidget(self.foot)
        self.side=QWidget()
        self.side.setFixedWidth(254)
        outer.addWidget(self.side)
        panel=QVBoxLayout(self.side)
        panel.setContentsMargins(0,0,0,0)
        panel.setSpacing(9)
        self.mode=QComboBox()
        self.mode.addItems(MODES)
        self.mode.currentIndexChanged.connect(self.reset)
        self.mapping={}
        self.guide=QLabel()
        self.guide.setToolTip("Double-click to remap this ability")
        self.guide.mouseDoubleClickEvent=self.remap
        self.guide.setWordWrap(True)
        self.status=QLabel()
        self.status.setWordWrap(True)
        self.info=QLabel()
        self.meter=QProgressBar()
        self.meter.setFixedHeight(18)
        self.graph=QLabel()
        self.drive=QComboBox()
        self.drive.addItems(['Automatic gesture','Manual  /  hold Space','Simulated pulse'])
        self.signal=slider(0)
        self.intensity=slider(86)
        self.landmarks=QCheckBox('Show landmarks')
        self.eco=QCheckBox('Lower detail')
        self.calm=QCheckBox('Reduced flashing')
        self.calm.setChecked(True)
        self.drive.currentIndexChanged.connect(lambda i:self.signal.setEnabled(i==1))
        self.signal.setEnabled(False)
        self.note=QLabel('Move the mouse over the preview.\nCamera and recording are off.')
        self.note.setWordWrap(True)
        for item in ('01    /    ABILITY',self.mode,self.guide,'02    /    TRACKING',self.status,
                     self.info,self.meter,self.graph,'03    /    ACTIVATION',self.drive,
                     self.signal,'Effect brightness',self.intensity,self.landmarks,self.eco,self.calm,
                     self.note):
            if isinstance(item,str):
                item=QLabel(item)
                item.setObjectName('label')
            panel.addWidget(item)
        panel.addStretch()
        self.reset()
        QApplication.instance().installEventFilter(self)
        self.clock=QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.clock.setTimerType(Qt.PreciseTimer)
        self.clock.start(30)

    def remap(self,event):
        from PySide6.QtWidgets import QInputDialog
        chosen,ok=QInputDialog.getItem(self,'Activation gesture','Use for this ability',
            ['Default','Palm','Fist','Pinch','Web','Point'],0,False)
        if ok:
            i=self.mode.currentIndex()
            if chosen=='Default':
                self.mapping.pop(i,None)
            else:
                self.mapping[i]=chosen
            self.reset()

    def reset(self):
        self.aim={}
        self.throws={k:Throw() for k in ("Left","Right")}
        self.filters={k:Stabilizer() for k in ("Left","Right")}
        self.scenes={k:Scene() for k in ("Mouse","Left","Right")}
        self.powers={k:Power() for k in ('Left','Right','Mouse')}
        index=self.mode.currentIndex()
        self.guide.setText(self.mapping.get(index,GUIDE[index])+'   ·   '+('Move mouse to aim' if not self.cam else 'Camera input'))
        self.setStyleSheet("""
        QWidget{background:#10131c;color:#e7edf8;font:14px 'Segoe UI'}
        QLabel#label{color:ACCENT;font:bold 12px 'Segoe UI';padding-top:7px}
        QPushButton,QComboBox{background:#202637;border:1px solid #353e51;padding:9px;border-radius:6px}
        QPushButton:hover,QComboBox:hover{border-color:ACCENT}
        QProgressBar{background:#2b3040;border:0;text-align:center;color:white}
        QProgressBar::chunk{background:#526276}
        QSlider::groove:horizontal{height:5px;background:#343b4f}
        QSlider::sub-page:horizontal{background:ACCENT}
        QSlider::handle:horizontal{background:ACCENT;width:13px;margin:-5px 0;border-radius:6px}
        """.replace('ACCENT',ACCENTS[index]))

    def move_pointer(self,e):
        w,h=self.view.width(),self.view.height()
        scale=max(.01,min(w/640,h/(480-2*self.pad)))
        self.pointer=(int(np.clip((e.position().x()-w/2)/scale+320,0,639)),
                      int(np.clip((e.position().y()-h/2)/scale+240,self.pad,479-self.pad)))

    def place(self,e):
        self.move_pointer(e)
        for scene in self.scenes.values():
            scene.pin(self.pointer)

    def full(self):
        on=not self.isFullScreen()
        for widget in (self.header,self.side,self.foot):
            widget.setVisible(not on)
        self.showFullScreen() if on else self.showNormal()

    def eventFilter(self,obj,event):
        if event.type()==QEvent.ApplicationDeactivate:
            self.keys=False
        if event.type() in (QEvent.KeyPress,QEvent.KeyRelease) and QApplication.activeWindow()==self:
            if event.key()==Qt.Key_Space:
                if not event.isAutoRepeat():
                    self.keys=event.type()==QEvent.KeyPress
                return True
            if event.type()==QEvent.KeyPress and event.key() in (Qt.Key_F,Qt.Key_Escape):
                if self.isFullScreen() or event.key()==Qt.Key_F:
                    self.full()
                return True
        return False

    def toggle(self,checked=False,source=0):
        if self.writer:
            self.capture()
        if self.cam:
            self.cam.stop.set()
            self.cam=None
        else:
            self.cam=Camera(source,[(1280,720),(640,480)][self.quality.currentIndex()])
            self.workers.append(self.cam)
            self.cam.start()
        self.quality.setEnabled(self.cam is None)
        self.record.setEnabled(self.cam is None)
        self.camera.setText('Stop input' if self.cam else 'Start camera')
        self.note.setText('Local processing' if self.cam else 'Mouse preview')
        self.reset()

    def video(self):
        path=QFileDialog.getOpenFileName(self,'Choose a clip','','Video (*.avi *.mp4 *.mov)')[0]
        if path:
            if self.cam:
                self.toggle()
            self.toggle(source=path)

    def challenge(self):
        if self.session.end:
            self.session.end=0
            self.arena.setText('Aim drill')
            self.note.setText('Training stopped')
        else:
            self.session.start(time.monotonic())
            self.arena.setText('Stop drill')

    def export(self):
        path=QFileDialog.getSaveFileName(self,'Save recent activity','Activity.csv','Data (*.csv)')[0]
        if path:
            try:
                self.session.export(path)
                self.note.setText('CSV saved')
            except OSError:
                self.note.setText('Cannot write file')

    def replay(self):
        path=QFileDialog.getOpenFileName(self,'Load activation','', 'Data (*.csv)')[0]
        if path:
            try:
                self.session.load(path)
                if self.drive.count()==3:
                    self.drive.addItem('CSV playback')
                self.drive.setCurrentIndex(3)
                self.replay_at=time.monotonic()
                self.note.setText('Replaying activation at current hand')
            except (OSError,ValueError,TypeError,KeyError,csv.Error):
                self.note.setText('Use a CSV with seconds and signal columns')

    def snap(self):
        path=QFileDialog.getSaveFileName(self,'Save composite','Neuroverse.png','Image (*.png)')[0]
        if path:
            self.note.setText('Snapshot saved' if pix(self.frame).save(path) else 'Cannot save image')

    def capture(self):
        if self.writer:
            self.writer.release()
            self.writer=None
            self.record.setText('Record')
            return
        path=QFileDialog.getSaveFileName(self,'Record composite','Neuroverse.avi','Video (*.avi)')[0]
        if path:
            self.record_size=self.frame.shape[1::-1]
            writer=cv.VideoWriter(path,cv.VideoWriter_fourcc(*'MJPG'),25,self.record_size)
            if writer.isOpened():
                self.writer=writer
                self.next_frame=time.monotonic()
                self.record.setText('Stop recording')
            else:
                self.note.setText('Cannot open video writer')

    def tick(self):
        t=time.monotonic()
        self.times.append(t)
        if len(self.times)>1 and t>self.times[0]:
            self.fps.setText(f'{(len(self.times)-1)/(t-self.times[0]):.1f}  FPS    /    {self.frame.shape[1]} × {self.frame.shape[0]}')
        frame=self.bg.copy()
        self.pad=0
        background=None
        cfg=self.looks.get(self.mode.currentText(),{})
        poses={}
        wrists={}
        web_flags={}
        slopes={'Mouse':np.array([.53,-.22])}
        if self.cam:
            self.cam.web_mode=self.mode.currentIndex()==2
            self.cam.threshold=cfg.get('angle',42)/100
            sample=self.cam.latest
            self.status.setText(self.cam.status)
            if sample and t-sample[0]<.45:
                self.record.setEnabled(True)
                if sample[1].shape[:2]==(720,1280):
                    # Keep every native camera pixel. Only upscale the light layer.
                    self.pad=60
                    background=sample[1]
                    frame=np.zeros_like(self.bg)
                else:
                    frame=sample[1].copy()
                slopes=sample[4] if len(sample)>4 else {}
                web_mode=self.mode.currentIndex()==2
                slots={k:k for k in sample[2]}
                if web_mode:
                    from casting import match_wrists
                    slots=match_wrists(sample[2],self.throws)
                    self.status.setText('Show either side of hand' if not slots else 'Hand detected')
                for source,points in sample[2].items():
                    k=slots[source]
                    if web_mode or k in sample[3]:
                        poses[k]=pose(points)
                        if web_mode and len(sample)>6 and source in sample[6] and poses[k][-1] in ('Partial','Point','Fist'):
                            poses[k]=(*poses[k][:-1],'Palm')
                        wrists[k]=points[0]
                        web_flags[k]=sample[5].get(source,False) if len(sample)>5 else poses[k][-1]=='Web'
                    if self.landmarks.isChecked():
                        debug(frame,points)
                for k,tracker in self.filters.items():
                    blocked=not web_mode and k in sample[2] and k not in sample[3]
                    value=tracker.update(t,poses.get(k),blocked,cfg)
                    if value:
                        poses[k]=(*map(round,value[:3]),*value[3:])
            else:
                for tracker in self.filters.values():
                    tracker.update(t,None,True,cfg)
        else:
            poses['Mouse']=(*self.pointer,166,.1,'Palm')
            self.status.setText('Mouse preview   /   Camera off')
        index=self.mode.currentIndex()
        peak=0
        raw=0
        for key,power in self.powers.items():
            hand=poses.get(key)
            valid=bool(hand and (key=='Mouse' or (hand[-1]==self.mapping[index] if index in self.mapping else allowed(index,hand))))
            if not hand:
                if key in self.throws:
                    self.throws[key]=Throw()
                    self.aim.pop(key,None)
                if power.anchor:
                    self.powers[key]=Power()
                    self.scenes[key]=Scene()
                continue
            if index==2 and key!='Mouse' and index not in self.mapping:
                cast=self.throws[key]
                valid=cast.step(t,hand,wrists.get(key),web_flags.get(key,False))
                hand=cast.anchor(hand)
                if valid:
                    self.status.setText('Web attached • Open hand to release')
                if not valid and hand[-1]=='Palm' and not web_flags.get(key,False):
                    self.aim[key]=edge(*hand[:2],hand[3],self.pad)
                if not valid and key in self.aim and t-cast.armed<1.65:
                    u,v=self.scenes[key].manual or self.aim[key]
                    for f in np.linspace(.25,.95,12):
                        pt=(round(hand[0]+f*(u-hand[0])),round(hand[1]+f*(v-hand[1])))
                        cv.circle(frame,pt,2,(30,30,24),-1,16)
                        cv.circle(frame,pt,1,(95,255,246),-1,16)
                    cv.circle(frame,(u,v),10,(18,24,24),5,16)
                    cv.circle(frame,(u,v),10,(95,255,246),2,16)
                    cv.circle(frame,(u,v),3,(95,255,246),-1,16)
                if valid:
                    poses[key]=(*hand[:4],'Web')
                elif not any(c.active for c in self.throws.values()):
                    self.status.setText('Curl middle + ring fingers' if t-cast.armed<1.65 else 'Open hand • Either side')
            signal=[float(valid)*.87,max(float(self.keys),self.signal.value()/100),
                    max(0.,np.sin(t*2)),self.session.replay(t-self.replay_at)][self.drive.currentIndex()]
            raw=max(raw,signal)
            before=power.state
            power.transition=cfg.get("fade",320)/1000
            power.step(t,hand,signal,valid)
            if index==2 and power.state=='CHARGING' and before!='CHARGING':
                self.scenes[key].target=None
                if key in self.aim and index not in self.mapping and self.scenes[key].manual is None:
                    self.scenes[key].manual=self.aim[key]
            if power.state=='CHARGING' and before!='CHARGING' and cfg.get('sound') and t-self.last_cast>.35:
                self.last_cast=t
                sound(index)
            peak=max(peak,power.level)
            scene=self.scenes[key]
            scene.pad=self.pad
            normal=slopes.get(key,scene.tilt)
            scene.tilt=.68*scene.tilt+.32*normal
            if key!='Mouse' and index!=2:
                # Collapse toward the palm before the orientation cutoff.
                front=max(0.,1.-float(np.dot(normal,normal)))**.5
                limit=cfg.get('angle',42)*.0072
                scene.front=min(1.,max(0.,(front-limit)/.43))
            self.scenes[key].draw(frame,index,power,t,self.intensity.value()/100,
                                  not self.eco.isChecked(),self.calm.isChecked(),cfg)
        focus=next(iter(poses.values()),('','',0,0,'None'))
        self.session.rows.append((t,round(raw,4),round(peak,4),MODES[index],focus[-1],*focus[:2]))
        if self.session.end:
            self.note.setText(self.session.challenge(t,frame,poses,self.powers))
            if not self.session.end:
                self.arena.setText('Aim drill')
        self.info.setText(' + '.join(h[4] for h in poses.values())+'   /   '+
                          max(self.powers.values(),key=lambda p:(p.level,p.state!="IDLE")).state)
        self.meter.setValue(round(peak*100))
        self.trace.append(peak)
        graph=np.full((46,244,3),(39,30,25),np.uint8)
        cv.polylines(graph,[np.int32([(i+2,42-v*38) for i,v in enumerate(self.trace)])],False,(210,202,84),1,16)
        self.graph.setPixmap(pix(graph))
        if background is not None:
            frame=cv.add(background,cv.resize(frame[60:420],(1280,720))) if cv.countNonZero(frame.reshape(-1)) else background
        if self.writer and frame.shape[1::-1]!=self.record_size:
            self.capture()
            self.note.setText('Recording stopped • input size changed')
        self.frame=frame
        if self.writer and t>=self.next_frame:
            self.writer.write(frame)
            self.next_frame=max(t,self.next_frame+.04)
        self.workers=[worker for worker in self.workers if worker.is_alive()]
        self.view.setPixmap(pix(frame).scaled(self.view.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

    def closeEvent(self,event):
        self.clock.stop()
        QApplication.instance().removeEventFilter(self)
        if self.writer:
            self.capture()
        for worker in self.workers:
            worker.stop.set()
            worker.join(2)
        event.accept()


if __name__=='__main__':
    app=QApplication(sys.argv)
    studio=Studio()
    studio.show()
    if len(sys.argv)==3 and sys.argv[1]=='--verify':
        from verify import verify
        app.processEvents()
        try:
            verify(studio,sys.argv[2])
        except Exception:
            import traceback
            (Path(sys.argv[2])/'failure.txt').write_text(traceback.format_exc())
            sys.exit(1)
    else:
        app.exec()
