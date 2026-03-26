"""heatmap.py — Persistent density heatmap with decay."""
import cv2, numpy as np
_accum=None; _shape=None; _DECAY=0.91; _R=45

def generate_heatmap(frame:np.ndarray, boxes:list, alpha:float=0.52)->np.ndarray:
    global _accum,_shape
    h,w=frame.shape[:2]
    if _accum is None or _shape!=(h,w):
        _accum=np.zeros((h,w),dtype=np.float32); _shape=(h,w)
    _accum*=_DECAY
    for box in boxes:
        x1,y1,x2,y2=map(int,box.xyxy[0])
        cv2.circle(_accum,((x1+x2)//2,(y1+y2)//2),_R,1.0,-1)
    blurred=cv2.GaussianBlur(_accum,(99,99),0)
    peak=blurred.max()
    if peak<1e-6: return frame
    norm=(blurred/peak*255).astype(np.uint8)
    col=cv2.applyColorMap(norm,cv2.COLORMAP_JET)
    mask=(norm>18).astype(np.uint8)
    col=cv2.bitwise_and(col,col,mask=mask)
    return cv2.addWeighted(frame,1-alpha,col,alpha,0)

def reset_heatmap():
    global _accum
    if _accum is not None: _accum[:]=0.0
