"""Hourly: find new WoW Forever items on Wowhead, spot hotfixes to known items,
and keep news.json (the "What's new" list) up to date.

- New items: checks the IDs just above the newest known item, one window of the
  gaps below it, plus any IDs given on the command line. Each one found is added to
  items.json, tips.json and sets.json; endgame ones also get a "new" entry in news.json.
- Hotfixes: re-reads the tooltips of the items in tips.json, a third of them per
  run (so each item is checked every few hours). A change in name, item level,
  stats or effects gets a "fix" entry listing the old and new lines, and fixes.json
  keeps each item's tooltip from before its first hotfix, for comparing.
  Raid items (raid.json) are checked on every run.
- When anything changed, bumps the build number so open pages reload."""
import json,os,re,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from parse import parse
from tipconv import conv
import sets as _sets
ROOT=os.path.dirname(os.path.abspath(__file__)).rsplit(os.sep,1)[0]
J=lambda n:os.path.join(ROOT,n)
def load(n,d):
  try:return json.load(open(J(n)))
  except FileNotFoundError:return d
items=load("items.json",{});tips=load("tips.json",{});sets=load("sets.json",{"s":{},"i":{}})
news=load("news.json",{"items":[]});fixes=load("fixes.json",{})
FS={"head","neck","shoulder","back","chest","wrist","hands","waist","legs","feet","finger","trinket","ranged"}
SLOTNAME={"1h":"One-hand","2h":"Two-hand","mh":"Main hand","oh":"Off hand","held":"Held in off-hand","shield":"Shield"}
SCAN=int(os.environ.get("SCAN","600"));PARTS=int(os.environ.get("PARTS","3"));KEEP=30
NOW=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime());STAMP=int(time.time())

def get(i):
  try:
    # the query string skips Wowhead's CDN cache, which can hold a tooltip for 12 hours
    req=urllib.request.Request(f"https://nether.wowhead.com/forever/tooltip/item/{i}?t={STAMP}",headers={"User-Agent":"gear-tracker-updater"})
    d=json.load(urllib.request.urlopen(req,timeout=20))
    return i,(d if "tooltip" in d else None)
  except Exception:return i,None
def fetch(ids):
  with ThreadPoolExecutor(4) as ex:return list(ex.map(get,ids))

def row(d):
  """items.json row for a Wowhead tooltip, or None if it isn't wearable gear."""
  it=parse(d);sl,t=it["slot"],it["type"]
  if sl in FS:slot,sub=sl,t
  elif sl=="onehand":slot,sub="1h",t
  elif sl=="twohand":slot,sub="2h",t
  elif sl=="mainhand":slot,sub="mh",t
  elif sl=="offhand":slot="held" if t=="" else ("shield" if t=="Shield" else "oh");sub=t
  else:return None
  if it["name"].startswith("Monster -") or it["ilvl"]<=1:return None
  m=re.search(r"Requires Level (\d+)",it["txt"])
  return [it["name"],it["icon"],it["q"] or 1,it["ilvl"],int(m.group(1)) if m else 1,slot,sub,it["classes"],it.get("fac","")]
def tip(d):return {"n":d["name"],"q":d.get("quality"),"l":conv(d["tooltip"])}
def addset(i,d):
  r=_sets.parse(d["tooltip"])
  if r:
    sets["i"][i]=r[0]
    if r[1]["b"]:sets["s"].setdefault(r[0],r[1])
def entry(k,i,r,**x):
  sl=r[5] if r else ""
  e={"at":NOW,"k":k,"id":i,"n":r[0] if r else "","ic":r[1] if r else "","q":r[2] if r else 1,"il":r[3] if r else 0,
     "sl":SLOTNAME.get(sl,sl.capitalize()),"ty":r[6] if r else ""}
  e.update(x);return e
# Lines that count for a hotfix: stats, effects, item level, armor, weapon damage and
# set bonuses. Left out: "Dropped by", durability and the set's piece list.
def key(lines):return [(a,b) for a,b,c in lines if (c in ("","2") or (c=="0" and re.match(r"\(\d\) Set",a))) and not a.startswith(("Durability","Sell Price"))]

changed=False;fresh=[]
# 1. New items
top=max((int(k) for k in items if int(k)<400000),default=0)
# Forever's item IDs are scattered, so also sweep one window of the gaps below the top each run
# (the whole range from 270000 is covered about every day and a half).
LOW=270000;win=max(1,-(-(top-LOW)//SCAN));w=LOW+(int(time.time()//3600)%win)*SCAN
ids=[str(i) for i in range(top+1,top+1+SCAN)]+[str(i) for i in range(w,min(w+SCAN,top))]+[a for a in sys.argv[1:] if a.isdigit()]
# Only endgame items make the news (required level 50+ or item level 55+). Copies of
# existing items under the same name, and leveling gear, are added quietly.
names={v[0] for v in items.values()}
for i,d in fetch([i for i in ids if i not in items]):
  if not d:continue
  r=row(d)
  if not r:continue
  items[i]=r;tips[i]=tip(d);addset(i,d);changed=True
  if (r[4]>=50 or r[3]>=55) and r[0] not in names:fresh.append(entry("new",i,r))
# 2. Hotfixes to known items: every raid item each run, the rest one slice per run
raid=load("raid.json",{"raids":[]})
RAID={i for r in raid["raids"] for b in r["bosses"] for i in b["ids"]}|{i for r in raid["raids"] for b in r["bosses"] for t in b["tok"] for l in t["cls"].values() for i in l}
known=sorted(tips,key=int);part=int(time.time()//3600)%PARTS
nfix=0
check=sorted(set(known[part::PARTS])|(RAID&set(tips)),key=int)
for i,d in fetch(check):
  if not d:continue
  old=tips[i];new=tip(d)
  if new==old:continue
  a,b=key(old["l"]),key(new["l"])
  if a!=b or old.get("n")!=new["n"]:
    gone=[x[0]+(" "+x[1] if x[1] else "") for x in a if x not in b]
    came=[x[0]+(" "+x[1] if x[1] else "") for x in b if x not in a]
    if old.get("n")!=new["n"]:gone.insert(0,"Name: "+str(old.get("n")));came.insert(0,"Name: "+new["n"])
    r=row(d) or items.get(i)
    if i in items and row(d):items[i]=row(d)
    fresh.append(entry("fix",i,r,old=gone,new=came));nfix+=1
    # keep the version from before the first hotfix we saw, so "Before" stays the original
    base=fixes.get(i,{}).get("prev",old["l"]);kb=key(base)
    fixes[i]={"at":NOW,"first":fixes.get(i,{}).get("first",NOW),"prev":base,
      "old":[x[0]+(" "+x[1] if x[1] else "") for x in kb if x not in b],
      "new":[x[0]+(" "+x[1] if x[1] else "") for x in b if x not in kb]}
  tips[i]=new;addset(i,d);changed=True
# 3. Save
if changed:
  fresh.sort(key=lambda e:(e["k"]!="fix",-int(e["id"])))  # hotfixes first, then the newest IDs
  news["items"]=(fresh+news["items"])[:KEEP]
  if fresh:news["at"]=NOW
  json.dump(items,open(J("items.json"),"w"),separators=(",",":"))
  json.dump(tips,open(J("tips.json"),"w"),separators=(",",":"))
  json.dump(sets,open(J("sets.json"),"w"),separators=(",",":"),ensure_ascii=False)
  json.dump(news,open(J("news.json"),"w"),separators=(",",":"),ensure_ascii=False)
  json.dump(fixes,open(J("fixes.json"),"w"),separators=(",",":"),ensure_ascii=False)
  # Bump the build number so open pages and cached files refresh
  vp=J("version.json");ov=json.load(open(vp))["v"];nv=time.strftime("%Y%m%d%H%M",time.gmtime())
  if nv>ov:
    json.dump({"v":nv},open(vp,"w"))
    ip=J("index.html");h=open(ip).read();open(ip,"w").write(h.replace(ov,nv))
print(f"checked {len(ids)} new IDs (above {top}, plus {w}-{w+SCAN}) and {len(check)} known items (part {part+1}/{PARTS}); "
      f"{sum(e['k']=='new' for e in fresh)} new, {nfix} hotfixed")
for e in fresh:print(e["k"],e["id"],e["n"],e.get("old",""),e.get("new",""))
