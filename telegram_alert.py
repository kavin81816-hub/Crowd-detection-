"""telegram_alert.py — Telegram Bot photo + text alerts."""
import io, cv2, requests
from datetime import datetime

_BASE = "https://api.telegram.org/bot{token}/{method}"

def _post(token,method,**kw):
    try:
        r=requests.post(_BASE.format(token=token,method=method),timeout=15,**kw)
        return r.json()
    except Exception as e:
        return {"ok":False,"error":str(e)}

def get_chat_id(token:str):
    try:
        r=requests.get(_BASE.format(token=token,method="getUpdates"),timeout=10)
        d=r.json()
        if d.get("ok") and d["result"]:
            for u in reversed(d["result"]):
                m=u.get("message") or u.get("channel_post")
                if m and "chat" in m: return m["chat"]["id"]
    except Exception: pass
    return None

def send_text_alert(token,chat_id,count,risk,location="Camera"):
    now=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    icon="🚨" if risk=="DANGEROUS" else ("⚡" if risk in("SURGE","PANIC") else "⚠️")
    action="🔴 Immediate action required!" if risk in("DANGEROUS","SURGE","PANIC","STAMPEDE") else "🟡 Monitor closely."
    txt=(f"{icon} <b>CROWD ALERT — {risk}</b>\n\n"
         f"📍 <b>Location:</b> {location}\n"
         f"👥 <b>Count:</b> {count} people\n"
         f"🕒 <b>Time:</b> {now}\n\n{action}")
    r=_post(token,"sendMessage",json={"chat_id":chat_id,"text":txt,"parse_mode":"HTML"})
    return (True,"✅ Text alert sent!") if r.get("ok") else (False,f"❌ {r.get('description',r.get('error','Unknown'))}")

def send_photo_alert(token,chat_id,frame_rgb,count,risk,location="Camera"):
    if frame_rgb is None: return False,"❌ No frame."
    now=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    icon="🚨" if risk in("DANGEROUS","STAMPEDE") else "⚠️"
    cap=f"{icon} <b>{risk} ALERT</b>\n📍 {location}\n👥 {count} people\n🕒 {now}"
    try:
        bgr=cv2.cvtColor(frame_rgb,cv2.COLOR_RGB2BGR)
        h,w=bgr.shape[:2]
        if w>1000: bgr=cv2.resize(bgr,(1000,int(h*1000/w)))
        ok_enc,buf=cv2.imencode(".jpg",bgr,[cv2.IMWRITE_JPEG_QUALITY,85])
        if not ok_enc: return False,"❌ JPEG encode failed."
        img=buf.tobytes()
        r=_post(token,"sendPhoto",
                data={"chat_id":str(chat_id),"caption":cap,"parse_mode":"HTML"},
                files={"photo":("alert.jpg",io.BytesIO(img),"image/jpeg")})
        if r.get("ok"): return True,f"✅ Photo sent! ({len(img)//1024}KB)"
        return False,f"❌ {r.get('description',r.get('error','Unknown'))}"
    except Exception as e:
        return False,f"❌ {e}"
