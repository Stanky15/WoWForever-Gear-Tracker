import json,re,os,html
SLOTMAP={"Head":"head","Neck":"neck","Shoulder":"shoulder","Back":"back","Chest":"chest","Robe":"chest","Wrist":"wrist","Hands":"hands","Waist":"waist","Legs":"legs","Feet":"feet","Finger":"finger","Trinket":"trinket","One-Hand":"onehand","Main Hand":"mainhand","Two-Hand":"twohand","Held In Off-hand":"offhand","Off Hand":"offhand","Relic":"ranged","Thrown":"ranged","Ranged":"ranged","Wand":"ranged"}
def parse(d):
  t=d['tooltip']
  r={"name":d['name'],"q":d.get('quality'),"icon":d.get('icon')}
  m=re.search(r'<!--ilvl-->(\d+)',t); r['ilvl']=int(m.group(1)) if m else 0
  m=re.search(r'<table width="100%"><tr><td>([^<]+)</td><th>(.*?)</th>',t)
  if m:
    r['slotraw']=m.group(1); r['type']=re.sub('<[^>]+>','',m.group(2)).strip()
  else: r['slotraw']='';r['type']=''
  r['slot']=SLOTMAP.get(r['slotraw'])
  if not r['slot']:
    tx=html.unescape(re.sub(r'<[^>]+>',' ',t))
    m=re.search(r'Item Level \d+.*?\b(Held In Off-hand|Main Hand|One-Hand|Two-Hand|Off Hand|Head|Neck|Shoulder|Back|Chest|Robe|Wrist|Hands|Waist|Legs|Feet|Finger|Trinket|Ranged)\b',re.sub(r'\s+',' ',tx))
    if m: r['slotraw']=m.group(1); r['slot']=SLOTMAP.get(m.group(1))
  txt=html.unescape(re.sub(r'<[^>]+>',' ',t)); txt=re.sub(r'\s+',' ',txt); full=txt; txt=re.split(r'\(\d/\d\)',txt)[0]
  s={}
  for k in ["Stamina","Intellect","Spirit","Strength","Agility"]:
    m=re.search(r'\+(\d+) '+k,txt); s[k[:3].lower()]=int(m.group(1)) if m else 0
  heal=sp=sh=0
  for m in re.finditer(r'Increases healing done by up to (\d+) and damage done by up to (\d+)',txt): heal+=int(m.group(1)); sp+=int(m.group(2))
  for m in re.finditer(r'Increases damage and healing done by magical spells and effects by up to (\d+)',txt): heal+=int(m.group(1)); sp+=int(m.group(1))
  for m in re.finditer(r'Increases healing done by (?:magical )?spells and effects by up to (\d+)',txt): heal+=int(m.group(1))
  for m in re.finditer(r'Increases damage done by Shadow spells and effects by up to (\d+)',txt): sh+=int(m.group(1))
  for m in re.finditer(r'Increases shadow spell and effect damage by up to (\d+)',txt): sh+=int(m.group(1))
  s.update(heal=heal,sp=sp,shadow=sh)
  m=re.search(r'Restores (\d+) mana (?:per|every) 5 sec',txt); s['mp5']=int(m.group(1)) if m else 0
  m=re.search(r'(?i)critical strike (?:with spells )?by ([\d.]+)%',txt); s['scrit']=float(m.group(1)) if m else 0
  m=re.search(r'(?i)chance to hit (?:with spells )?by ([\d.]+)%',txt); s['shit']=float(m.group(1)) if m else 0
  m=re.search(r'Dropped by: ([^<]+)',t); r['boss']=m.group(1).strip() if m else ''
  m=re.search(r'Classes: ([A-Za-z ,]+?)(?= Requires|$| [A-Z][a-z]+:| \(|  )',txt); r['classes']=m.group(1).strip() if m else ''
  X={}
  def ff(pat,t=txt):
    return sum(float(m.group(1)) for m in re.finditer(pat,t))
  X['ap']=ff(r'\+ ?(\d+) Attack Power(?! in Cat| when fighting|\s+in Cat)')+ff(r'Increases (?:your )?attack power by (\d+)')
  X['rap']=ff(r'\+ ?(\d+) ranged Attack Power')+ff(r'Increases ranged attack power by (\d+)')
  X['fap']=ff(r'\+ ?(\d+) Attack Power in Cat')
  X['crit_m']=ff(r'(?i)critical strike with melee and ranged attacks by ([\d.]+)%')
  X['crit_g']=ff(r'(?i)chance to get a critical strike by ([\d.]+)%')
  X['crit_s']=ff(r'(?i)critical strike with spells(?: and attacks)? by ([\d.]+)%')
  X['hit_m']=ff(r'(?i)chance to hit with melee and ranged attacks by ([\d.]+)%')
  X['hit_g']=ff(r'(?i)chance to hit by ([\d.]+)%')
  X['hit_s']=ff(r'(?i)chance to hit with spells by ([\d.]+)%')
  X['def']=ff(r'Increased Defense \+ ?(\d+)')+ff(r'\+(\d+) Defense')
  X['dodge']=ff(r'chance to dodge an attack by ([\d.]+)%')
  X['parry']=ff(r'chance to parry an attack by ([\d.]+)%')
  X['block']=ff(r'chance to block attacks with a shield by ([\d.]+)%')+ff(r'(\d+) Block(?! Value)')*0
  X['bv']=ff(r'\+ ?(\d+) Block Value')+ff(r'block value of your shield by (\d+)')
  m=re.search(r'(\d+) Armor',txt); X['armor']=float(m.group(1)) if m else 0
  m=re.search(r'\(([\d.]+) damage per second\)',txt); X['wdps']=float(m.group(1)) if m else 0
  for sc in ['Fire','Frost','Arcane','Nature','Holy']:
    X[sc.lower()]=ff(r'(?:damage done by '+sc+r' spells and effects by up to|'+sc.lower()+r' spell and effect damage by up to) (\d+)')
  X['skill']=ff(r'Increased (?:Swords|Daggers|Maces|Axes|Two-handed \w+|Bows|Guns|Crossbows|Fist Weapons) \+ ?(\d+)')
  s.update(X)
  fac=re.findall(r'Requires (The League of Arathor|Stormpike Guard|Silverwing Sentinels|Theramore Expeditionary Force|The Defilers|Frostwolf Clan|Warsong Outriders|Darkspear Raiders)',txt)
  A={'The League of Arathor','Stormpike Guard','Silverwing Sentinels','Theramore Expeditionary Force'}
  fs={'A' if f in A else 'H' for f in fac}
  r['fac']=fs.pop() if len(fs)==1 else ''
  r['rand']='Random enchantment' in txt
  r['stats']=s; r['txt']=txt
  return r
