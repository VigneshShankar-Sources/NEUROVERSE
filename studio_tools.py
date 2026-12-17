"""Local effect presets and synthesized one-shot sounds."""
import json
import io
import wave
import winsound
import numpy as np
from pathlib import Path
from PySide6.QtCore import QStandardPaths,Qt
from PySide6.QtWidgets import QDialog,QFormLayout,QSlider,QCheckBox,QPushButton,QLabel,QComboBox

BASE=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
PRESETS=BASE/'looks.json'
FIELDS=[('size','Scale',55,135,100),('speed','Motion',15,200,100),
        ('particles','Particle density',0,200,105),('bloom','Glow',0,170,90),
        ('angle','Palm strictness',25,85,42),
        ('steady','Smoothing',0,100,55),('hold','Tracking grace',0,260,135),
        ('debounce','Gesture delay',0,220,90),('fade','Transition',100,650,320),
        ('twist','Twist trigger',20,80,38),('beam','Beam width',40,170,100),
        ('scatter','Spark reach',30,190,115),('heat','Golden aura',0,160,85),
        ('flight','Web flight',90,600,235),('flex','Web elasticity',0,180,85),
        ('storm','Arc intensity',20,140,90)]


def load():
    try:
        raw=json.loads(PRESETS.read_text())
        return {k:v for k,v in raw.items() if isinstance(v,dict)}
    except (OSError,ValueError,AttributeError):
        return {}


def sound(index):
    try:
        BASE.mkdir(exist_ok=True,parents=True)
        path=BASE/f'cast{index}.wav'
        if not path.exists():
            t=np.arange(15435)/22050
            f=[330,190,810,105][index]
            phase=6.283*(f*t+(.5-index*.34)*f*t*t)
            y=(np.sin(phase)+.35*np.sin(phase*2.01)+.22*np.sin(phase*1.5))*np.exp(-6*t)*np.minimum(1,t*50)
            with wave.open(str(path),'wb') as stream:
                stream.setparams((1,2,22050,0,'NONE',''))
                stream.writeframes((y*4700).astype('<i2').tobytes())
        winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
    except (OSError,RuntimeError):
        pass


def editor(studio):
    key=studio.mode.currentText()
    cfg=studio.looks.setdefault(key,{})
    dialog=QDialog(studio)
    dialog.setWindowTitle(key+'  /  Effect studio')
    dialog.setMinimumWidth(375)
    form=QFormLayout(dialog)
    for name,title,lower,upper,value in FIELDS:
        if name in ('heat','flight','flex','storm') and studio.mode.currentIndex()!={'heat':0,'flight':2,'flex':2,'storm':3}[name]:
            continue
        if (name=="beam" and studio.mode.currentIndex()!=1) or (name=="twist" and studio.mode.currentIndex()==2): continue
        unit=' ms' if name in ('hold','debounce','fade','flight') else (' degrees' if name=='twist' else '%')
        s=QSlider(Qt.Horizontal)
        s.setRange(lower,upper)
        s.setValue(cfg.get(name,value))
        label=QLabel(f'{title}   {s.value()}{unit}')
        def change(v,k=name,l=label,txt=title,suffix=unit):
            l.setText(f'{txt}   {v}{suffix}')
            cfg[k]=v
        s.valueChanged.connect(change)
        form.addRow(label,s)
    for name,label in [('sound','Casting sound'),('portal','Always show portal')]:
        if name=='portal' and studio.mode.currentIndex()!=0:
            continue
        box=QCheckBox(label)
        box.setChecked(cfg.get(name,False))
        box.toggled.connect(lambda state,n=name:cfg.update({n:state}))
        form.addRow(box)
    btn=QPushButton('Save preset')
    def save():
        try:
            BASE.mkdir(exist_ok=True,parents=True)
            PRESETS.write_text(json.dumps(studio.looks,indent=2))
            dialog.accept()
        except OSError:
            btn.setText('Could not save • retry')
    btn.clicked.connect(save)
    form.addRow(btn)
    dialog.exec()
