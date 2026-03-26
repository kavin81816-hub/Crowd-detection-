"""surge.py — Crowd surge detector. Fixed: trend on short history, zero-div."""
import time, collections
_H:collections.deque=collections.deque(maxlen=120)

def update(count:int)->tuple:
    _H.append((time.time(),count))
    if len(_H)<20: return False,0.0,""
    h=list(_H)
    recent=sum(c for _,c in h[-4:])/4
    base=sum(c for _,c in h[-22:-18])/4
    if base<2: return False,0.0,""
    pct=(recent-base)/base*100
    if pct>=40:
        elapsed=int(h[-1][0]-h[-22][0])
        return True,pct,(f"Crowd grew {pct:.0f}% in ~{elapsed}s "
                         f"({base:.0f} → {recent:.0f} people)")
    return False,0.0,""

def trend(window:int=30)->str:
    h=list(_H)
    n=len(h)
    if n<8: return "Collecting data…"
    k=min(4,n//4)
    first=sum(c for _,c in h[:k])/k
    last =sum(c for _,c in h[-k:])/k
    d=last-first
    if d>3:  return f"▲  Rising    (+{d:.0f} people)"
    if d<-3: return f"▼  Falling   ({d:.0f} people)"
    return  "→  Stable    (no significant change)"

def reset_surge(): _H.clear()
