"""Turn a Wowhead tooltip into the tracker's tooltip lines (same as the page uses)."""
import re,html
def conv(t):
  t=re.sub(r'<!--.*?-->','',t,flags=re.S)
  t=re.sub(r'<div class="whtt-sellprice">.*?</div>','',t,flags=re.S)
  t=re.sub(r'<div class="whtt-extra whtt-dropchance">.*?</div>','',t,flags=re.S)
  t=re.sub(r'<div class="whtt-extra whtt-droppedby">(.*?)</div>',r'\n§g\1\n',t,flags=re.S)
  t=re.sub(r'<table width="100%"><tr><td>(.*?)</td><th>(.*?)</th></tr></table>',lambda m:"\n"+re.sub('<[^>]+>','',m.group(1))+"\t"+re.sub('<[^>]+>','',m.group(2))+"\n",t,flags=re.S)
  t=re.sub(r'<span class="q2">(.*?)</span>(?=<br|</td|$)',lambda m:"\n§2"+re.sub('<[^>]+>','',m.group(1))+"\n",t,flags=re.S)
  t=re.sub(r'<span class="q0">(.*?)</span>',lambda m:"\n§0"+re.sub('<[^>]+>','',m.group(1))+"\n",t,flags=re.S)
  t=re.sub(r'<br\s*/?>|</tr>|</table>|</div>','\n',t)
  t=re.sub(r'<[^>]+>','',t); t=html.unescape(t)
  t=re.sub(r'(Classes:)',r'\n\1',t); t=re.sub(r'(\(\d/\d\))',r'\1\n',t)
  out=[];ins=False
  for ln in t.split('\n'):
    ln=re.sub(r'[  ]+',' ',ln).strip()
    if not ln or ln.startswith('Sell Price'):continue
    c=''
    if ln.startswith('§'): c=ln[1]; ln=ln[2:].strip()
    if re.match(r'^\(\d\) Set',ln): c='0'
    if re.match(r'^\(\d\) Set',ln): ins=False
    elif ins: c='i'
    if re.search(r'\(\d/\d\)$',ln): c='y'; ins=True
    if ln.startswith('Use:') or ln.startswith('Chance on hit'): c='2'
    if ln.startswith('Speed') and out and out[-1][0].endswith('Damage') and not out[-1][1]: out[-1][1]=ln; continue
    l,_,r=ln.partition('\t')
    out.append([l.strip(),r.strip(),c] if r else [l,"",c])
  return out[1:]  # drop name (rendered separately)
