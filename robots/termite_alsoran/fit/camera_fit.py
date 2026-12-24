"""Joint camera and size solve of Alsoran: hand-picked landmarks in AWS 69 (A) and AWS 68 (B), pixels on enlarged crops.

A: crop of the full photo from (0, 100). B: crop from (345, 110), enlarged four times. The scale comes from the 20 mm wheels.
Prints the fitted sizes (half widths W*, places Y*, heights Z* above the floor), both cameras, and the landmark errors in pixels.
Not used by the build."""
import numpy as np
from scipy.optimize import least_squares
# world: x right, y fwd, z up, floor 0; wheel axle y=0,z=10. scale fixed by wheel R=10
N=dict(WL=48,YL=95,WF=43,YF=80,ZF=5,YT=72,ZT=7,WT=43,WR=43,WB=47,YR=14,ZR=20,ZB=2,YRb=14,YK=30,ZK=19,PW=39,PX=35,PF=70,PZF=6,PR=18,PZR=20,BW=33,BY=-13,BZ=20,XO=43,XI=35,YS=20,ZS=20,XS=33,YB=15,TY=-8,TZ=30,LX=17,LS=11,LK=5.2)
K=list(N)
A=[('WL','YL','0',62,1007),('-WL','YL','0',1375,1047),('WF','YF','ZF',110,883),('-WF','YF','ZF',1380,918),
('WF','YT','ZT',165,772),('-WF','YT','ZT',1360,810),('PW','PF','PZF',228,765),('-PW','PF','PZF',1318,780),
('PX','PR','PZR',418,247),('-PX','PR','PZR',1272,264),
('WR','YR','ZR',410,212),('-WR','YR','ZR',1338,242),('WT','YK','ZK',315,405),('-WT','YK','ZK',1328,440),
('-WB','YRb','ZB',1397,400),('BW','BY','BZ',520,88),('-BW','BY','BZ',1282,110),('0','TY','TZ',880,55)]
B=[('WL','YL','0',37,1092),('-WL','YL','0',1177,1650),('WF','YF','ZF',75,970),('-WF','YF','ZF',1215,1515),
('WF','YT','ZT',148,880),('-WF','YT','ZT',1235,1385),('PW','PF','PZF',175,870),('-PW','PF','PZF',1215,1355),
('PX','PR','PZR',487,378),('-PX','PR','PZR',1355,738),('WR','YR','ZR',410,283),('-WR','YR','ZR',1410,660),
('WT','YK','ZK',350,540),('-WT','YK','ZK',1328,960),('WB','YRb','ZB',332,325),('BW','BY','BZ',590,88),('-BW','BY','BZ',1385,412)]
def val(p,t): return 0. if t=='0' else (-p[t[1:]] if t[0]=='-' else p[t])
def rot(a,e,o):
    f=-np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)]);rt=np.cross(f,[0,0,1]);rt/=np.linalg.norm(rt);dn=np.cross(f,rt)
    c,s=np.cos(o),np.sin(o);return np.array([c*rt+s*dn,-s*rt+c*dn,f])
def proj(X,c):
    a,e,o,d,f,cx,cy,tx,ty=c;Y=(X-np.array([0,40,0]))@rot(a,e,o).T+np.array([tx*100,ty*100,d*100]);return np.c_[f*1000*Y[:,0]/Y[:,2]+cx*1000,f*1000*Y[:,1]/Y[:,2]+cy*1000]
t=np.linspace(0,2*np.pi,120)
def ring(x,r=10):return np.c_[0*t+x,r*np.cos(t),10+r*np.sin(t)]
def res(v,full=False):
    p=dict(zip(K,v));ca,cb=v[len(K):len(K)+9],v[len(K)+9:];o=[]
    for L,c in((A,ca),(B,cb)):
        X=np.array([[val(p,q) for q in l[:3]] for l in L]);o.append(proj(X,c)-np.array([l[3:] for l in L],float))
    w=[]
    ro,ri=proj(ring(p['XO']),ca),proj(ring(p['XI']),ca);w+=[ro[:,0].min()-403,min(ro[:,1].min(),ri[:,1].min())-83,ri[:,0].max()-512]
    ro,ri=proj(ring(-p['XO']),ca),proj(ring(-p['XI']),ca);w+=[ro[:,0].max()-1380,min(ro[:,1].min(),ri[:,1].min())-110]
    ro,ri=proj(ring(p['XO']),cb),proj(ring(p['XI']),cb);w+=[ro[:,0].min()-388,min(ro[:,1].min(),ri[:,1].min())-55,ri[:,0].max()-572]
    ro,ri=proj(ring(-p['XO']),cb),proj(ring(-p['XI']),cb);w+=[ro[:,0].max()-1490,ri[:,1].min()-430]
    d=np.array([0,p['PF']-p['PR'],p['PZF']-p['PZR']]);d=d/np.linalg.norm(d)
    T=np.array([[p['LX']-p['LK']*u,p['PR'],p['PZR']]+np.array([0,1,1])*d*(p['LS']+p['LK']*v) for u,v in((0,0),(0,.688),(6.195,.688))])
    ta=proj(T,ca)-[[678.3,343.3],[669.3,375],[1009,381.7]];tb=proj(T,cb)-[[711.7,596.7],[701.7,629.3],[1033.3,771.7]]
    # whole offset loose, shape tight
    tt=np.r_[ta.mean(0)/6,tb.mean(0)/6,((ta-ta.mean(0))/1.0).ravel(),((tb-tb.mean(0))/1.5).ravel()]
    w+=[(p['XO']-p['XI']-7.8)*10]
    if full:print('text',np.round(ta,1).tolist(),np.round(tb,1).tolist());return p,o,w
    pr=[(p[k]-N[k])*(1.0 if k[0]=='Z' or k=='TZ' else .03) for k in K]
    # images centre: A photo centre full px (1507,654)->crop(1507,554); B (363,266)->crop*4 (72,624)
    return np.r_[np.concatenate(o).ravel()/6,np.array(w)/6,tt,pr,(ca[4]-4.0)*2,(cb[4]-5.3)*2,(ca[5]-2.0)*4,(ca[6]-.45)*4,(cb[5]+.39)*4,(cb[6]-.25)*4,(ca[1]-.5)*10,(cb[1]-.87)*20,(ca[2]+.05)*20,cb[2]*20]
best=None
n0=np.array([N[k] for k in K],float)
def cam(which,c0):
    def g(c):
        X=np.array([[val(N,q) for q in l[:3]] for l in which]);return (proj(X,c)-np.array([l[3:] for l in which],float)).ravel()/10
    return least_squares(g,c0,loss='soft_l1',max_nfev=300,x_scale='jac')
n=len(K)
lo=np.r_[[-60]*n,[1.0,.35,-.13,1.5,2.5,1.4,-.1,-4,-4],[1.6,.7,-.1,2.5,3,-.8,-.2,-4,-4]]
hi=np.r_[[180]*n,[2.3,.9,.13,8,5.5,2.4,1.,4,4],[2.7,1.05,.13,12,6.7,-.2,.45,4,4]]
def camb(which,c0,l,h):
    def g(c):
        X=np.array([[val(N,q) for q in l_[:3]] for l_ in which]);return (proj(X,c)-np.array([l_[3:] for l_ in which],float)).ravel()/10
    return least_squares(g,np.clip(c0,l+1e-6,h-1e-6),bounds=(l,h),max_nfev=300,x_scale='jac')
CA=[camb(A,[1.5,.5,-.05,3.2,4,2,.45,-1,.1],lo[n:n+9],hi[n:n+9])]
CB=[camb(B,[a,.87,0,4.2,5.3,-.39,.25,.9,.7],lo[n+9:],hi[n+9:]) for a in (2.1,)]
for c in CA+CB:print('cam',round(c.cost,1),np.round(c.x,2))
for cb in sorted(CB,key=lambda c:c.cost)[:1]:
    r=least_squares(res,np.r_[n0,CA[0].x,cb.x],bounds=(lo,hi),loss='soft_l1',max_nfev=200,x_scale='jac')
    print(r.cost,np.round(r.x[-18:],2),flush=True)
    if best is None or r.cost<best.cost:best=r
p,o,w=res(best.x,True);print(best.cost,{k:round(float(x),1) for k,x in p.items()})
c=best.x[len(K):];print(np.round(c[:9],2),np.round(c[9:],2),np.degrees(c[[0,1,2,9,10,11]]).round(1))
for L,q in((A,o[0]),(B,o[1])):print([(l[0],l[1],*d.round(0).astype(int).tolist()) for l,d in zip(L,q)])
print(np.round(w))
