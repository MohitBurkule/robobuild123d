"""Two-photo camera and size fit of Defiant: hand-picked landmarks (pixels) in AWS 69 (A) and AWS 68 (C, on an enlarged crop).

Prints the fitted half sizes (lid half width fixed at 31, the CAD uses them x 0.80) and both cameras. Not used by the build."""
import numpy as np
from scipy.optimize import least_squares
# params in units; fix scale: body lid half width BL=1 scaled later (use mm guess 31)
names=dict(W=50,B=34,BL=31,yb=51,yl=49,H=6,h=9,e=4,u=42,b=36,n=57,lt=15,ltr=20,skew=4,la=.2,lar=.2,yp=20,zp=0,af=.1,ar=.1,WL=52,ys=47,Wi=46.5,xc=0,yc=-5,rc=17)
fixed={'BL':31.0}
K=[k for k in names if k not in fixed]
A=[ # 69: full-res px
('-W','R:b','_',150,795),('W','R:b','_',1305,765),('-W','R:n','_',145,960),('W','R:n','_',1305,945),
('-BL','-yl','zl',345,745),('BL','-yl','zl',1055,722),('-BL','yl','zl',230,252),('BL','yl','zl',798,235),
('-B','yb','H',200,240),('B','yb','H',815,228),('W','R:eb','_',1168,560),('-W','R:eb','_',88,575),
('W','F:eb','_',1062,490),('-W','F:eb','_',72,511),('W','F:et','_',1063,425),('-W','F:et','_',68,437),
('-Wi','F:u','_',90,180),('Wi','F:u','_',905,160),('-W','F:n','_',50,122),('W','F:n','_',912,98),
('-WL','R:Tm','_',138,1213),('WL','R:T','_',1408,1200),('-WL','F:T','_',40,48),('WL','F:T','_',893,28),
('0','-ys','zl',702,718),('0','ys','zl',512,253)]
C=[('-W','F:eb','_',1057,771),('-W','F:b','_',903,1028),('W','R:b','_',610,72),('-W','R:b','_',1275,315),('WL','R:T','_',728,28),('-WL','R:Tm','_',1365,250),
('B','yb','H',305,690),('-B','yb','H',800,885),('BL','-yl','zl',710,150),('-BL','-yl','zl',1125,300),('BL','yl','zl',335,680),('-BL','yl','zl',780,860),
('Wi','F:u','_',170,690),('-Wi','F:u','_',840,970),('W','F:n','_',80,750),('-W','F:n','_',803,1072),
('W','F:et','_',350,440),('-W','F:et','_',1060,725),('W','R:eb','_',470,275),
('WL','F:T','_',20,803),('-WL','F:T','_',755,1150),('0','ys','zl',560,748),('0','-ys','zl',908,235)]
SW=dict(n=0)
def val(p,t):
    if t=='0':return 0.
    if t in('H',):return p['H']
    if t=='zl':return p['H']-.8
    if t in names or t[1:] in names:return -p[t[1:]] if t[0]=='-' else p[t]
def pt(p,l):
    x,y,z=l[:3]
    if y[1:2]!=':':return [val(p,x),val(p,y),val(p,z)]
    # frame point  F:s:t   t in top/bot (local); rear = C2 image
    fr,k=y.split(':');a=p['af'] if fr=='F' else p['ar']
    X=val(p,x)
    s,t={'et':(-p['e'],1),'eb':(-p['e'],-1),'u':(p['u'],1),'n':(p['n'],1),'b':(p['b'],-1)}.get(k,(0,0))
    t=t*p['h']/2
    if k[0]=='T':
        L,g=(p['lt'],p['la']) if fr=='F' else (p['ltr'],p['lar'])
        if k=='Tm':L-=p['skew']
        s,t=p['n']+L*np.cos(g),p['h']/2+L*np.sin(g)
    y=p['yp']+s*np.cos(a)-t*np.sin(a);z=p['zp']+s*np.sin(a)+t*np.cos(a)
    return [X,y,z] if fr=='F' else [X,-y,-z]
def rot(r):
    a,e,o=r
    f=-np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
    rt=np.cross(f,[0,0,1]);rt/=np.linalg.norm(rt);dn=np.cross(f,rt)
    c,s=np.cos(o),np.sin(o)
    return np.array([c*rt+s*dn,-s*rt+c*dn,f])
def proj(X,cam):
    a,e,o,d,f,cx,cy=cam
    Y=X@rot((a,e,o)).T+np.array([0,0,d*100]);return np.c_[f*1000*Y[:,0]/Y[:,2]+cx*1000,f*1000*Y[:,1]/Y[:,2]+cy*1000]
def res(v,full=False):
    p=dict(zip(K,v[:len(K)]),**fixed);out=[]
    for L,cam,s in((A,v[len(K):len(K)+7],1),(C,v[len(K)+7:],1)):
        X=np.array([pt(p,l) for l in L]);uv=np.array([l[3:] for l in L],float)
        out.append((proj(X,cam)-uv))
    if full:return p,out
    ci=[]
    t=np.linspace(0,2*np.pi,90)
    X=np.c_[p['xc']+p['rc']*np.cos(t),p['yc']+p['rc']*np.sin(t),0*t+p['H']-.8]
    u=proj(X,v[len(K):len(K)+7]);ci+=[u[:,0].min()-434,u[:,1].min()-430,u[:,1].max()-617]
    u=proj(X,v[len(K)+7:]);ci+=[u[:,0].max()-922,u[:,1].min()-319,u[:,1].max()-525]
    pr=[(v[i]-names[k])*(1. if k in('af','ar','la','lar') else .05) for i,k in enumerate(K)]
    c=v[len(K):]
    return np.r_[np.array(ci)/3,np.concatenate(out).ravel()/6,pr,[(c[5]-.0)*.2,(c[6]-.6)*.2,(c[12]-1.1)*.2,(c[13]-.8)*.2]]
best=None
for a1 in(-1.7,-1.4):
 for e in(.6,.9):
  for a2 in(1.9,1.2,2.4):
   for e2 in (.7,1.0):
    v0=np.r_[[names[k] for k in K],[a1,e,0,3,3,.6,.6],[a2,e2,0,4,4,.7,.6]]
    r=least_squares(res,v0,loss='soft_l1',max_nfev=600)
    if best is None or r.cost<best.cost:best=r
p,o=res(best.x,True)
print(best.cost,best.nfev);print({k:round(float(x),1) for k,x in p.items()})
c=best.x[len(K):];print(np.round(c[:7],2),np.round(c[7:],2),np.degrees(c[[0,1,2,7,8,9]]).round(1))
for L,q in((A,o[0]),(C,o[1])):
  for l,d in zip(L,q):print(l[:3],d.round(0))
