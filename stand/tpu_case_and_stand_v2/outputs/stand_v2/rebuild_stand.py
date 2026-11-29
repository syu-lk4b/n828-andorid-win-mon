"""Blender 4.5: build a removable 60-degree desktop cradle for the N828t prototype.
Millimetres. Geometry and interface fit have not been physically tested.
Run this script in a dedicated copy of the delivered Blender project.
"""
import bpy, math, os, struct, json, bmesh
from pathlib import Path
from mathutils import Vector, Matrix

OUT = Path(__file__).resolve().parent
SOURCE = Path(__file__).read_text() if '__file__' in globals() else bpy.data.texts['STAND_V2 rebuild_stand.py'].as_string()
P = dict(screen_angle_deg=60.0, stand_width=70.0, base_depth=76.0,
         base_rear_height=3.0, back_contact_height_along_phone=36.0,
         front_stop_height_along_phone=3.0, bottom_edge_y=20.0,
         bottom_edge_z=5.0, seat_bottom_clearance=0.5,
         rear_clearance=0.5, front_clearance=1.0,
         front_stop_thickness=3.0, edge_bevel=0.6,
         case_width=72.0, case_thickness=13.2)

OUT.mkdir(parents=True, exist_ok=True)
base=OUT/'N828t_with_desk_stand.blend'
if not base.exists(): base=OUT.parent/'N828t_editable.blend'
bpy.ops.wm.open_mainfile(filepath=str(base))
for obj in list(bpy.data.objects):
    if obj.name.startswith('STAND_V2'): bpy.data.objects.remove(obj,do_unlink=True)
for c in list(bpy.data.collections):
    if c.name.startswith('STAND_V2'): bpy.data.collections.remove(c)
for obj in bpy.data.objects:
    obj.hide_set(True); obj.hide_render=True; obj.select_set(False)

scene=bpy.context.scene
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'
coll=bpy.data.collections.new('STAND_V2 - ASSEMBLY preview')
scene.collection.children.link(coll)
printcoll=bpy.data.collections.new('STAND_V2 - PRINT ORIENTATION hidden')
scene.collection.children.link(printcoll)

theta=math.radians(P['screen_angle_deg']); c=math.cos(theta); s=math.sin(theta)
def yz(u,t):
    # u runs up the phone screen, t runs from case exterior back toward screen.
    return (P['bottom_edge_y']+u*c-t*s, P['bottom_edge_z']+u*s+t*c)

rear=-P['rear_clearance']; front=P['case_thickness']+P['front_clearance']
floor=-P['seat_bottom_clearance']; stop=P['front_stop_height_along_phone']
profile=[(0,0),(P['base_depth'],0),(P['base_depth'],P['base_rear_height']),
         yz(P['back_contact_height_along_phone'],rear),yz(floor,rear),
         yz(floor,front),yz(stop,front),yz(stop,front+P['front_stop_thickness']),
         (0,3)]

def extrude_profile(name,polygon,width,collection):
    n=len(polygon)
    vs=[(x,y,z) for x in (-width/2,width/2) for y,z in polygon]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    bevel=obj.modifiers.new('Soft contact edges 0.6 mm','BEVEL')
    bevel.width=P['edge_bevel'];bevel.segments=3
    return obj

stand=extrude_profile('STAND_V2 - rigid removable cradle',profile,P['stand_width'],coll)
mat=bpy.data.materials.new('STAND_V2 warm orange PETG');mat.diffuse_color=(.72,.24,.055,1)
stand.data.materials.append(mat)

case_src=next(o for o in bpy.data.objects if o.name.startswith('N828t TPU prototype'))
case_src.hide_set(False)
dg=bpy.context.evaluated_depsgraph_get()
case_mesh=bpy.data.meshes.new_from_object(case_src.evaluated_get(dg),depsgraph=dg)
case_src.hide_set(True)
case=bpy.data.objects.new('STAND_V2 - case assembly reference',case_mesh);coll.objects.link(case)
half=P['case_width']/2
pose=Matrix(((0,-1,0,0),(c,0,-s,P['bottom_edge_y']+half*c),
             (s,0,c,P['bottom_edge_z']+half*s),(0,0,0,1)))
case.matrix_world=pose

def evaluated_mesh(obj):
    dg=bpy.context.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)

print_stand=bpy.data.objects.new('STAND_V2 - export this stand only',evaluated_mesh(stand))
printcoll.objects.link(print_stand)
# Print on a broad side: constant cross-section, no support required by the design.
print_stand.matrix_world=Matrix(((0,1,0,0),(0,0,1,0),(1,0,0,P['stand_width']/2),(0,0,0,1)))

def export_stl(obj,path):
    mesh=evaluated_mesh(obj);mesh.calc_loop_triangles()
    coords=[obj.matrix_world@v.co for v in mesh.vertices]
    bm=bmesh.new();bm.from_mesh(mesh)
    bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True);bm.free()
    assert bad==0 and vol>0,(bad,vol)
    with open(path,'wb') as f:
        f.write(b'N828t detachable desk cradle prototype - mm'.ljust(80,b' '))
        f.write(struct.pack('<I',len(mesh.loop_triangles)))
        for tri in mesh.loop_triangles:
            a,b,c0=[coords[i] for i in tri.vertices];normal=(b-a).cross(c0-a).normalized()
            f.write(struct.pack('<12fH',*normal,*a,*b,*c0,0))
    result=dict(file=path.name,triangles=len(mesh.loop_triangles),non_manifold_edges=bad,
                solid_volume_mm3=vol,bounds_mm=[max(v[i] for v in coords)-min(v[i] for v in coords) for i in range(3)])
    bpy.data.meshes.remove(mesh);return result

report=export_stl(print_stand,OUT/'N828t_desk_stand_PLA_PETG.stl')
print_stand.hide_set(True);print_stand.hide_render=True
scene['STAND_V2_parameters']=json.dumps(P)
scene['STAND_V2_note']='Removable rigid desk cradle; landscape 60 degrees; gravity seated, not latched. Original case unchanged. Fit untested.'
readme=bpy.data.texts.get('STAND_V2 README') or bpy.data.texts.new('STAND_V2 README')
readme.clear();readme.write(json.dumps(P,indent=2)+'\n\nRemovable stand: PLA or PETG. Case: TPU.\nAssembly shown in tabletop pose; export object is hidden in PRINT ORIENTATION collection.\nNot a folding kickstand and not latched to the case.\nUse provided STL for printing, not the whole assembly.\nOriginal case and camera/USB assumptions are unchanged.\nThe 14.7 mm slot is an initial fit allowance, not calibrated.\n')
script=bpy.data.texts.get('STAND_V2 rebuild_stand.py') or bpy.data.texts.new('STAND_V2 rebuild_stand.py')
script.clear();script.write(SOURCE.replace('OUT = Path(__file__).resolve().parent','OUT = Path('+repr(str(OUT))+')'))

# Conservative static estimate: assumed phone centre halfway up width, halfway through thickness.
com=yz(P['case_width']/2,P['case_thickness']/2)
report['screen_angle_degrees']=P['screen_angle_deg'];report['slot_normal_gap_mm']=front-rear
report['nominal_phone_COM_y_mm']=com[0]
report['static_note']='COM estimate only: assumes centred phone mass. No physical stability or tapping test.'
report['parameters']=P
(OUT/'stand_validation.json').write_text(json.dumps(report,indent=2))

bpy.ops.object.camera_add(location=(155,-170,115));cam=bpy.context.object;cam.name='STAND_V2 camera'
for cc in list(cam.users_collection):cc.objects.unlink(cam)
coll.objects.link(cam)
target=Vector((0,32,30));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=185;scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO'
scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='BOTH'
scene.display.shading.background_type='WORLD';scene.world.color=(.11,.11,.11)
scene.render.resolution_x=1400;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.region_3d.view_distance=220
            sp.region_3d.view_location=target
            sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            sp.shading.color_type='MATERIAL'
case.select_set(True);bpy.context.view_layer.objects.active=case;cam.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'N828t_with_desk_stand.blend'))
scene.render.filepath=str(OUT/'N828t_stand_front.png');bpy.ops.render.render(write_still=True)
cam.location=(155,180,115);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(OUT/'N828t_stand_back.png');bpy.ops.render.render(write_still=True)
print('STAND_COMPLETE',json.dumps(report))
