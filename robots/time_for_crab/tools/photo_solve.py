import numpy as np
from scipy.optimize import least_squares
S={67:(1400,960),71:(1400,936),73:(639,517)}
o={ # name:{photo:(u,v)}; + = robot right (+x)
'S+':{67:(238,283),71:(183,251),73:(498,203)},'S-':{67:(1052,174),71:(988,188),73:(165,262)},
'H+':{67:(263,210),71:(216,181),73:(507,260)},'H-':{67:(957,115),71:(900,126),73:(205,317)},
'B':{67:(663,241),71:(598,242),73:(332,209)},
'R+':{67:(147,143),71:(122,112),73:(571,325)},'R-':{67:(985,40),71:(930,55),73:(183,408)},
'A+':{67:(250,516),71:(181,488),73:(440,121)},'A-':{67:(1176,374),71:(1157,382),73:(109,178)},
'U+':{67:(580,490),71:(503,480),73:(318,28)},'U-':{67:(1018,398),71:(1072,428),73:(175,30)},
'L+':{67:(605,892),71:(522,878)},'L-':{67:(1005,803),71:(1065,840)},
'b-':{73:(183,455)}}
W=78.
G=['sx','sy','hx','hy','by','yr','px','py','ax','ay','za','ux','uy','uz','lx','ly','lz','zb']
g0=[32,8,32,-8,8,-24,33,8,42,34,-6,20,52,2,18,60,-28,-24]
th0=[0]*6
def cam(c,X,ph):
    az,el,ro,d,lf,tx,ty=c; az,el,ro=np.radians([az,el,ro]); w,h=S[ph]
    f=np.exp(lf)*w
    fw=-np.array([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)])
    r=np.cross(fw,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,fw)
    r2=r*np.cos(ro)+u*np.sin(ro);u2=-r*np.sin(ro)+u*np.cos(ro)
    T=np.array([tx,ty,0]);P=X-T
    z=P@fw+d*100
    return np.c_[w/2+f*(P@r2)/z,h/2-f*(P@u2)/z]
def rot(p,piv,a):
    c,s=np.cos(a),np.sin(a);q=np.array(p,float);d=q[:2]-piv;q[:2]=piv+[c*d[0]-s*d[1],s*d[0]+c*d[1]];return q
def pts(g,th,i):
    v=dict(zip(G,g));X={}
    for s,n in((1,'+'),(-1,'-')):
        X['S'+n]=(s*v['sx'],v['sy'],0);X['H'+n]=(s*v['hx'],v['hy'],0);X['R'+n]=(s*W/2,v['yr'],0)
        X['b'+n]=(s*W/2,v['yr'],v['zb'])
        a=th[2*i+(s<0)]; pv=np.array([s*v['px'],v['py']])
        for k in'AUL':
            c=dict(A=('ax','ay','za'),U=('ux','uy','uz'),L=('lx','ly','lz'))[k]
            X[k+n]=rot((s*v[c[0]],v[c[1]],v[c[2]]),pv,-s*np.radians(a))
    X['B']=(0,v['by'],0);return X
P=[67,71,73]
def unpack(x):return x[:len(G)],x[len(G):len(G)+6],[x[len(G)+6+7*i:len(G)+13+7*i] for i in range(3)]
def res(x,full=False):
    g,th,cs=unpack(x);r=[];rep=[]
    for i,ph in enumerate(P):
        X=pts(g,th,i);n=[k for k in o if ph in o[k]]
        uv=cam(cs[i],np.array([X[k] for k in n],float),ph);t=np.array([o[k][ph] for k in n])
        e=(uv-t)*(1400/S[ph][0]*(.6 if ph==73 else 1));r+=list(e.ravel());rep+=[(ph,k,*np.round(a,1)) for k,a in zip(n,e)]
    if full:return rep
    v=dict(zip(G,g))
    r+=[th[0]*1,th[1]*1,(v['px']-v['sx'])*1.,(v['py']-v['sy'])*1.]+[ (c[4]-.4)*3 for c in cs]
    return np.array(r)
if __name__=="__main__":
 best=None
 for a67 in(65,75,85):
   for el in(30,42):
     x0=np.r_[g0,th0,[a67,el,0,4,.3,0,15],[a67,el,0,4,.3,0,15],[-110,45,0,8,.8,0,15]]
     s=least_squares(res,x0,loss='soft_l1',f_scale=8,x_scale=np.r_[np.ones(len(G))*5,np.ones(6)*3,np.tile([5,5,5,.5,.2,5,5],3)],max_nfev=600)
     print(a67,el,s.cost)
     if best is None or s.cost<best.cost:best=s
 g,th,cs=unpack(best.x)
 print({k:round(float(v),1) for k,v in zip(G,g)});print('th',np.round(th,1));print(np.round(cs,2));np.save('x.npy',best.x)
 for q in res(best.x,True):print(*q)
