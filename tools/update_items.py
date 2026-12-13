"""Nightly: find new WoW Forever items on Wowhead and add them to items.json.
Checks the IDs just above the newest known item, plus any IDs given on the command line."""
import json,os,re,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from parse import parse
import sets as _sets
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P=os.path.join(ROOT,"items.json");items=json.load(open(P))
FS={"head","neck","shoulder","back","chest","wrist","hands","waist","legs","feet","finger","trinket","ranged"}
SCAN=int(os.environ.get("SCAN","1500"))
top=max(int(k) for k in items if int(k)<400000)
ids=[str(i) for i in range(top+1,top+1+SCAN)]+[a for a in sys.argv[1:] if a.isdigit()]
def get(i):
  try:
    req=urllib.request.Request(f"https://nether.wowhead.com/forever/tooltip/item/{i}",headers={"User-Agent":"gear-tracker-updater"})
    d=json.load(urllib.request.urlopen(req,timeout=20))
    return i,(d if "tooltip" in d else None)
  except Exception: return i,None
SP=os.path.join(ROOT,"sets.json");sets=json.load(open(SP)) if os.path.exists(SP) else {"s":{},"i":{}}
added=[]
with ThreadPoolExecutor(4) as ex:
  for i,d in ex.map(get,[i for i in ids if i not in items]):
    if not d: continue
    it=parse(d);sl,t=it["slot"],it["type"]
    if sl in FS: slot,sub=sl,t
    elif sl=="onehand": slot,sub="1h",t
    elif sl=="twohand": slot,sub="2h",t
    elif sl=="mainhand": slot,sub="mh",t
    elif sl=="offhand": slot="held" if t=="" else ("shield" if t=="Shield" else "oh");sub=t
    else: continue
    if it["name"].startswith("Monster -") or it["ilvl"]<=1: continue
    m=re.search(r"Requires Level (\d+)",it["txt"])
    items[i]=[it["name"],it["icon"],it["q"] or 1,it["ilvl"],int(m.group(1)) if m else 1,slot,sub,it["classes"],it.get("fac","")]
    added.append(f"{i} {it['name']}")
    r=_sets.parse(d["tooltip"])
    if r:
      sets["i"][i]=r[0]
      if r[1]["b"]:sets["s"].setdefault(r[0],r[1])
json.dump(items,open(P,"w"),separators=(",",":"))
json.dump(sets,open(SP,"w"),separators=(",",":"),ensure_ascii=False)
print(f"checked {len(ids)} IDs above {top}; added {len(added)}");print("\n".join(added))
