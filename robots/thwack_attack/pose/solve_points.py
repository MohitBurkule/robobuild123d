import numpy as np, sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
K=2033/2000
# name: (sym?, {photo:(L or None, R or None)})  L = robot left (-x)
P={
'forktip':{74:((1665,997),(1357,1383)),76:((187,1078),(63,712)),77:((440,1213),(85,848))},
'barb':{74:((1550,905),(1220,1275)),76:((342,985),(192,640)),77:((540,1107),(178,757))},
'forkroot':{74:((1255,790),(910,1120)),76:((718,915),(515,600)),77:((815,980),(440,635))},
'wscrU':{74:((1167,733),(947,940)),76:((727,718),(583,527)),77:((777,792),(525,590))},
'wscrL':{74:((1196,793),(957,1020)),76:((697,803),(549,585)),77:((760,866),(494,641))},
'wedTop':{74:((1280,608),(800,1040)),76:((820,795),(550,415)),77:((948,893),(415,460))},
'wedBot':{74:(None,(825,1213)),76:((748,985),None),77:((875,1045),None)},
'wingBot':{74:(None,(755,1240)),76:((832,1048),None),77:((970,1093),None)},
'wingTop':{74:((1305,680),(738,1135)),76:((875,880),None),77:((995,960),None)},
'sideF':{74:(None,(392,1007)),76:((1287,897),None),77:((1303,878),None)},
'sideR':{74:(None,(224,896)),76:((1523,833),None),77:((1458,773),None)},
'kinkF':{74:(None,(505,980)),76:((1180,825),None),77:((1232,850),None)},
'kinkR':{74:(None,(180,775)),76:((1610,715),None),77:((1500,655),None)},
'botF':{74:(None,(620,1208)),76:((1000,1044),None),77:((1090,1055),None)},
'tpRO':{74:((640,362),(180,640)),76:((1655,605),(1250,315)),77:((1480,525),(975,235))},
'tpFO':{74:((1168,590),(735,960)),76:((922,773),(640,405)),77:((992,825),(515,443))},
'tpRI':{74:((470,475),(385,518)),76:((1525,475),(1395,425)),77:((1257,395),(1168,345))},
'tpFIl':{74:((1037,712),None),76:((805,625),None),77:((808,663),None)},
'tpFIr':{74:(None,(873,838)),77:(None,(632,540))},
'pivot':{76:((985,523),None),77:((923,558),None)},
'cap':{76:((1799,309),None),77:((1511,219),None)},
'mot':{74:(None,(201,287))},
'spike':{74:(None,(45,432)),76:(None,(1925,492)),77:(None,(1563,325))},
}
names=list(P); idx={n:i for i,n in enumerate(names)}
size={74:(1696,1428),76:(2033,1177),77:(1697,1306)}
g={'forktip':(20,100,1),'barb':(20,88,5),'forkroot':(20,45,3),'wscrU':(22,42,18),'wscrL':(22,45,10),'wedTop':(38,40,25),'wedBot':(38,48,2),'wingBot':(46,45,0),'wingTop':(46,40,15),
'sideF':(48,12,12),'sideR':(48,-12,12),'kinkF':(48,20,20),'kinkR':(48,-20,20),'botF':(48,35,0),'tpRO':(33,-35,25),'tpFO':(33,35,25),'tpRI':(5,-35,25),'tpFIl':(12,35,25),'tpFIr':(12,35,25),'pivot':(13,20,33),'cap':(12,-70,40),'mot':(8,-70,40),'spike':(6,-95,20)}
def cam0(az,el,d):
    a,e=np.radians(az),np.radians(el); p=d*np.array([np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)])
    f=-p/np.linalg.norm(p); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); dn=np.cross(f,r)
    Rm=np.array([r,dn,f]); return np.r_[R.from_matrix(Rm).as_rotvec(),Rm@(-p)]
cams=[74,76,77]; c0=[cam0(40,35,350),cam0(-55,25,350),cam0(-50,35,350)]
def unpack(v):
    return v[:18].reshape(3,6),v[18:21],v[21:].reshape(-1,3)
def proj(c,f,ph,X):
    q=R.from_rotvec(c[:3]).apply(X)+c[3:]; w,h=size[ph]
    return q[:,:2]/q[:,2:]*f*1000+[w/2,h/2]
def res(v,full=False):
    C,F,X=unpack(v); out=[];lab=[]
    for k,ph in enumerate(cams):
        Q=[];T=[]
        for n in names:
            o=P[n].get(ph)
            if not o: continue
            for s,uv in zip((-1,1),o):
                if uv is None: continue
                x=X[idx[n]]*[s,1,1]; Q.append(x); T.append(np.array(uv,float)*(K if ph==76 else 1)); lab.append((ph,n,s))
        out.append((proj(C[k],F[k],ph,np.array(Q))-T))
    e=np.vstack(out)
    if full: return e,lab
    i=lambda n:X[idx[n]]
    pri=[3*(F-1.4)/.4, 20*np.array([i('forktip')[2]-0.3, i('botF')[2]-0.0, (i('tpFO')[2]-i('tpRO')[2]), i('tpFO')[2]-i('tpRI')[2],i('tpFO')[2]-i('tpFIl')[2],i('tpFO')[2]-i('tpFIr')[2], i('tpFO')[0]-i('tpRO')[0]]),
      200*np.array([i('sideF')[0]-46, i('sideF')[1]+i('sideR')[1]]), 2*np.array([i('mot')[0]-8,i('mot')[1]-i('cap')[1],i('mot')[2]-i('cap')[2]])]
    return np.r_[(e/3).ravel(),*pri]
if __name__=='__main__':
    v0=np.r_[np.concatenate(c0),[1.4]*3,np.array([g[n] for n in names],float).ravel()]
    r=least_squares(res,v0,loss='soft_l1',max_nfev=600)
    e,l=res(r.x,True); C,F,X=unpack(r.x)
    print('cost',r.cost,'rms',np.sqrt((e**2).mean()),'f',F)
    for n in names: print(f'{n:9s}',X[idx[n]].round(1),' err',[ (a[0],a[2],int(np.hypot(*q))) for q,a in zip(e,l) if a[1]==n])
    for k,ph in enumerate(cams):
        p=-R.from_rotvec(C[k][:3]).inv().apply(C[k][3:]); print(ph,'cam',p.round(0),'az',np.degrees(np.arctan2(p[0],p[1])).round(1),'el',np.degrees(np.arcsin(p[2]/np.linalg.norm(p))).round(1))
    np.save('/tmp/w/v.npy',r.x)
