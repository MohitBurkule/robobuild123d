"""Back-project photo pixels onto a plane x=, y= or z= using solved.json (mm, lid top front edge is y=z=0)."""
import json; import numpy as np; from pathlib import Path
S=json.loads((Path(__file__).parent/'solved.json').read_text())
def ray(p,uv):
    c=S['cameras'][p]; M=np.array(c['R']); d=M.T@np.array([(uv[0]-c['pp'][0])/c['f'],(uv[1]-c['pp'][1])/c['f'],1]); return np.array(c['pos']),d
def on(p,uv,**k):
    o,d=ray(p,uv); a,v=list(k.items())[0]; i='xyz'.index(a); return (o+d*(v-o[i])/d[i]).round(1)
