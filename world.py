"""Run only in Blender background mode with --factory-startup."""
import bpy as b
from pathlib import Path
from math import pi, sin, cos
import random

base=Path(__file__).parent
scene=b.context.scene
b.ops.object.select_all(action='SELECT')
b.ops.object.delete()
random.seed(19)

def emit(name,rgb):
    m=b.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    lamp=nodes.new('ShaderNodeEmission')
    lamp.inputs[0].default_value=(*rgb,1)
    m.node_tree.links.new(lamp.outputs[0],nodes.get('Material Output').inputs[0])
    b.context.object.data.materials.append(m)

b.ops.object.camera_add(location=(0,-13,2.8),rotation=(pi/2,0,0))
scene.camera=b.context.object
scene.camera.data.lens=34
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.022,.012,.088,1)
b.ops.mesh.primitive_uv_sphere_add(radius=4,location=(0,11,5))
emit('Eclipse',(1,.36,.16))
for i in range(120):
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.012,.039),
        location=(random.uniform(-15,15),14,random.uniform(0,18)))
    emit('Starlight',(.65,.75,1))
for j in range(3):
    for i in range(-10,11):
        h=random.uniform(1,5)*(.4+abs(i)/7)
        b.ops.mesh.primitive_cone_add(vertices=5,radius1=2.5,depth=h,location=(i*1.4,8-j*4,h/2))
        emit('Ridge',(.09/(j+1)**2,.035/(j+1)**2,.22/(j+1)**2))
for i in range(17):
    b.ops.mesh.primitive_cube_add(location=(0,-i*.62,-.16-i*.16),scale=(1.6,.32,.13))
    emit('Steps',(.12/(i+1),.055/(i+1),.24/(i+1)))
    b.ops.mesh.primitive_cube_add(location=(0,-i*.62-.3,-.04-i*.16),scale=(1.6,.02,.015))
    emit('Edge',(.95,.32,.09))
for r in (2.2,2.38,2.46):
    b.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=.033,location=(0,-1,2.35),rotation=(pi/2,0,0))
    emit('Gate',(1,.62,.24))
scene.render.engine='CYCLES'
scene.cycles.samples=3
scene.cycles.use_denoising=False
scene.view_settings.view_transform='Standard'
scene.render.resolution_x=scene.render.resolution_y=512
scene.render.resolution_percentage=100
scene.render.filepath=str(base/'portal.png')
b.ops.wm.save_as_mainfile(filepath=str(base/'Observatory.blend'))
b.ops.render.render(write_still=True)

