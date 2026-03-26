"""flow.py — Optical Flow crowd movement analysis. Fixed: buffer clear on reset."""
import cv2, numpy as np, collections

_prev_gray=None; _buf=collections.deque(maxlen=10); _THRESH=1.6; _STEP=38

def compute_flow(frame_rgb:np.ndarray)->tuple:
    global _prev_gray,_buf
    gray=cv2.cvtColor(frame_rgb,cv2.COLOR_RGB2GRAY)
    out=frame_rgb.copy()
    if _prev_gray is None or _prev_gray.shape!=gray.shape:
        _prev_gray=gray; return out,0.0,0.0
    flow=cv2.calcOpticalFlowFarneback(
        _prev_gray,gray,None,0.5,3,13,3,5,1.1,0)
    _prev_gray=gray
    mag,ang=cv2.cartToPolar(flow[...,0],flow[...,1])
    motion=mag>_THRESH
    raw=float(np.mean(mag[motion])) if motion.any() else 0.0
    _buf.append(raw)
    smooth=float(np.mean(_buf))
    dom=0.0
    if motion.any():
        ax=float(np.mean(np.cos(ang[motion])))
        ay=float(np.mean(np.sin(ang[motion])))
        dom=float(np.degrees(np.arctan2(ay,ax)))
    h,w=frame_rgb.shape[:2]
    for y in range(_STEP//2,h,_STEP):
        for x in range(_STEP//2,w,_STEP):
            fx,fy=flow[y,x,0],flow[y,x,1]
            spd=float(np.sqrt(fx*fx+fy*fy))
            if spd<_THRESH: continue
            sc=min(spd*3.0,26.0)
            ex,ey=int(x+fx/spd*sc),int(y+fy/spd*sc)
            t=min(spd/10.0,1.0)
            cv2.arrowedLine(out,(x,y),(ex,ey),
                            (int(255*t),int(255*(1-t)),int(180*(1-t))),
                            1,tipLength=0.38,line_type=cv2.LINE_AA)
    return out,smooth,dom

def speed_label(v:float)->str:
    if v<0.5:  return "Stationary"
    if v<2.0:  return "Walking Slowly"
    if v<4.5:  return "Walking Fast"
    if v<8.0:  return "Jogging / Rushing"
    return "RUNNING — Possible Panic"

def reset_flow():
    global _prev_gray; _prev_gray=None; _buf.clear()
