"""social_distance.py — Social distancing violation detector."""
import cv2, numpy as np
from itertools import combinations

def check_social_distance(frame_rgb:np.ndarray,boxes:list,min_dist:int=80)->tuple:
    out=frame_rgb.copy(); centres=[]; violations=0
    for box in boxes:
        x1,y1,x2,y2=map(int,box.xyxy[0])
        centres.append(((x1+x2)//2,(y1+y2)//2))
    for (i,c1),(j,c2) in combinations(enumerate(centres),2):
        d=float(np.hypot(c1[0]-c2[0],c1[1]-c2[1]))
        if d<min_dist:
            violations+=1
            cv2.line(out,c1,c2,(255,50,50),2,cv2.LINE_AA)
            cv2.circle(out,c1,5,(255,50,50),-1)
            cv2.circle(out,c2,5,(255,50,50),-1)
            mx,my=(c1[0]+c2[0])//2,(c1[1]+c2[1])//2
            cv2.putText(out,f"{int(d)}px",(mx+3,my-3),
                        cv2.FONT_HERSHEY_SIMPLEX,0.40,(255,200,50),1,cv2.LINE_AA)
    return out,violations,centres
