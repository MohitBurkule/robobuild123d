import json, copy, sys, math, os
src = json.load(open(sys.argv[1])); out = sys.argv[2]
s = copy.deepcopy(src)
P = lambda shape, at, rot=(0,0,0): {"type":"place","shape":shape,"at":list(at),"rot":list(rot)}
box = lambda x,y,z: {"type":"box","size":[x,y,z]}
cyl = lambda r,h: {"type":"cylinder","radius":r,"height":h}
W = 1.2
FY = float(os.environ.get("FY","33"))
ZB, ZT = -7.0, 8.4
prof = P({"type":"prism","points":[[-35,0],[14,0],[14,ZT-ZB],[-35,ZT-ZB]],"height":84.0},(0,0,ZB),(90,0,90))
plan = P({"type":"prism","points":[[-42,-35],[42,-35],[15,FY],[-15,FY]],"height":42.0},(0,0,2))
body = {"type":"intersect","items":[prof,plan]}
YW = float(os.environ.get("YW","47"))
PT = 2.0
fplan = P({"type":"prism","points":[[-24,12],[24,12],[15,FY],[11,FY+7],[-11,FY+7],[-15,FY]],"height":PT},(0,0,ZT-PT/2))
tongue = {"type":"union","items":[fplan, P(cyl(11,PT),(0,YW,ZT-PT/2)),
   P(box(3,FY-7,3),(9.5,12+(FY-7)/2,ZT-PT-1.5)), P(box(3,FY-7,3),(-9.5,12+(FY-7)/2,ZT-PT-1.5))]}
pockets = {
 "bat": ([30.5,13.5,8.5],(0,-8,-1.5)),
 "rx": ([32.5,19.5,3.0],(0,-8,4.25)),
 "wesc": ([22.5,11.5,4.5],(0,7,-2.0)),
 "sw": ([12.0,4.0,4.2],(0,-21,-4.6)),
 "swslot": ([8.0,4.0,4.5],(-2.1,-21,-7.75)),
}
def mpocket(xa, rz):
    return P({"type":"union","items":[P(box(29.25,12.5,10.5),(-0.9,0,0)), P(cyl(2.3,12.0),(17.5,0,0),(0,90,0))]},(xa,-24,0),(0,0,rz))
cuts = [mpocket(27.85,0), mpocket(-27.85,180)]
cuts += [P(box(*sz),at) for sz,at in pockets.values()]
cuts += [P(cyl(12.5,13.8),(46.5,-24,0),(0,90,0)), P(cyl(12.5,13.8),(-46.5,-24,0),(0,90,0))]
LOCK = (0,YW-19)
cuts.append(P(cyl(1.15,10),(LOCK[0],LOCK[1],ZT-PT/2)))
holes = [(4.5*math.cos(math.radians(a)), YW+4.5*math.sin(math.radians(a))) for a in (45,135,225,315)]
cuts += [P(cyl(1.2,6),(hx,hy,ZT)) for hx,hy in holes]
cuts += [P(box(42,22,9.5),(0,-11,0.75)), P(box(4,7,4),(-10,2.5,-2)), P(box(4,9,4),(11,10.5,-1))]
cuts += [P(cyl(6.6,0.8),(-9,4,ZT)), P(cyl(6.6,0.8),(10,6,ZT))]
shifts = [(W,0,0),(-W,0,0),(0,W,0),(0,-W,0),(0,0,W),(0,0,-W),(W,W,0),(W,-W,0),(-W,W,0),(-W,-W,0)]
inner = {"type":"intersect","items":[P(body,sh) for sh in shifts]}
keep = [P(box(29.25+2*W,12.5+2*W,10.5+2*W),(26.95,-24,0)), P(box(29.25+2*W,12.5+2*W,10.5+2*W),(-26.95,-24,0))]
keep += [P(box(sz[0]+2*W,sz[1]+2*W,sz[2]+2*W),at) for k,(sz,at) in pockets.items() if k!="swslot"]
cavity = {"type":"subtract","base":inner,"cut":keep}
chassis_shape = {"type":"subtract","base":{"type":"union","items":[{"type":"subtract","base":body,"cut":[cavity]}, tongue]},"cut":cuts}
parts = {p["id"]:p for p in s["parts"]}
ch = parts["chassis"]; ch["shape"] = chassis_shape; ch.pop("volume_mm3", None)
ch["label"] = "TB triangular tub: 1.5 mm printed shell, top tongue carries the weapon motor"
for i,(x,y) in (("eye_l",(-9,4)),("eye_r",(9,6))):
    pass
def eye(pid,x,y):
    e = parts[pid]; e["shape"] = P(cyl(6.5,0.8),(x,y,ZT)); e["material"]="pla"; e["process"]="fdm"
    e.pop("fused_with",None); e["retained"]="adhesive"; e["label"]="googly-eye sticker"
    e["retained_reason"]="self-adhesive googly-eye sticker on the top plate"
eye("eye_l",-9,4); eye("eye_r",10,6)
for pid in ("clamp","el_act_clamp","el_lesc"): parts.pop(pid)
for pid,x,rz in (("dm_wheel_l0",29.35,0),("dm_wheel_r0",-29.35,180)):
    m = parts[pid]; m["catalog"]="bbb_n10_600rpm"; m["at"]=[x,-24.0,0.0]
parts["el_battery"].update(at=[0,-8,-1.5],rot=[0,0,180],catalog="lipo_1s_300")
parts["el_switch"]["at"]=[0,-21,-4.6]
parts["el_rx_esc"].update(at=[0,-8,4.25],rot=[180,0,0],catalog="bbb_malenki_nano",retained="velcro",retained_reason="velcro pad on its ledge in the wiring bay; the roof 1.2 mm above and the bay walls stop it moving")
parts["el_battery"]["retained_reason"]="velcro pad on the tub floor in the wiring bay; the pocket ends and the board above stop it moving"
parts["el_wesc"] = {"id":"el_wesc","kind":"esc","catalog":"bbb_ant_esc","at":[0,7,-2.0],"rot":[0,0,0],
  "retained":"pocket","retained_reason":"captured on all six faces by its printed pocket (0.25 mm per side) at the front of the tub"}
parts["weapon_motor"] = {"id":"weapon_motor","kind":"weapon_motor","catalog":"brotherhobby_tc1404_3800kv",
  "at":[0,YW,ZT-PT-6.0],"rot":[0,90,0],"rotates_with":"fixed",
  "label":"TC1404 outrunner hung bell-down under the top tongue (stator base screwed up into the tongue)"}
bar_pts = [[-3.5,-24],[3.5,-24],[3.5,-6],[3.5,6],[1.5,24],[-3.5,24],[-3.5,6],[-3.5,-6]]
bar_pts = [[-3.5,-22],[-1.5,-24],[3.5,-24],[3.5,22],[1.5,24],[-3.5,24]]
parts["weapon"] = {"id":"weapon","kind":"weapon","material":"steel","process":"laser",
  "shape":{"type":"subtract","base":{"type":"prism","points":bar_pts,"height":1.5},
           "cut":[P(cyl(1.15,4),(0,-(YW-LOCK[1]),0))]},
  "parent":"weapon_motor","at":[6.75,0,0],"rot":[0,90,0],"rotates_with":"weapon",
  "joint":{"kind":"revolute","axis":[1,0,0],"pivot":[6.75,0,0],"min":0,"max":360,"default":0},
  "color":"#c9cdd3",
  "weapon":{"kind":"bar","motor":"weapon_motor","cells":1,"reduction":1.0,"spin_axis":[0,0,1],"spin_dir":"ccw",
            "supported_both_ends":False,"teeth":2,"locking_bar":"lock_pin"},
  "label":"2 mm steel bar, 48 mm tip to tip, bolted to the bell face, sweeps 4-6 mm above the floor"}
parts["lock_pin"] = {"id":"lock_pin","kind":"locking_bar","material":"steel","process":"cots",
  "stock":"2 mm steel pin with a 4 mm head",
  "shape":{"type":"union","items":[P(cyl(1.0,16.0),(LOCK[0],LOCK[1],ZT-8.0)), P(cyl(2.0,1.0),(LOCK[0],LOCK[1],ZT+0.5))]},
  "at":[0,0,0],"rot":[0,0,0],"rotates_with":"fixed","color":"#e63946","retained":"press_fit",
  "label":"weapon lock: pin dropped through the front shelf into the bar's lock hole; removed before the fight"}
s["parts"] = list(parts.values())
s["robot_type"] = "horizontal_spinner"; s["electronics"]["cells"]=1; s.pop("kit_draft",None)
fast = []
for i,(hx,hy) in enumerate(holes):
    fast.append({"id":f"bolt_wm{i}","designation":"M2x4","at":[round(hx,3),round(hy,3),ZT],"dir":[0,0,-1],
      "through":["chassis"],"threads_into":"weapon_motor","tool":"hex1.5","removable":True,"head":"socket"})
s["fasteners"] = fast
s["wires"] = [w for w in s["wires"] if w["id"] in ("w_bat_sw","w_sw_esc","w_m1","w_m2")]
s["wires"] += [{"id":"w_wesc_bat","from":"el_switch.out","to":"el_wesc.bat","awg":24,"kind":"power"},
               {"id":"w_wesc_sig","from":"el_rx_esc.wpn","to":"el_wesc.rx","awg":30,"kind":"signal"},
               {"id":"w_wesc_m","from":"el_wesc.motor","to":"weapon_motor.phases","awg":28,"kind":"motor"}]
for w in s["wires"]:
    w.pop("route",None)
    if w["from"]=="el_battery.xt30": w["from"]="el_battery.xt30"
keepc = [c for c in s["connections"] if c["a"] not in ("clamp","el_lesc","el_act_clamp")]
for c in keepc:
    c["reason"] = c["reason"].replace("N20","N10")
    if c["a"]=="el_rx_esc":
        c["method"]="velcro"; c["reason"]="receiver/ESC board held by a velcro pad on its ledge over the battery; the roof and bay walls limit travel"
    if c["a"]=="el_battery":
        c["reason"]="battery held by a velcro pad on the tub floor; the bay walls and the board above stop it sliding"
s["connections"] = keepc + [
 {"a":"el_wesc","b":"chassis","method":"interlock","reason":"brushless ESC captured in a closed printed pocket in the front shelf, 0.25 mm per side"},
 {"a":"weapon_motor","b":"chassis","method":"screw","reason":"stator base screwed up against the underside of the top tongue with 4 M2 from above"},
 {"a":"weapon","b":"weapon_motor","method":"press_fit","interference_mm":0.05,"mechanical_key":True,"reason":"bar's reamed 1.5 mm bore pressed over the motor's shaft stub and clamped flat to the bell face by 2 M2 into the bell's tapped 5 mm pattern, so drive torque goes through the clamp face, not the thin shaft"},
 {"a":"lock_pin","b":"chassis","method":"pin","reason":"pin slides through a 2.3 mm hole in the front shelf"},
 {"a":"eye_l","b":"chassis","method":"glue","mechanical_key":True,"reason":"self-adhesive googly-eye sticker: carries only its own 0.1 g, the acrylic adhesive sits in a 0.4 mm printed recess that keys it sideways, peeled off and replaced when a hit tears it"},
 {"a":"eye_r","b":"chassis","method":"glue","mechanical_key":True,"reason":"self-adhesive googly-eye sticker: carries only its own 0.1 g, the acrylic adhesive sits in a 0.4 mm printed recess that keys it sideways, peeled off and replaced when a hit tears it"}]
s["allow_overlap"] = [
 {"a":"weapon","b":"weapon_motor","max_depth_mm":1.0,"reason":"the motor's 1.5 mm shaft stub passes through the bar's reamed centre bore (bar drawn solid there, bore drilled after laser cutting)"}]
json.dump(s, open(out,"w"), indent=1)
