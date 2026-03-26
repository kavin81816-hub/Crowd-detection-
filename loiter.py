"""loiter.py — Loitering / dwell-time tracker. Fixed: empty track_ids guard."""
import cv2, time, numpy as np
_first:dict[int,float]={}; _last:dict[int,float]={}

def update_dwell(frame_rgb:np.ndarray,boxes:list,track_ids:list,
                 threshold:float=30.0,draw:bool=True)->tuple:
    global _first,_last
    now=time.time(); out=frame_rgb.copy(); loiterers=[]; dmap={}
    if not track_ids: return out,loiterers,dmap
    pairs=[(b,t) for b,t in zip(boxes,track_ids) if t is not None]
    for box,tid in pairs:
        x1,y1,x2,y2=map(int,box.xyxy[0])
        _first.setdefault(tid,now); _last[tid]=now
        dwell=now-_first[tid]; dmap[tid]=dwell
        if dwell>=threshold:
            loiterers.append(tid)
            if draw:
                cv2.rectangle(out,(x1,y1),(x2,y2),(255,140,0),3)
                cv2.putText(out,f"LOITER {dwell:.0f}s",(x1,y1-8),
                            cv2.FONT_HERSHEY_SIMPLEX,0.52,(255,140,0),2,cv2.LINE_AA)
        elif draw and dwell>8:
            cv2.putText(out,f"{dwell:.0f}s",(x1,y2+14),
                        cv2.FONT_HERSHEY_SIMPLEX,0.38,(180,180,180),1,cv2.LINE_AA)
    # Prune IDs not seen for 8 seconds (not just 1 missed frame — bug fix)
    for tid in [k for k,ts in _last.items() if now-ts>8]:
        _first.pop(tid,None); _last.pop(tid,None)
    return out,loiterers,dmap

def avg_dwell(dmap:dict)->float:
    return sum(dmap.values())/len(dmap) if dmap else 0.0

def reset_loiter():
    _first.clear(); _last.clear()
