// ---- Warcraft Logs import (web version only; inserted by make_site.py)
const WCL={id:"01a273a9-a29a-709c-8f65-683b631fb3f4",site:"https://forever.warcraftlogs.com",redirect:location.origin+location.pathname};
WCL.auth=WCL.site+"/oauth/authorize";WCL.token=WCL.site+"/oauth/token";WCL.api=WCL.site+"/api/v2/user";
const WSLUG={Normal:"normal",PvP:"pvp",Roleplay:"rp","RP-PvP":"rppvp",Hardcore:"hardcore"};
// Warcraft Logs gear order -> tracker slots (3 shirt and 18 tabard are skipped)
const WGEAR=["head","neck","shoulder",null,"chest","waist","legs","feet","wrist","hands","finger1","finger2","trinket1","trinket2","back","mainhand","offhand","ranged",null];
const b64u=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
function wclTok(){try{const t=JSON.parse(localStorage.getItem("gearTracker.wcl"));if(t&&t.exp>Date.now()+60000)return t.at}catch(e){}return null}
async function wclLogin(p){
 const v=b64u(crypto.getRandomValues(new Uint8Array(32))),ch=b64u(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(v))),st=b64u(crypto.getRandomValues(new Uint8Array(16)));
 sessionStorage.setItem("gearTracker.pkce",JSON.stringify({v,st,p}));setStatus("Opening Warcraft Logs sign-in…");
 location.href=WCL.auth+"?"+new URLSearchParams({client_id:WCL.id,redirect_uri:WCL.redirect,response_type:"code",code_challenge:ch,code_challenge_method:"S256",state:st})}
async function wclReturn(){
 const q=new URLSearchParams(location.search);if(!q.get("code")&&!q.get("error"))return;
 let s=null;try{s=JSON.parse(sessionStorage.getItem("gearTracker.pkce"))}catch(e){}sessionStorage.removeItem("gearTracker.pkce");
 history.replaceState(null,"",location.pathname+(s&&s.p&&s.p.char?"#"+s.p.char:""));
 if(q.get("error")||!s||s.st!==q.get("state")){setStatus("Warcraft Logs sign-in was cancelled.");return}
 try{const r=await fetch(WCL.token,{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:new URLSearchParams({grant_type:"authorization_code",client_id:WCL.id,code_verifier:s.v,redirect_uri:WCL.redirect,code:q.get("code")})});
  const j=await r.json();if(!j.access_token)throw new Error(j.error_description||j.error||"no token returned");
  localStorage.setItem("gearTracker.wcl",JSON.stringify({at:j.access_token,exp:Date.now()+(+j.expires_in||3600)*1000}));
  const t0=Date.now(),go=()=>{if(s.p.char&&!chars.some(c=>c.id===s.p.char)&&Date.now()-t0<4000)return setTimeout(go,150);if(s.p.char)cur.char=s.p.char;wclRun(s.p)};go();
 }catch(e){setStatus("Couldn't finish the Warcraft Logs sign-in ("+e.message+").")}}
async function gql(query,variables){
 const r=await fetch(WCL.api,{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+wclTok()},body:JSON.stringify({query,variables})});
 if(r.status===401){localStorage.removeItem("gearTracker.wcl");throw new Error("AUTH")}
 const j=await r.json();if(j.errors&&!j.data)throw new Error(j.errors[0].message);return j.data}
function wclPlayers(P){if(typeof P==="string")try{P=JSON.parse(P)}catch(e){return[]}
 const root=(P&&P.data&&P.data.playerDetails)||(P&&P.playerDetails)||P||{};return Object.values(root).filter(Array.isArray).flat()}
function wclSpec(cls,me){const C=CLASSES[cls];if(!C)return null;const n=x=>String(x||"").toLowerCase().replace(/[^a-z]/g,"");
 const cand=[(me.icon||"").split("-")[1],...(me.specs||[]).map(s=>s&&(s.spec||s))].filter(Boolean);
 const alias={guardian:"feral",warden:"feral",gladiator:"protection",justicar:"protection"};
 for(const c of cand){const k=alias[n(c)]||n(c);const hit=Object.keys(C.specs).find(s=>n(s)===k);if(hit)return hit}return null}
function wclParse(s){const m=String(s||"").match(/character\/([a-z]+)\/([^/?#]+)\/([^/?#]+)/i);
 return m?{region:m[1].toLowerCase(),server:decodeURIComponent(m[2]).toLowerCase(),name:decodeURIComponent(m[3]).trim()}:null}
function wclForm(c){
 const w=(c&&c.wcl)||{},nm=w.name||(c&&c.name)||"",rg=w.region||"us",sv=w.server||WSLUG[(c&&c.realm)||"PvP"]||"pvp";
 open(`<h3>${c?"Update "+esc(c.name)+" from":"Import from"} Warcraft Logs</h3>
 <p class="note">Pulls the gear from your most recent logged fight on forever.warcraftlogs.com. It only fills the spec you played in that fight, so your other specs stay as they are. You'll sign in to Warcraft Logs the first time.</p>
 <label>Character link (easiest)<input name="link" placeholder="https://forever.warcraftlogs.com/character/us/pvp/…" value=""></label>
 <p class="note" style="margin-top:-4px">Or fill these in:</p>
 <label>Name on Warcraft Logs<input name="name" value="${esc(nm)}" placeholder="First and last name"></label>
 <div class="grid2"><label>Region<select name="region">${["us","eu","kr","tw","cn"].map(r=>`<option value="${r}" ${r===rg?"selected":""}>${r.toUpperCase()}</option>`).join("")}</select></label>
 <label>Realm<input name="server" value="${esc(sv)}"></label></div><p class="note" id="wclErr"></p>`,fd=>{
  const L=wclParse(fd.get("link")),p=L||{name:String(fd.get("name")||"").trim(),region:fd.get("region"),server:String(fd.get("server")||"").trim().toLowerCase()};
  if(!p.name||!p.server){$("#wclErr").textContent="Add your character link, or a name and realm.";return false}
  p.mode=c?"update":"new";if(c)p.char=c.id;setTimeout(()=>wclRun(p),0)})}
async function wclRun(p){
 if(!wclTok())return wclLogin(p);
 setStatus(`Looking up ${p.name} on Warcraft Logs…`);
 try{
  const d=await gql(`query($n:String!,$s:String!,$r:String!){characterData{character(name:$n,serverSlug:$s,serverRegion:$r){name level classID faction{name} recentReports(limit:5){data{code startTime title}}}}}`,{n:p.name,s:p.server,r:p.region});
  const ch=d&&d.characterData&&d.characterData.character;
  if(!ch){setStatus(`Warcraft Logs has no "${p.name}" on ${p.region.toUpperCase()} ${p.server}. Paste the link from your character page there instead.`);return}
  const reps=((ch.recentReports&&ch.recentReports.data)||[]).sort((a,b)=>b.startTime-a.startTime);
  if(!reps.length){setStatus(`${ch.name} has no logs on Warcraft Logs yet.`);return}
  for(const rep of reps){
   const f=await gql(`query($c:String!){reportData{report(code:$c){fights{id startTime encounterID name}}}}`,{c:rep.code});
   const fights=((f.reportData&&f.reportData.report&&f.reportData.report.fights)||[]).slice().reverse().slice(0,12);
   for(const fi of fights){
    const pd=await gql(`query($c:String!,$f:[Int]!){reportData{report(code:$c){playerDetails(fightIDs:$f,includeCombatantInfo:true)}}}`,{c:rep.code,f:[fi.id]});
    const me=wclPlayers(pd.reportData.report.playerDetails).find(x=>String(x.name||"").toLowerCase()===String(ch.name||p.name).toLowerCase());
    const gear=me&&me.combatantInfo&&me.combatantInfo.gear;
    if(gear&&gear.some(g=>g&&+g.id))return wclApply(p,ch,me,gear,rep,fi)}}
  setStatus(`Found ${ch.name}'s logs, but none of the recent fights recorded their gear. Make sure Advanced Combat Logging is on when you log.`)
 }catch(e){if(e.message==="AUTH")return wclLogin(p);setStatus("Warcraft Logs lookup failed ("+e.message+").")}}
async function wclApply(p,ch,me,gear,rep,fi){
 const cls=Object.keys(CLASSES).find(k=>k.toLowerCase()===String(me.type||"").toLowerCase());
 if(!cls){setStatus(`Couldn't tell ${me.name}'s class from the log.`);return}
 const spec=wclSpec(cls,me);
 if(!spec){setStatus(`Couldn't tell which ${cls} spec ${me.name} played in that log, so nothing was changed.`);return}
 const when=new Date(fi&&rep.startTime?rep.startTime+(fi.startTime||0):rep.startTime).toLocaleDateString(undefined,{month:"short",day:"numeric"});
 const link={region:p.region,server:p.server,name:ch.name||p.name};
 if(p.mode==="update"){const c=chars.find(x=>x.id===p.char);if(!c)return;
  if(c.cls!==cls){setStatus(`That log is for a ${cls}, but ${c.name} is a ${c.cls}. Nothing was changed.`);return}
  const o={...c,wcl:link};if(!(c.specs||[]).includes(spec))o.specs=[...(c.specs||[]),spec];save("characters/"+c.id,o);
  return wclWrite(o,spec,gear,when,!(c.specs||[]).includes(spec))}
 const fac=(ch.faction&&ch.faction.name)||"Horde",race=Object.keys(RACES[fac]||RACES.Horde).find(r=>(RACES[fac]||RACES.Horde)[r].includes(cls));
 const realm=Object.keys(WSLUG).find(k=>WSLUG[k]===p.server)||"PvP";
 const pre={name:link.name,cls,level:+ch.level||60,specs:[spec],game:"forever",realm,race,faction:fac,wcl:link};
 const exist=chars.find(x=>x.name.toLowerCase()===pre.name.toLowerCase()&&x.cls===cls);
 if(exist){const o={...exist,wcl:link};if(!(exist.specs||[]).includes(spec))o.specs=[...(exist.specs||[]),spec];save("characters/"+exist.id,o);cur.char=exist.id;return wclWrite(o,spec,gear,when,!(exist.specs||[]).includes(spec))}
 setStatus(`Found ${pre.name}. Check the race and specs, then Save to bring in the ${spec} gear.`);
 charForm(pre);const inner=onSave;onSave=fd=>{const r=inner(fd);if(r===false)return false;const c=charObj();if(c){if(!(c.specs||[]).includes(spec)){c.specs=[...c.specs,spec];save("characters/"+c.id,{...c})}setTimeout(()=>wclWrite(charObj(),spec,gear,when,false),0)}}}
async function wclWrite(c,spec,gear,when,added){
 await loadItems().catch(()=>null);
 const keep=[cur.char,cur.spec];cur.char=c.id;cur.spec=spec;
 const S=(LISTS._scores||{})[lkey("").replace(/__$/,"")]||{},miss=[];let n=0;const undo=[];
 const got={};gear.forEach((g,i)=>{const k=WGEAR[g&&Number.isInteger(g.slot)&&g.slot>=0&&g.slot<19?g.slot:i];if(k&&g&&+g.id)got[k]=String(g.id)});
 for(const [k] of SLOTS){const prev=slots[sid(c.id,spec,k)]||null;undo.push([k,prev?JSON.parse(JSON.stringify(prev)):null,c.id,spec]);
  const id=got[k],d=getSlot(k);let eq={};
  if(id){const m=itemInfo(id);eq=m?{...m,id}:{id};if(S[id]!=null)eq.score=S[id];if(!m)miss.push(id);n++}
  saveSlot(k,{...d,eq,note:""})}
 UNDO=undo;render();
 $("#status").innerHTML=`Imported ${n} ${esc(spec)} items from your ${esc(when)} log${added?`, and added ${esc(spec)} to ${esc(c.name)}'s specs`:""}. Other specs weren't touched. <button type="button" id="undoHave" class="haveb">Undo</button>`;
 if(miss.length)lookupItems(miss).then(()=>render())}
