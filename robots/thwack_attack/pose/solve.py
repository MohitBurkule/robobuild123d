"""Joint camera and landmark solve over the three photos; writes cameras.json. Starts from the last saved cameras."""
import json
from pathlib import Path

import numpy as np
import solve_points as S
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
S.K=1.0  # now all picks in original px
P=S.P
for n in P:
    if 76 in P[n]: P[n][76]=tuple(None if q is None else (q[0]*2033/2000,q[1]*2033/2000) for q in P[n][76])
P['tpRIl']={74:((470,475),None),77:((1257,395),None)}
P['tpRIr']={74:(None,(385,518)),76:(None,(1418,432)),77:(None,(1168,345))}
del P['tpRI']; del P['wingTop']
P['wedBot']={74:(None,(852,1201)),76:((762,999),(484,552)),77:((875,1045),(362,590))}
P['wedTop']={74:((1279,612),(782,1051)),76:((812,783),(556,416)),77:((948,893),(415,460))}
P['wingBot'][76]=((845,1066),None)
P['pivot'][76]=((999.4,532.8),None)
P['cap']={76:((1829,314),None),77:((1515,221),None)}
P['mot']={74:(None,(200.8,291))}
P['spike']={74:(None,(41.7,431)),76:(None,(1957.5,500)),77:(None,(1564,327))}
P['armC']={74:(None,(379,502))}
S.names[:]=list(P); S.idx.clear(); S.idx.update({n:i for i,n in enumerate(S.names)})
S.g.update({'tpRIl':(12,-35,25),'tpRIr':(5,-35,25),'armC':(8,-45,20)})
idx=S.idx
def res(v,full=False):
    C,F,X=S.unpack(v); out=[];lab=[]
    for k,ph in enumerate(S.cams):
        Q=[];T=[]
        for n in S.names:
            o=P[n].get(ph)
            if not o: continue
            for s,uv in zip((-1,1),o):
                if uv is None: continue
                Q.append(X[idx[n]]*[s,1,1]);T.append(uv);lab.append((ph,n,s))
        out.append(S.proj(C[k],F[k],ph,np.array(Q))-np.array(T,float))
    e=np.vstack(out)
    if full: return e,lab
    i=lambda n:X[idx[n]]
    z=i('tpFO')[2]
    pri=[(F-2.7)/.5,20*np.array([i('forktip')[2]-0.3,i('botF')[2]-0.3,*(z-i(n)[2] for n in('tpRO','tpFIl','tpFIr','tpRIl','tpRIr')),i('tpFO')[0]-i('tpRO')[0],i('sideF')[0]-i('sideR')[0],i('sideF')[0]-i('botF')[0],i('kinkF')[2]-i('kinkR')[2],i('tpRIr')[0]-3-0*i('tpFIr')[0]+0 if 0 else 0, i('sideF')[2]-i('sideR')[2]]),
     200*np.array([i('sideF')[0]-46,i('sideF')[1]+i('sideR')[1]]),5*np.array([i('mot')[1]-i('cap')[1],i('mot')[2]-i('cap')[2],i('spike')[0]-i('mot')[0],i('armC')[0]-i('mot')[0]]), 1*np.array([i('mot')[0]-8])]
    return np.r_[(e/3).ravel(),*pri]
HERE = Path(__file__).parent / 'cameras.json'
saved = json.loads(HERE.read_text())
C0 = np.r_[np.ravel(saved['C']), saved['F']]
v0=np.r_[C0,np.array([S.g[n] for n in S.names],float).ravel()]
r=least_squares(res,v0,loss='soft_l1',max_nfev=800)
e,l=res(r.x,True);C,F,X=S.unpack(r.x)
if __name__=='__main__':
    print('rms',np.sqrt((e**2).mean()),'med',np.median(np.hypot(*e.T)),F)
    for n in S.names: print(f'{n:9s}',X[idx[n]].round(1),[(a[0],a[2],int(np.hypot(*q))) for q,a in zip(e,l) if a[1]==n])
    HERE.write_text(json.dumps({**saved, 'C': C.round(6).tolist(), 'F': F.round(6).tolist()}, indent=1))
