"""Joint solve of both photo cameras and the mirror-symmetric 3D landmarks. Scale: M3 pan heads are 5.6 mm, M2 pan
heads 4 mm across (measured px in SCREWS). Writes solved.json."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
H=Path(__file__).parent; L=json.loads((H/'landmarks.json').read_text()); P=['aws74','aws76']
SIZE={'aws74':(1323,978),'aws76':(1713,1249)}
SCREWS=[('aws76','big_r',62,5.6),('aws76','s1_r',45,4.0),('aws76','s1_l',40,4.0),('aws76','s2_r',41,4.0),('aws74','big_l',49,5.6),('aws74','big_r',45,5.6),('aws74','s1_l',32,4.0),('aws74','s1_r',30,4.0)]
names=sorted({k[:-2] for p in P for k in L[p]}); ix={n:i for i,n in enumerate(names)}
n=len(names)
def unpack(v): return v[:3*n].reshape(n,3), {p:v[3*n+9*i:3*n+9*i+9] for i,p in enumerate(P)}
def cam(c,X):
    q=R.from_rotvec(c[:3]).apply(X)+c[3:6]*100; f=c[6]*1000
    return np.c_[f*q[:,0]/q[:,2]+c[7]*1000, f*q[:,1]/q[:,2]+c[8]*1000], q[:,2]
def pt(X,k):
    q=X[ix[k[:-2]]].copy(); s=k[-1]; q[0]=abs(q[0])*(1 if s=='r' else -1) if s!='c' else q[0]; return q
SAMEZ=[('lid_f','lid_b'),('lid_f','s1'),('lid_f','s2'),('lid_f','s3'),('lid_f','sc'),('ftip','tip'),('tip','wbo'),('tip','wbi'),('wti','wto')]
SAMEY=[('lego','legi'),('creo','crei'),('topo','topi'),('wti','wto'),('wbi','wbo')]
SAMEX=[('lid_f','lid_b'),('s1','s2'),('s1','s3'),('lego','creo'),('lego','topo'),('legi','crei'),('legi','topi'),('barb','ftip'),('kink','ftip'),('wti','wbi'),('wto','wbo'),('blk','seam')]
def res(v,full=False):
    X,C=unpack(v); o=[]; per=[]
    for p in P:
        ks=list(L[p]); W=np.array([pt(X,k) for k in ks]); uv,z=cam(C[p],W); d=uv-np.array([L[p][k] for k in ks]); o.append(d.ravel()/3); per+=[(p,k,*np.round(e,1)) for k,e in zip(ks,d)]
        w,h=SIZE[p]; o.append([(C[p][7]*1000-w/2)/250,(C[p][8]*1000-h/2)/250,(np.log(C[p][6]/2.4))/.5])
        for q,k,px,mm in SCREWS:
            if q==p: o.append([(C[p][6]*1000*mm/z[ks.index(k)]-px)/2.5])
    for pr,a in ((SAMEX,0),(SAMEY,1),(SAMEZ,2)): o.append([(X[ix[s]][a]-X[ix[t]][a])/.4 for s,t in pr])
    o.append([X[ix['lid_f']][2]/.01, (X[ix['lid_f']][1])/.01])
    if full: return per
    return np.concatenate([np.ravel(a) for a in o])
g={'lid_f':(33,0,0),'lid_b':(33,-70,0),'s1':(30,-4,0),'s2':(30,-30,0),'s3':(30,-60,0),'sc':(0,-60,0),'big':(20,4,-10),'lego':(15,8,-6),'legi':(10,8,-6),'creo':(15,-50,8),'crei':(10,-50,8),'topo':(15,-60,18),'topi':(10,-60,18),'blk':(15,10,-16),'seam':(15,18,-20),'tip':(15,40,-28),'whr':(48,-50,-10),'whf':(48,-15,-10),'barb':(28,30,-18),'ftip':(28,50,-28),'kink':(28,10,-20),'piv':(16,-68,5),'ttube':(16,-65,14),'ftube':(16,-2,4),'wto':(45,4,0),'wti':(22,4,0),'wbo':(45,35,-28),'wbi':(22,35,-28)}
X0=np.array([g[k] for k in names],float)
def look(az,el,d,f,wh):
    a,e=np.radians([az,el]); c=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)]); z=-c; x=np.cross(z,[0,0,1]); x/=np.linalg.norm(x); y=np.cross(z,x); M=np.array([x,y,z])
    return np.r_[R.from_matrix(M).as_rotvec(), M@np.array([0,20,10])*.01+np.array([0,0,d/100]), f/1000, wh[0]/2000, wh[1]/2000]
best=None
for az in (100,115):
  for d in (250,350):
    v0=np.r_[X0.ravel(),look(az,35,d,d*8.5,SIZE['aws74']),look(180-az-10,35,d,d*11,SIZE['aws76'])]
    s=least_squares(res,v0,loss='soft_l1',x_scale='jac',max_nfev=400)
    if best is None or s.cost<best.cost: best=s
X,C=unpack(best.x); print('cost',best.cost)
out={'points':{k:[round(float(abs(q[0]) if k!='sc' else q[0]),1),*[round(float(a),1) for a in q[1:]]] for k,q in zip(names,X)},'cameras':{}}
for p in P:
    M=R.from_rotvec(C[p][:3]).as_matrix(); c=-M.T@(C[p][3:6]*100)
    out['cameras'][p]={'R':M.round(5).tolist(),'t':(C[p][3:6]*100).round(2).tolist(),'f':round(C[p][6]*1000,1),'pp':(C[p][7:9]*1000).round(1).tolist(),'pos':c.round(1).tolist()}
    v=c-np.array([0,-25,-10]); print(p,'az',np.degrees(np.arctan2(v[1],v[0])).round(1),'el',np.degrees(np.arcsin(v[2]/np.linalg.norm(v))).round(1),'dist',np.linalg.norm(v).round(),out['cameras'][p]['f'],out['cameras'][p]['pp'])
for k,q in out['points'].items(): print(k,q)
bad=[e for e in res(best.x,True) if abs(e[2])+abs(e[3])>12]; print(*bad,sep='\n')
(H/'solved.json').write_text(json.dumps(out,indent=1))
