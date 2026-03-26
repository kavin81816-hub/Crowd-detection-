"""alarm.py — Cross-platform audio alarm + annotated snapshot saver."""
import os, cv2, time, platform, threading

def _beep_win():
    try:
        import winsound
        for f in (2500,2800,3100): winsound.Beep(f,180)
    except Exception: pass

def _beep_mac():
    os.system("afplay /System/Library/Sounds/Sosumi.aiff 2>/dev/null")

def _beep_linux():
    ret = os.system("paplay /usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga 2>/dev/null")
    if ret != 0: print("\a\a", flush=True)

def trigger_alarm(threshold:int, count:int, enabled:bool):
    if not enabled or count < threshold: return
    fn = {"Windows":_beep_win,"Darwin":_beep_mac}.get(platform.system(),_beep_linux)
    threading.Thread(target=fn, daemon=True).start()

def save_violation_snapshot(frame_rgb, count:int, risk:str="DANGEROUS") -> str:
    os.makedirs("snapshots", exist_ok=True)
    ts   = time.strftime("%Y%m%d-%H%M%S")
    path = f"snapshots/{risk}_{count}pax_{ts}.jpg"
    bgr  = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
    h,w  = bgr.shape[:2]
    ov   = bgr.copy()
    col  = (0,0,180) if risk=="DANGEROUS" else (0,120,220)
    cv2.rectangle(ov,(0,0),(w,50),col,-1)
    cv2.addWeighted(ov,0.75,bgr,0.25,0,bgr)
    lbl  = f"[{risk}]  {count} people  |  {time.strftime('%Y-%m-%d %H:%M:%S')}"
    cv2.putText(bgr,lbl,(10,34),cv2.FONT_HERSHEY_SIMPLEX,0.72,(255,255,255),2,cv2.LINE_AA)
    cv2.imwrite(path,bgr)
    return path
