"""panic.py — Panic & Stampede detection. Fixed: removed unused `now` variable."""
import numpy as np, collections
_sh:collections.deque=collections.deque(maxlen=30)
_ah:collections.deque=collections.deque(maxlen=30)

def update(count:int,speed:float,danger:int,angles:list=None)->tuple:
    _sh.append(speed)
    if angles and len(angles)>5:
        r=np.radians(angles)
        _ah.append(1.0-float(np.sqrt(np.mean(np.cos(r))**2+np.mean(np.sin(r))**2)))
    s30=float(np.mean(_sh)) if _sh else 0.0
    a30=float(np.mean(_ah)) if _ah else 0.0
    density=min(count/max(danger,1),1.0)
    spd_sc =min(s30/12.0,1.0)
    score  =(density*0.35+spd_sc*0.40+a30*0.25)*100
    if score>=75: return True,round(score,1),"STAMPEDE","🚨 STAMPEDE RISK — Evacuate immediately!"
    if score>=50: return True,round(score,1),"PANIC","⚠️ PANIC DETECTED — Deploy security now!"
    if score>=30: return False,round(score,1),"AGITATED","⚡ Crowd agitation rising — Monitor closely."
    return False,round(score,1),"CALM",""

def reset_panic(): _sh.clear(); _ah.clear()
