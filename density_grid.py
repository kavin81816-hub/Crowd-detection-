"""
density_grid.py — Crowd Density Grid Overlay
Divides frame into a grid and colours each cell by local person density.
New feature: gives judges a spatial intelligence visual they won't forget.
"""
import cv2, numpy as np

_COLS=8; _ROWS=6

def draw_density_grid(frame_rgb:np.ndarray, boxes:list,
                      danger_per_cell:int=3) -> np.ndarray:
    """
    Draws a semi-transparent grid where each cell is coloured:
      green  → safe density
      yellow → moderate density
      red    → dangerous density
    Also draws a count number in each occupied cell.
    """
    out=frame_rgb.copy(); h,w=out.shape[:2]
    cw=max(w//_COLS, 1); ch=max(h//_ROWS, 1)   # guard: min 1px per cell
    grid=np.zeros((_ROWS,_COLS),dtype=int)

    for box in boxes:
        x1,y1,x2,y2=map(int,box.xyxy[0])
        cx,cy=(x1+x2)//2,(y1+y2)//2
        col=min(cx//cw,_COLS-1); row=min(cy//ch,_ROWS-1)
        grid[row,col]+=1

    overlay=out.copy()
    for r in range(_ROWS):
        for c in range(_COLS):
            cnt=grid[r,c]
            if cnt==0: continue
            x1c=c*cw; y1c=r*ch; x2c=x1c+cw; y2c=y1c+ch
            ratio=min(cnt/max(danger_per_cell,1),1.0)
            # Green → Yellow → Red gradient
            gr =int(255*(1-ratio)); rd=int(255*ratio)
            color=(rd,gr,0)
            cv2.rectangle(overlay,(x1c,y1c),(x2c,y2c),color,-1)
    # Blend at 35% opacity
    cv2.addWeighted(overlay,0.35,out,0.65,0,out)

    # Draw grid lines + counts
    for r in range(_ROWS):
        for c in range(_COLS):
            x1c=c*cw; y1c=r*ch; x2c=x1c+cw; y2c=y1c+ch
            cv2.rectangle(out,(x1c,y1c),(x2c-1,y2c-1),(60,60,60),1)
            cnt=grid[r,c]
            if cnt>0:
                tx=x1c+cw//2-6; ty=y1c+ch//2+5
                cv2.putText(out,str(cnt),(tx,ty),
                            cv2.FONT_HERSHEY_SIMPLEX,0.55,(255,255,255),2,cv2.LINE_AA)
    return out
