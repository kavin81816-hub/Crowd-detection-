"""
entry_exit.py — Virtual Tripwire Entry/Exit Counter
Fixed: stale ID pruned after 3 missed frames (not 1) to prevent false counts.
"""
import cv2, numpy as np, time
_py:dict[int,float]={}   # tid → last cy
_pt:dict[int,float]={}   # tid → last seen timestamp
_entries=0; _exits=0
_GRACE=2.0  # seconds before pruning

def update(frame_rgb:np.ndarray,boxes:list,track_ids:list,
           line_y:int=None,draw:bool=True)->tuple:
    global _py,_pt,_entries,_exits
    out=frame_rgb.copy(); h,w=out.shape[:2]
    if line_y is None: line_y=h//2
    now=time.time(); en=0; ex=0
    active=set()
    for box,tid in zip(boxes,track_ids):
        if tid is None: continue
        x1,y1,x2,y2=map(int,box.xyxy[0])
        cy=(y1+y2)/2.0; active.add(tid); _pt[tid]=now
        if tid in _py:
            prev=_py[tid]
            if prev<line_y<=cy:
                en+=1; _entries+=1
                if draw:
                    cv2.circle(out,((x1+x2)//2,int(cy)),14,(0,255,100),-1)
                    cv2.putText(out,"IN",((x1+x2)//2-10,int(cy)+5),
                                cv2.FONT_HERSHEY_SIMPLEX,0.55,(255,255,255),2,cv2.LINE_AA)
            elif prev>line_y>=cy:
                ex+=1; _exits+=1
                if draw:
                    cv2.circle(out,((x1+x2)//2,int(cy)),14,(255,80,80),-1)
                    cv2.putText(out,"OUT",((x1+x2)//2-14,int(cy)+5),
                                cv2.FONT_HERSHEY_SIMPLEX,0.55,(255,255,255),2,cv2.LINE_AA)
        _py[tid]=cy
    # Grace-period pruning (fix: was 1 frame, now 2 seconds)
    for tid in [k for k,ts in _pt.items() if now-ts>_GRACE]:
        _py.pop(tid,None); _pt.pop(tid,None)
    if draw:
        cv2.line(out,(0,line_y),(w,line_y),(0,220,255),2)
        cv2.putText(out,f"IN:{_entries}  OUT:{_exits}",
                    (8,line_y-8),cv2.FONT_HERSHEY_SIMPLEX,0.60,(0,220,255),2,cv2.LINE_AA)
    return out,en,ex,_entries,_exits

def net_occupancy()->int: return max(0,_entries-_exits)

def reset_counter():
    global _py,_pt,_entries,_exits
    _py.clear(); _pt.clear(); _entries=0; _exits=0
