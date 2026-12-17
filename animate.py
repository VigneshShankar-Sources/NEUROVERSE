"""Blender background helper. Supply exported CSV and a new blend path after --."""
import bpy
import csv
from pathlib import Path
import sys
import math

source,destination=map(Path,sys.argv[sys.argv.index('--')+1:])
if destination.exists() or destination.suffix.lower()!='.blend':
    raise ValueError('Choose a new .blend destination')
scene=bpy.context.scene
scene.render.fps=30
bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.035,rotation=(math.pi/2,0,0))
gate=bpy.context.object
gate.name='NEUROVERSE | Recorded charge'
with source.open(encoding='utf-8-sig') as file:
    for row in csv.DictReader(file):
        t=float(row['seconds'])
        frame=1+round(t*30)
        if not 1<=frame<=100000:
            raise ValueError('Unsupported duration')
        gate.scale=(.1+float(row['charge'])*1.9,)*3
        if row['x'] and row['y']:
            gate.location=((float(row['x'])-320)/80,-2,2.8+(240-float(row['y']))/80)
        gate.keyframe_insert(data_path='scale',frame=frame)
        gate.keyframe_insert(data_path='location',frame=frame)
        scene.frame_end=frame
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(destination.resolve()))

