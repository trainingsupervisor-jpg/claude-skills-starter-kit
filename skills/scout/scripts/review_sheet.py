#!/usr/bin/env python3
"""
review_sheet.py — generate an interactive HTML review sheet from a JSON spec.

The /scout skill uses this to turn any set of discoveries (a mission, the whole
TODO, a category, the unreviewed queue) into a self-contained HTML page you can
open, tap Keep/Pass on each item, add notes, then "Generate → Copy" a tidy block
to paste back. Choices persist in the browser (localStorage). No server, no deps
(pure stdlib), nothing tracked.

Usage:
    python review_sheet.py --in spec.json --out sheet.html

Spec schema (all fields optional unless noted):
{
  "title":   "Self-hosted tools to try",        # required
  "subtitle":"Tap Keep / Pass ...",
  "banner":  "A score = how real/usable ... NOT 'it makes money'.",
  "storeKey":"selfHostedReview_v1",              # localStorage key (unique per sheet)
  "lane": {                                       # optional framing question
     "question":"Which world are we building for?",
     "default":"home",
     "options":[ {"id":"home","label":"🏠 Home lab","desc":"..."}, ... ]
  },
  "groups": [ {"id":"core","title":"Start here","hint":"the obvious keeps"}, ... ],
  "items":  [ {
     "id":"immich",               # required, unique
     "group":"core",              # must match a groups[].id (else dropped into "Other")
     "name":"Immich",             # required
     "url":"https://github.com/immich-app/immich",
     "score":"9/10",              # or "READ" for a non-scored reference card
     "license":"AGPL-3.0", "licenseWarn":false,
     "tags":["Self-hosted"], "badge":"Start here",
     "description":"2-3 sentences on what it actually is/does.",
     "useFor":"concrete use cases.",
     "watch":"the honest caution / caveat.",
     "yourMove":"a one-line decision hint."
  }, ... ]
}
"""
import argparse, json, sys

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__</title>
<style>
  :root{
    --bg1:#0a0e16; --bg2:#111a28; --glass:rgba(255,255,255,.055); --glass2:rgba(255,255,255,.08);
    --bd:rgba(255,255,255,.10); --bd2:rgba(255,255,255,.18);
    --tx:#e8eef6; --mut:#93a6bd; --dim:#6c7e95;
    --teal:#5eead4; --sky:#56b6ff; --green:#22c55e; --rose:#fb6f86; --amber:#fbbf57;
    --shadow:0 10px 40px rgba(0,0,0,.45);
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    font-family:-apple-system,"Segoe UI",Roboto,system-ui,sans-serif;color:var(--tx);line-height:1.55;min-height:100vh;
    background:
      radial-gradient(1200px 700px at 80% -10%, rgba(86,182,255,.10), transparent 60%),
      radial-gradient(1000px 600px at -10% 10%, rgba(94,234,212,.08), transparent 55%),
      linear-gradient(160deg,var(--bg1),var(--bg2));
    background-attachment:fixed;padding:0 0 170px;
  }
  .wrap{max-width:880px;margin:0 auto;padding:0 18px}
  header.top{position:sticky;top:0;z-index:20;backdrop-filter:blur(14px);
    background:linear-gradient(180deg,rgba(10,14,22,.92),rgba(10,14,22,.66));border-bottom:1px solid var(--bd)}
  .top .wrap{display:flex;align-items:center;gap:14px;padding:14px 18px;flex-wrap:wrap}
  .top h1{font-size:18px;margin:0;font-weight:650;letter-spacing:.2px}
  .top .sub{color:var(--mut);font-size:12.5px;margin-top:2px}
  .spacer{flex:1}
  .progress{font-size:12.5px;color:var(--mut);white-space:nowrap}
  .progress b{color:var(--teal)}
  .btn{border:1px solid var(--bd2);background:var(--glass2);color:var(--tx);padding:9px 15px;border-radius:11px;
    font-size:13.5px;font-weight:600;cursor:pointer;transition:.15s;backdrop-filter:blur(8px)}
  .btn:hover{background:rgba(255,255,255,.14);transform:translateY(-1px)}
  .btn.primary{background:linear-gradient(135deg,var(--teal),var(--sky));color:#06121a;border:none}
  .btn.primary:hover{filter:brightness(1.07)}
  .intro{margin:26px 0 8px}
  .intro h2{font-size:25px;margin:0 0 6px;font-weight:700}
  .intro p{color:var(--mut);margin:0;font-size:14.5px}
  .note-banner{margin:16px 0 8px;padding:12px 15px;border-radius:13px;font-size:13px;color:#d9e6c9;
    background:rgba(120,200,90,.08);border:1px solid rgba(120,200,90,.22)}
  .sec{margin:30px 0 6px;display:flex;align-items:baseline;gap:10px}
  .sec h3{font-size:13px;text-transform:uppercase;letter-spacing:1.3px;color:var(--teal);margin:0;font-weight:700}
  .sec .hint{color:var(--dim);font-size:12.5px}
  .lane{background:var(--glass);border:1px solid var(--bd);border-radius:16px;padding:16px 18px;box-shadow:var(--shadow);backdrop-filter:blur(12px);margin-top:8px}
  .lane .q{font-size:14.5px;font-weight:600;margin-bottom:11px}
  .lane .opts{display:flex;gap:9px;flex-wrap:wrap}
  .laneopt{flex:1;min-width:150px;border:1px solid var(--bd);background:rgba(255,255,255,.03);border-radius:12px;padding:11px 13px;cursor:pointer;transition:.15s}
  .laneopt:hover{border-color:var(--bd2);background:rgba(255,255,255,.06)}
  .laneopt.on{border-color:var(--teal);background:rgba(94,234,212,.12);box-shadow:0 0 0 1px var(--teal) inset}
  .laneopt .t{font-weight:650;font-size:14px}
  .laneopt .d{color:var(--mut);font-size:12px;margin-top:2px}
  .card{background:var(--glass);border:1px solid var(--bd);border-radius:16px;padding:16px 18px;margin-top:12px;box-shadow:var(--shadow);backdrop-filter:blur(12px);transition:.18s}
  .card.keep{border-color:rgba(34,197,94,.55);background:linear-gradient(180deg,rgba(34,197,94,.10),var(--glass))}
  .card.pass{border-color:rgba(251,111,134,.4);opacity:.6}
  .card .name{font-size:17px;font-weight:700;margin:0}
  .card .name a{color:var(--tx);text-decoration:none;border-bottom:1px dotted var(--dim)}
  .card .name a:hover{color:var(--sky)}
  .chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:7px}
  .chip{font-size:11px;font-weight:650;padding:3px 9px;border-radius:999px;border:1px solid var(--bd);color:var(--mut);background:rgba(255,255,255,.04)}
  .chip.score{color:#06121a;background:linear-gradient(135deg,var(--teal),var(--sky));border:none}
  .chip.read{color:#06121a;background:var(--amber);border:none}
  .chip.warn{color:var(--amber);border-color:rgba(251,191,87,.35);background:rgba(251,191,87,.08)}
  .chip.badge{color:#06121a;background:var(--green);border:none}
  .card .blurb{color:var(--tx);font-size:14px;margin:11px 0 8px}
  .card .row{font-size:13px;color:var(--mut);margin:5px 0;padding-left:0}
  .card .row .k{display:inline-block;min-width:74px;color:var(--dim);font-weight:650;font-size:11px;text-transform:uppercase;letter-spacing:.6px;margin-right:6px}
  .card .row.your{color:var(--tx)}
  .card .row.your .k{color:var(--sky)}
  .card .row.watch .k{color:var(--amber)}
  .vote{display:flex;gap:9px;margin-top:14px;align-items:center;flex-wrap:wrap}
  .vbtn{border:1px solid var(--bd2);background:rgba(255,255,255,.04);color:var(--tx);padding:8px 18px;border-radius:10px;font-size:13.5px;font-weight:650;cursor:pointer;transition:.13s}
  .vbtn:hover{background:rgba(255,255,255,.10)}
  .vbtn.keep.on{background:var(--green);border-color:var(--green);color:#04140a}
  .vbtn.pass.on{background:var(--rose);border-color:var(--rose);color:#1a0608}
  .vote input{flex:1;min-width:160px;background:rgba(0,0,0,.25);border:1px solid var(--bd);border-radius:9px;color:var(--tx);padding:8px 11px;font-size:13px;font-family:inherit}
  .vote input::placeholder{color:var(--dim)}
  .vote input:focus{outline:none;border-color:var(--teal)}
  .dock{position:fixed;left:0;right:0;bottom:0;z-index:30;backdrop-filter:blur(16px);
    background:linear-gradient(0deg,rgba(8,11,18,.97),rgba(8,11,18,.78));border-top:1px solid var(--bd2);
    transform:translateY(calc(100% - 58px));transition:transform .28s cubic-bezier(.2,.7,.2,1)}
  .dock.open{transform:translateY(0)}
  .dock .bar{display:flex;align-items:center;gap:12px;padding:12px 18px;max-width:880px;margin:0 auto;cursor:pointer}
  .dock .bar .lbl{font-weight:650;font-size:14px}
  .dock .bar .lbl span{color:var(--teal)}
  .dock .body{max-width:880px;margin:0 auto;padding:0 18px 18px}
  .dock textarea{width:100%;height:230px;background:rgba(0,0,0,.35);border:1px solid var(--bd);border-radius:12px;color:var(--tx);
    font-family:ui-monospace,"Cascadia Code",Consolas,monospace;font-size:12.5px;padding:13px;resize:vertical;line-height:1.5}
  .dock textarea:focus{outline:none;border-color:var(--teal)}
  .dock .actions{display:flex;gap:9px;margin-top:10px;flex-wrap:wrap}
  .toast{position:fixed;bottom:78px;left:50%;transform:translateX(-50%) translateY(20px);opacity:0;background:var(--green);color:#04140a;
    font-weight:650;padding:9px 18px;border-radius:11px;font-size:13.5px;transition:.25s;z-index:50;pointer-events:none}
  .toast.show{opacity:1;transform:translateX(-50%) translateY(0)}
  footer{color:var(--dim);font-size:12px;text-align:center;margin-top:34px;line-height:1.7}
  .caret{transition:.28s}
  .dock.open .caret{transform:rotate(180deg)}
</style>
</head>
<body>
<header class="top"><div class="wrap">
  <div><h1 id="hTitle"></h1><div class="sub" id="hSub"></div></div>
  <div class="spacer"></div>
  <div class="progress" id="prog"></div>
  <button class="btn primary" onclick="generate(true)">Generate my answers ↧</button>
</div></header>

<div class="wrap">
  <div class="intro"><h2 id="iH2">What do you want to keep?</h2><p id="iP"></p></div>
  <div class="note-banner" id="banner"></div>
  <div id="laneWrap"></div>
  <div id="sections"></div>
  <footer id="foot"></footer>
</div>

<div class="dock" id="dock">
  <div class="bar" onclick="toggleDock()">
    <div class="lbl">📋 Your answers <span id="dockCount"></span></div>
    <div class="spacer" style="flex:1"></div><div class="caret">▲</div>
  </div>
  <div class="body">
    <textarea id="out" readonly placeholder="Tap “Generate my answers” up top…"></textarea>
    <div class="actions">
      <button class="btn primary" onclick="copyOut()">📋 Copy to clipboard</button>
      <button class="btn" onclick="generate(false)">↻ Refresh</button>
      <button class="btn" onclick="downloadOut()">⬇ Download .txt</button>
      <button class="btn" onclick="resetAll()">✕ Reset all</button>
    </div>
  </div>
</div>
<div class="toast" id="toast">Copied!</div>

<script>
const SPEC = __SPEC__;
const KEY = SPEC.storeKey || ("reviewsheet_" + (SPEC.title||"x").replace(/\W+/g,"_"));
const esc = s => (s==null?"":String(s)).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
const att = s => (s==null?"":String(s)).replace(/"/g,"&quot;");
let state = load();

function load(){ try{ return JSON.parse(localStorage.getItem(KEY)) || init(); }catch(e){ return init(); } }
function init(){ return {lane:(SPEC.lane&&SPEC.lane.default)||"", picks:{}, notes:{}}; }
function save(){ localStorage.setItem(KEY, JSON.stringify(state)); }

function render(){
  document.title = SPEC.title||"Review";
  document.getElementById("hTitle").textContent = SPEC.title||"Review sheet";
  document.getElementById("hSub").textContent = SPEC.subtitle||"Tap Keep / Pass · Generate → Copy → paste back";
  document.getElementById("iP").innerHTML = SPEC.intro||"Keep = worth exploring · Pass = drop it. Add a note on any. Choices auto-save in this browser.";
  const ban=document.getElementById("banner");
  if(SPEC.banner){ ban.innerHTML=SPEC.banner; ban.style.display=""; } else ban.style.display="none";
  document.getElementById("foot").innerHTML = (SPEC.footer||"") + "<br>Signals only — not advice. Built local, no tracking.";

  // lane
  const lw=document.getElementById("laneWrap"); lw.innerHTML="";
  if(SPEC.lane && SPEC.lane.options){
    let opts="";
    SPEC.lane.options.forEach(o=>{ opts += `<div class="laneopt ${state.lane===o.id?'on':''}" data-lane="${att(o.id)}"><div class="t">${esc(o.label)}</div><div class="d">${esc(o.desc||"")}</div></div>`; });
    lw.innerHTML = `<div class="sec"><h3>Confirm your lane</h3><span class="hint">${esc(SPEC.lane.hint||"")}</span></div>
      <div class="lane"><div class="q">${esc(SPEC.lane.question||"Which scope?")}</div><div class="opts">${opts}</div></div>`;
    lw.querySelectorAll(".laneopt").forEach(el=>el.onclick=()=>{ state.lane=el.dataset.lane; save(); render(); });
  }

  // sections
  const groups = (SPEC.groups&&SPEC.groups.length)? SPEC.groups.slice() : [{id:"__all",title:""}];
  if(SPEC.items.some(it=>!groups.find(g=>g.id===it.group))) groups.push({id:"__other",title:"Other"});
  const host=document.getElementById("sections"); host.innerHTML="";
  groups.forEach(g=>{
    const items=SPEC.items.filter(it=> (it.group||"__all")===g.id || (g.id==="__other" && !groups.find(x=>x.id===it.group)) || (g.id==="__all"));
    if(g.id==="__all" && groups.length>1) return;
    if(!items.length) return;
    if(g.title){ const s=document.createElement("div"); s.className="sec"; s.innerHTML=`<h3>${esc(g.title)}</h3>${g.hint?`<span class="hint">${esc(g.hint)}</span>`:""}`; host.appendChild(s); }
    items.forEach(it=>host.appendChild(card(it)));
  });
  updateProg();
}

function card(it){
  const pick=state.picks[it.id]||"";
  const el=document.createElement("div"); el.className="card"+(pick?(" "+pick):"");
  const nm = it.url ? `<a href="${att(it.url)}" target="_blank" rel="noopener">${esc(it.name)}</a>` : esc(it.name);
  let chips="";
  if(it.score && String(it.score).toUpperCase()==="READ") chips+=`<span class="chip read">READ ME</span>`;
  else if(it.score) chips+=`<span class="chip score">${esc(it.score)}</span>`;
  if(it.badge) chips+=`<span class="chip badge">${esc(it.badge)}</span>`;
  (it.tags||[]).forEach(t=>chips+=`<span class="chip">${esc(t)}</span>`);
  if(it.license) chips+=`<span class="chip ${it.licenseWarn?'warn':''}">${it.licenseWarn?'⚠️ ':''}${esc(it.license)}</span>`;
  const row=(k,v,cls)=> v?`<p class="row ${cls||''}"><span class="k">${k}</span>${esc(v)}</p>`:"";
  el.innerHTML = `
    <p class="name">${nm}</p>
    <div class="chips">${chips}</div>
    ${it.description?`<p class="blurb">${esc(it.description)}</p>`:""}
    ${row("Use it for", it.useFor)}
    ${row("Watch out", it.watch, "watch")}
    ${row("Your move", it.yourMove, "your")}
    <div class="vote">
      <button class="vbtn keep ${pick==='keep'?'on':''}" onclick="vote('${it.id}','keep')">✓ Keep</button>
      <button class="vbtn pass ${pick==='pass'?'on':''}" onclick="vote('${it.id}','pass')">✕ Pass</button>
      <input type="text" placeholder="optional note…" value="${att(state.notes[it.id]||'')}" oninput="setNote('${it.id}', this.value)">
    </div>`;
  return el;
}

function vote(id,v){ state.picks[id]=(state.picks[id]===v)?"":v; save(); render(); }
function setNote(id,val){ state.notes[id]=val; save(); updateProg(); }
function updateProg(){
  const d=SPEC.items.filter(it=>state.picks[it.id]).length;
  document.getElementById("prog").innerHTML=`<b>${d}</b> / ${SPEC.items.length} decided`;
}
function generate(openIt){
  const keep=[],pass=[],und=[];
  SPEC.items.forEach(it=>{
    const n=state.notes[it.id]?`  — ${state.notes[it.id].trim()}`:"";
    const p=state.picks[it.id];
    if(p==="keep") keep.push(`- ${it.name}${n}`);
    else if(p==="pass") pass.push(`- ${it.name}${n}`);
    else und.push(`- ${it.name}`);
  });
  let t=`${SPEC.title} — my picks\n`;
  if(SPEC.lane) t+=`Lane: ${state.lane||"(none)"}\n`;
  t+=`\nKEEP (${keep.length})\n`+(keep.join("\n")||"- (none)");
  t+=`\n\nPASS (${pass.length})\n`+(pass.join("\n")||"- (none)");
  if(und.length) t+=`\n\nUNDECIDED (${und.length})\n`+und.join("\n");
  document.getElementById("out").value=t;
  document.getElementById("dockCount").textContent=`· ${keep.length} keep, ${pass.length} pass`;
  if(openIt) document.getElementById("dock").classList.add("open");
}
function toggleDock(){ document.getElementById("dock").classList.toggle("open"); }
function copyOut(){ generate(false); const ta=document.getElementById("out"); if(!ta.value)return;
  navigator.clipboard.writeText(ta.value).then(showToast,()=>{ta.select();document.execCommand("copy");showToast();}); }
function showToast(){ const t=document.getElementById("toast"); t.classList.add("show"); setTimeout(()=>t.classList.remove("show"),1400); }
function downloadOut(){ generate(false); const b=new Blob([document.getElementById("out").value],{type:"text/plain"});
  const a=document.createElement("a"); a.href=URL.createObjectURL(b); a.download=(SPEC.storeKey||"picks")+".txt"; a.click(); }
function resetAll(){ if(!confirm("Clear all your Keep/Pass choices and notes?"))return; state=init(); save(); render();
  document.getElementById("out").value=""; document.getElementById("dockCount").textContent=""; }
render();
</script>
</body>
</html>
"""


def build(spec: dict) -> str:
    title = spec.get("title", "Review sheet")
    return (TEMPLATE
            .replace("__SPEC__", json.dumps(spec, ensure_ascii=False))
            .replace("__TITLE__", title))


def main():
    ap = argparse.ArgumentParser(description="Generate an interactive HTML review sheet from a JSON spec.")
    ap.add_argument("--in", dest="inp", required=True, help="path to spec JSON")
    ap.add_argument("--out", dest="out", required=True, help="path to write the HTML")
    a = ap.parse_args()
    with open(a.inp, "r", encoding="utf-8") as f:
        spec = json.load(f)
    if "items" not in spec or not isinstance(spec["items"], list):
        print("spec must include an 'items' array", file=sys.stderr); sys.exit(2)
    html = build(spec)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"ok: wrote {len(html)} chars -> {a.out}  ({len(spec['items'])} items)")


if __name__ == "__main__":
    main()
