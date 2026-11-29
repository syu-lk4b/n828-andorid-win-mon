"""Run in Blender's Scripting workspace: exec(compile(open(__file__).read(), __file__, 'exec')).
Or: Blender --background --python rebuild_case.py. All dimensions are millimetres.
ASSUMPTION prototype, not a measured N828t mechanical drawing.
"""
import bpy, math, os, json, struct
from mathutils import Vector, Quaternion

OUT = os.path.dirname(os.path.abspath(__file__))
SOURCE = open(__file__).read() if '__file__' in globals() else bpy.data.texts['PARAMETERS_AND_REBUILD.py'].as_string()
P = dict(phone_width=67.2, phone_length=132.0, phone_thickness=10.8,
         clearance_per_side=0.6, phone_corner_radius=6.0, wall=1.8,
         back=1.6, screen_standoff=0.8, lip_overlap=0.6,
         usb_edge='BOTTOM', usb_x=0.0, usb_width=16.0, usb_floor_z=3.0,
         camera_enabled=True, camera_x=0.0, camera_y=47.0,
         camera_width=48.0, camera_length=24.0,
         side_access_enabled=True, side_access_y=0.0, side_access_length=78.0,
         side_access_floor_z=6.5,
         speaker_enabled=False, speaker_x=0.0, speaker_y=-52.0,
         speaker_width=22.0, speaker_length=6.0, fit_height=4.0)

for obj in list(bpy.data.objects): bpy.data.objects.remove(obj, do_unlink=True)
for txt in list(bpy.data.texts):
    if txt.name.startswith(('READ ME', 'PARAMETERS_AND_REBUILD')): bpy.data.texts.remove(txt)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
main=bpy.data.collections.new('01 TPU PRINT - visible')
bpy.context.scene.collection.children.link(main)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=0.001
scene.unit_settings.length_unit='MILLIMETERS'

def col(name):
    c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
cutcol=col('02 EDITABLE CUTTERS - hidden')
altcol=col('03 RIGID no lip - hidden')
fitcol=col('04 FIT FRAME - hidden')
refcol=col('05 PHONE ENVELOPE - assumption hidden')

def move(obj,c):
    for x in list(obj.users_collection): x.objects.unlink(obj)
    c.objects.link(obj)

def loop(w,l,r,z,n=20):
    pts=[]
    for cx,cy,a in [(w/2-r,l/2-r,0),(-w/2+r,l/2-r,90),
                    (-w/2+r,-l/2+r,180),(w/2-r,-l/2+r,270)]:
        for j in range(n+1):
            t=math.radians(a+j*90/n)
            pts.append((cx+r*math.cos(t),cy+r*math.sin(t),z))
    return pts

iw=P['phone_width']+2*P['clearance_per_side']
il=P['phone_length']+2*P['clearance_per_side']
ir=P['phone_corner_radius']+P['clearance_per_side']
ow=iw+2*P['wall']; ol=il+2*P['wall']; rr=ir+P['wall']
height=P['back']+P['phone_thickness']+P['screen_standoff']

def loft(name,profiles,c,filled=False):
    verts=[]
    for p in profiles: verts+=loop(*p)
    n=len(verts)//len(profiles); faces=[]
    for k in range(len(profiles)-1):
        for j in range(n):
            a=k*n+j; b=k*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    if filled:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple((len(profiles)-1)*n+j for j in range(n)))
    else:
        k=len(profiles)-1
        for j in range(n):
            faces.append((k*n+j,k*n+(j+1)%n,(j+1)%n,j))
    mesh=bpy.data.meshes.new(name+' mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
    obj=bpy.data.objects.new(name,mesh); c.objects.link(obj)
    # normals robustly oriented before boolean evaluation
    bpy.context.view_layer.objects.active=obj; obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    obj.select_set(False)
    return obj

def shell(name,lip,c):
    return loft(name,[(ow-.8,ol-.8,rr-.4,0), (ow,ol,rr,.4),
        (ow,ol,rr,height-.2), (ow-.4,ol-.4,rr-.2,height),
        (iw-2*lip,il-2*lip,ir-lip,height),
        (iw,il,ir,height-.8),(iw,il,ir,P['back'])],c,True)

def cutter(name,loc,dims,r=.8):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if r:
        mod=o.modifiers.new('Rounded opening corners','BEVEL'); mod.width=r; mod.segments=6
        bpy.ops.object.modifier_apply(modifier=mod.name)
    move(o,cutcol); o.display_type='WIRE'; o.hide_render=True; o.hide_set(True)
    return o

cutters=[]
if P['camera_enabled']:
    cutters.append(cutter('ASSUMED camera window 48x24; verify position',
        (P['camera_x'],P['camera_y'],.8),(P['camera_width'],P['camera_length'],6),2))
usb_y=(-1 if P['usb_edge']=='BOTTOM' else 1)*(ol/2-.5)
# Top-open notch eliminates a bridge and provides connector-body clearance.
cutters.append(cutter('ASSUMED MINI USB plug access; NOT connector mechanical outline',
    (P['usb_x'],usb_y,(P['usb_floor_z']+height+4)/2),
    (P['usb_width'],10,height+4-P['usb_floor_z']),1.0))
if P['side_access_enabled']:
    for sign in [-1,1]:
        cutters.append(cutter('ASSUMED side button access '+str(sign),
            (sign*(ow/2-.5),P['side_access_y'],(P['side_access_floor_z']+height+4)/2),
            (8,P['side_access_length'],height+4-P['side_access_floor_z']),1.2))
if P['speaker_enabled']:
    cutters.append(cutter('OPTIONAL rear speaker', (P['speaker_x'],P['speaker_y'],.8),
                         (P['speaker_width'],P['speaker_length'],6),1))

def add_cuts(obj):
    for cut in cutters:
        m=obj.modifiers.new('Adjust '+cut.name,'BOOLEAN'); m.operation='DIFFERENCE'
        m.solver='EXACT'; m.object=cut

tpu=shell('N828t TPU prototype - 72 x 136.8 x 13.2 mm',P['lip_overlap'],main); add_cuts(tpu)
rigid=shell('N828t RIGID trial - NO retaining lip',0,altcol); add_cuts(rigid)
fit=loft('Thin fit frame - checks XY and corner radius ONLY',
    [(ow-.4,ol-.4,rr-.2,0),(ow,ol,rr,.2),(ow,ol,rr,P['fit_height']),
     (iw,il,ir,P['fit_height']),(iw,il,ir,.3),(iw+.4,il+.4,ir+.2,0)],fitcol)
phone=loft('REFERENCE ONLY - unmeasured N828t envelope',
    [(P['phone_width'],P['phone_length'],P['phone_corner_radius'],P['back']),
     (P['phone_width'],P['phone_length'],P['phone_corner_radius'],P['back']+P['phone_thickness'])],refcol,True)
phone.display_type='WIRE'; phone.hide_render=True; phone.hide_set(True)

mat=bpy.data.materials.new('Slate blue TPU'); mat.diffuse_color=(.055,.23,.32,1)
tpu.data.materials.append(mat); rigid.data.materials.append(mat); fit.data.materials.append(mat)
for k,v in P.items(): scene['PARAM_'+k]=v
scene['IMPORTANT']='Prototype assumptions. Edit PARAMETERS_AND_REBUILD.py text and run to rebuild. No physical fit verified.'
scene['Coordinates']='mm: X width, Y length (+Y phone top), Z rear exterior to screen. USB default BOTTOM -Y.'

def export(obj,filename):
    # STL is explicitly mm, independent of Blender exporter unit conventions.
    dg=bpy.context.evaluated_depsgraph_get(); eo=obj.evaluated_get(dg); mesh=eo.to_mesh()
    mesh.calc_loop_triangles()
    import bmesh
    bm=bmesh.new(); bm.from_mesh(mesh)
    bad=sum(1 for e in bm.edges if not e.is_manifold)
    volume=bm.calc_volume(signed=True); bm.free()
    coords=[obj.matrix_world@v.co for v in mesh.vertices]
    bounds=[max(v[i] for v in coords)-min(v[i] for v in coords) for i in range(3)]
    with open(os.path.join(OUT,filename),'wb') as f:
        f.write(b'N828t prototype; mm; unverified mechanical assumptions'.ljust(80,b' '))
        f.write(struct.pack('<I',len(mesh.loop_triangles)))
        for tri in mesh.loop_triangles:
            vs=[coords[i] for i in tri.vertices]; normal=(vs[1]-vs[0]).cross(vs[2]-vs[0]).normalized()
            f.write(struct.pack('<12fH',*normal,*vs[0],*vs[1],*vs[2],0))
    stats=dict(file=filename,bounds_mm=bounds,triangles=len(mesh.loop_triangles),
               non_manifold_edges=bad,volume_mm3=volume)
    eo.to_mesh_clear()
    if bad or volume<=0: raise RuntimeError(str(stats))
    return stats

stats=[export(tpu,'N828t_TPU_case.stl'),export(rigid,'N828t_PLA_PETG_trial_no_lip.stl'),export(fit,'N828t_thin_fit_frame.stl')]
with open(os.path.join(OUT,'mesh_validation.json'),'w') as f: json.dump(stats,f,indent=2)
for o in [rigid,fit]: o.hide_set(True); o.hide_render=True
readme=bpy.data.texts.new('READ ME - prototype assumptions')
readme.write('N828t PROTOTYPE / MM\nPhone 132 x 67.2 x 10.8 from approximate N828.\nCorner R6, camera, side button relief, USB location are ASSUMED.\nTPU version has 0.6 mm lip; rigid trial has no lip and no positive retention.\nCamera window 48x24 centered X0 Y47. USB bottom X0 width16, floor Z3.\nFit frame checks XY ONLY, not depth or port fit.\nBack 1.6, walls 1.8, clearance 0.6 per side, rim 0.8 above nominal screen.\nSTL coordinates in millimetres. Back down at Z0.\nEdit PARAMETERS_AND_REBUILD.py text values then Run Script to rebuild all outputs.\nScene custom properties document values only; they do not drive geometry.\n')
text=bpy.data.texts.new('PARAMETERS_AND_REBUILD.py')
source=SOURCE
# Text editor execution has no reliable __file__; keep output folder explicit.
text.write(source.replace("OUT = os.path.dirname(os.path.abspath(__file__))",'OUT = '+repr(OUT)))
bpy.ops.object.select_all(action='DESELECT'); tpu.hide_set(False); tpu.select_set(True)
bpy.context.view_layer.objects.active=tpu
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='CONSOLE': area.type='VIEW_3D'
        space=next((s for s in area.spaces if s.type=='VIEW_3D'),None)
        if area.type=='VIEW_3D' and space is not None:
            space.region_3d.view_distance=210
            space.region_3d.view_location=(0,0,5)
            space.region_3d.view_rotation=Quaternion((.892,.37,.1,.23)).normalized()
            space.clip_end=10000
            space.shading.color_type='MATERIAL'

# Technical preview image, not an assertion of physical fit.
bpy.ops.object.camera_add(location=(145,-185,235)); cam=bpy.context.object
cam.name='Preview camera'; direction=Vector((0,0,4))-cam.location
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=175
scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'
scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
scene.display.shading.background_type='WORLD'; scene.world.color=(.08,.08,.08)
scene.render.resolution_x=1200; scene.render.resolution_y=1200; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.filepath=os.path.join(OUT,'N828t_preview.png')
cam.hide_set(True); tpu.select_set(True); bpy.context.view_layer.objects.active=tpu
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'N828t_editable.blend'))
bpy.ops.render.render(write_still=True)
print('VALIDATED',json.dumps(stats))
