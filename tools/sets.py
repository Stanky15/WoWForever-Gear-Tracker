"""Build sets.json from Wowhead tooltips: {"s":{setId:{"n":name,"c":pieces,"b":[[count,text],...]}},"i":{itemId:setId}}"""
import json,re,glob,os,sys,html
def parse(tt):
  m=re.search(r'item-set=(-?\d+)[^>]*>([^<]+)</a>\s*\(0/(\d+)\)',tt)
  if not m:return None
  sid,name,cnt=m.group(1),html.unescape(m.group(2)),int(m.group(3))
  b=[]
  for n,t in re.findall(r'\((\d+)\) Set\s*:\s*(.*?)</span>',tt):
    t=html.unescape(re.sub(r'<[^>]+>','',t)).strip()
    b.append([int(n),re.sub(r'\s+',' ',t)])
  alts=set()
  for g in re.findall(r'<!--si([\d:]+)-->',tt): alts.update(g.split(':'))
  return sid,{"n":name,"c":cnt,"b":b},alts
def build(ttdir='/tmp/tt',old=None):
  S=(old or {}).get('s',{});I=(old or {}).get('i',{})
  for f in glob.glob(ttdir+'/*.json'):
    try:j=json.load(open(f))
    except Exception:continue
    tt=j.get('tooltip') or ''
    r=parse(tt)
    if not r:continue
    sid,s,alts=r
    if s['b']:S[sid]=s
    I[os.path.basename(f)[:-5]]=sid
  return {"s":S,"i":I}
if __name__=="__main__":
  out=sys.argv[1] if len(sys.argv)>1 else '/mnt/project-files/gear-tracker/sets.json'
  old=json.load(open(out)) if os.path.exists(out) else None
  d=build(old=old)
  json.dump(d,open(out,'w'),separators=(',',':'),ensure_ascii=False)
  print(len(d['s']),"sets",len(d['i']),"items")
