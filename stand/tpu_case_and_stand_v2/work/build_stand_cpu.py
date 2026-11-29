from pathlib import Path
import ast, math, struct, json, shutil
import numpy as np
from PIL import Image

ROOT=Path('/Users/syu/Documents/Codex/2026-10-21/referenced-chatgpt-conversation-this-is-an')
OUT=ROOT/'outputs/stand_v2'
P=dict(screen_angle_deg=60.,stand_width=70.,base_depth=76.,base_rear_height=3.,
       back_contact_height_along_phone=36.,front_stop_height_along_phone=3.,
       bottom_edge_y=20.,bottom_edge_z=5.,seat_bottom_clearance=.5,rear_clearance=.5,
       front_clearance=1.,front_stop_thickness=3.,edge_bevel=.6,case_width=72.,case_thickness=13.2)
t=math.radians(P['screen_angle_deg']);c=math.cos(t);s=math.sin(t)
def yz(u,t):return (20+u*c-t*s,5+u*s+t*c)
raw=[(0,0),(76,0),(76,3),yz(36,-.5),yz(-.5,-.5),yz(-.5,14.2),yz(3,14.2),yz(3,17.2),(0,3)]
# Inset corner chamfers, including slot corners; no unsupported curved overhangs.
poly=[]
for i,v in enumerate(raw):
    a=np.array(raw[i-1]);v=np.array(v);b=np.array(raw[(i+1)%len(raw)])
    d=min(.6,np.linalg.norm(a-v)*.2,np.linalg.norm(b-v)*.2)
    poly.extend([tuple(v+(a-v)/np.linalg.norm(a-v)*d),tuple(v+(b-v)/np.linalg.norm(b-v)*d)])
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def earclip(p):
    ids=list(range(len(p)));tris=[]
    while len(ids)>3:
        found=False
        for j,b in enumerate(ids):
            a=ids[j-1];cc=ids[(j+1)%len(ids)]
            if cross(p[a],p[b],p[cc])<=1e-8:continue
            if any(min(cross(p[a],p[b],p[k]),cross(p[b],p[cc],p[k]),cross(p[cc],p[a],p[k]))>=-1e-8 for k in ids if k not in (a,b,cc)):continue
            tris.append((a,b,cc));ids.pop(j);found=True;break
        if not found:raise ValueError('Polygon is not simple')
    tris.append(tuple(ids));return tris
n=len(poly);v=np.array([(x,y,z) for x in (-35,35) for y,z in poly],float)
faces=[]
for a,b,cc in earclip(poly):faces.extend([(cc,b,a),(a+n,b+n,cc+n)])
for i in range(n):
    j=(i+1)%n;faces.extend([(i,j,j+n),(i,j+n,i+n)])
faces=np.array(faces,int)
def volume(v,f):return float(np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6)
if volume(v,faces)<0:faces=faces[:,::-1]
pv=np.column_stack((v[:,1],v[:,2],v[:,0]+35))
def stl(path,verts,fs):
    with open(path,'wb') as out:
        out.write(b'N828t desk support prototype - millimetres'.ljust(80,b' '));out.write(struct.pack('<I',len(fs)))
        for tri in verts[fs]:
            no=np.cross(tri[1]-tri[0],tri[2]-tri[0]);no=no/np.linalg.norm(no)
            out.write(struct.pack('<12fH',*no,*tri.flatten(),0))
stl(OUT/'N828t_desk_stand_PLA_PETG.stl',pv,faces)
# A narrow 10 mm-wide profile coupon checks the fit before printing the complete stand.
cv=pv.copy();cv[:,2]=np.where(cv[:,2]>35,10,0)
stl(OUT/'N828t_stand_slot_test_10mm.stl',cv,faces)
def loadstl(path):
    b=path.read_bytes();n=struct.unpack_from('<I',b,80)[0]
    return np.array([struct.unpack_from('<12fH',b,84+i*50)[3:12] for i in range(n)]).reshape(-1,3,3)
case=loadstl(ROOT/'outputs/N828t_TPU_case.stl')
# Assembled pose: landscape, 60 degrees to desk.
rot=np.array([[0,-1,0],[c,0,-s],[s,0,c]])
case=case@rot.T+np.array([0,20+36*c,5+36*s])
stand=v[faces]
with open(OUT/'N828t_case_and_stand_assembly.obj','w') as out:
    out.write('# Coordinates are millimetres. Assembly pose, NOT print orientation.\nmtllib N828t_assembly.mtl\n')
    off=0
    for name,mat,tris in [('TPU_case_reference','blue',case),('Rigid_desktop_stand','orange',stand)]:
        out.write(f'o {name}\nusemtl {mat}\n')
        for point in tris.reshape(-1,3):out.write('v '+' '.join(f'{x:.6f}' for x in point)+'\n')
        for k in range(len(tris)):out.write(f'f {off+3*k+1} {off+3*k+2} {off+3*k+3}\n')
        off+=len(tris)*3
(OUT/'N828t_assembly.mtl').write_text('newmtl blue\nKd 0.05 0.28 0.38\nnewmtl orange\nKd 0.85 0.30 0.065\n')

def render(camera,path):
    W,H=1400,1050;camera=np.array(camera,float);target=np.array([0,32,30.])
    forward=target-camera;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    im=np.full((H,W,3),238.,dtype=float);depth=np.full((H,W),np.inf)
    light=np.array([-.3,-.5,1.]);light/=np.linalg.norm(light)
    ground=np.array([[[-100,-15,-.2],[100,-15,-.2],[100,100,-.2]],[[-100,-15,-.2],[100,100,-.2],[-100,100,-.2]]])
    for tris,color in [(ground,[218,220,222]),(case,[27,105,132]),(stand,[225,107,39])]:
        for tri in tris:
            rel=tri-target
            xy=np.column_stack((rel@right*6.3+W/2,H/2-rel@up*6.3));z=(tri-camera)@forward
            normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal)
            shade=.54+.46*abs(normal@light)
            lo=np.maximum(np.floor(xy.min(0)).astype(int),0);hi=np.minimum(np.ceil(xy.max(0)).astype(int),[W-1,H-1])
            if np.any(hi<lo):continue
            xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
            a,b,cc=xy;den=(b[1]-cc[1])*(a[0]-cc[0])+(cc[0]-b[0])*(a[1]-cc[1])
            if abs(den)<1e-8:continue
            u=((b[1]-cc[1])*(xx-cc[0])+(cc[0]-b[0])*(yy-cc[1]))/den
            q=((cc[1]-a[1])*(xx-cc[0])+(a[0]-cc[0])*(yy-cc[1]))/den;r=1-u-q
            zz=u*z[0]+q*z[1]+r*z[2];sl=(slice(lo[1],hi[1]+1),slice(lo[0],hi[0]+1))
            mask=(u>=0)&(q>=0)&(r>=0)&(zz<depth[sl]);depth[sl][mask]=zz[mask];im[sl][mask]=np.array(color)*shade
    Image.fromarray(np.clip(im,0,255).astype('uint8')).save(path)
render((155,-170,115),OUT/'N828t_stand_front.png')
render((155,180,115),OUT/'N828t_stand_back.png')

from collections import Counter
edges=Counter(tuple(sorted((int(a),int(b)))) for f in faces for a,b in zip(f,np.roll(f,-1)))
assert all(k==2 for k in edges.values())
report=dict(parameters=P,triangle_count=len(faces),non_manifold_edges=0,solid_volume_mm3=volume(pv,faces),
            print_bounds_mm=np.ptp(pv,axis=0).tolist(),slot_gap_mm=14.7,profile_chamfer_mm=.6,
            approximate_phone_COM_y_mm=yz(36,6.6)[0],physical_fit_verified=False,
            note='Standalone detachable gravity cradle. 60-degree nominal pose. Not locked to case. CPU-generated STL and OBJ; Blender generator pending execution.')
(OUT/'stand_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
