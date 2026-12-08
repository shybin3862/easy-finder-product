#!/usr/bin/env python3
"""Build the Easy Finder Product PWA: merge 114 vehicles, 3D UI, dark mode, icons already generated."""
from __future__ import annotations
import csv, json, re, sys, base64
from pathlib import Path
from collections import Counter

import openpyxl

ROOT = Path("/workspace/application-finder-app")
from build_home import collect_featured, featured_html, HOME_CSS, BOOT_JS, FEATURED_SKUS
SRC_HTML = Path("/workspace/product-finder/SHYBIN-Application-Finder-v2.html")
XLSX = Path("/workspace/catalogue-verification/catalogue_verification_mismatches.xlsx")
DATA_JSON = Path("/workspace/product-finder/data.json")
CSV_OUT = ROOT / "added-vehicles-review.csv"
SW_CACHE = "efp-v42"

def make_sw(extra_urls=None):
    urls = ['./','./index.html','./manifest.json','./icon-192.png','./icon-512.png','./icon-512-maskable.png','./icon-180.png','./favicon.png','./favicon.ico','./logo.png','./extras.js','./embeddings.json','./pf-data.json']
    for u in extra_urls or []:
        if u and u not in urls:
            urls.append(u if u.startswith('./') or u.startswith('images/') else u)
    # normalize
    urls = [u if u.startswith('./') or u.startswith('images/') or u.startswith('vendor/') else './'+u.lstrip('./') for u in urls]
    # images/approx already relative
    urls2=[]
    for u in urls:
        if u.startswith('images/') or u.startswith('vendor/'):
            urls2.append('./'+u)
        else:
            urls2.append(u)
    # unique
    seen=set(); out=[]
    for u in urls2:
        if u not in seen:
            seen.add(u); out.append(u)
    listed = ", ".join(repr(u) for u in out)
    return (
        f"const C='{SW_CACHE}';const A=[{listed}];\n"
        "self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(A)));self.skipWaiting();});\n"
        "self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))));self.clients.claim();});\n"
        "self.addEventListener('fetch',e=>{\n"
        "  if(e.request.method!=='GET')return;\n"
        "  const u=new URL(e.request.url);\n"
        "  const local=u.origin===location.origin;\n"
        "  e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request).then(res=>{\n"
        "    if(local && res.ok){const cp=res.clone();caches.open(C).then(c=>c.put(e.request,cp));}\n"
        "    return res;\n"
        "  }).catch(()=>caches.match('./index.html'))));\n"
        "});\n"
    )


sys.path.insert(0, str(Path("/workspace/product-finder")))
from parse_fitment import parse_description

NEW_STYLE = r"""
<style>
:root{
  --navy:#8B1020;--cu:#C8102E;--gold:#ffffff;--teal:#C8102E;--vio:#C8102E;
  --bg:#fff7f8;--card:#ffffff;--tx:#1a1214;--mu:#6b5558;--bd:#f0d5d8;--hl:#ffe8ea;
  --hdr1:#8B1020;--hdr2:#C8102E;--hdr3:#E31C3D;
  --shadow:0 10px 28px rgba(200,16,46,.14),0 2px 6px rgba(200,16,46,.08);
  --shadow-sm:0 4px 14px rgba(200,16,46,.10);
  --inset:inset 0 1px 0 rgba(255,255,255,.8);
  --btn-sh:0 6px 16px rgba(200,16,46,.35),inset 0 1px 0 rgba(255,255,255,.35);
  --theme-light:#C8102E;--theme-dark:#3a0a10;
}
html.dark,html.dark body,body.dark{
  --navy:#5a0a12;--cu:#ff4d5a;--gold:#ffffff;--teal:#ff4d5a;--vio:#ff4d5a;
  --bg:#1a0a0c;--card:#2a1216;--tx:#fff5f5;--mu:#c4a8ac;--bd:#5a2a30;--hl:#3a181c;
  --hdr1:#5a0a12;--hdr2:#8B1020;--hdr3:#C8102E;
  --shadow:0 12px 32px rgba(0,0,0,.45),0 0 0 1px rgba(255,255,255,.05);
  --shadow-sm:0 4px 16px rgba(0,0,0,.35);
  --inset:inset 0 1px 0 rgba(255,255,255,.08);
  --btn-sh:0 6px 18px rgba(200,16,46,.35),inset 0 1px 0 rgba(255,255,255,.16);
  color-scheme:dark;
}
html{color-scheme:light}
*{box-sizing:border-box}
body{margin:0;font:14px system-ui,Segoe UI,Arial,sans-serif;background:
  radial-gradient(1200px 500px at 0% -10%,rgba(200,16,46,.10),transparent 50%),
  radial-gradient(900px 400px at 100% 0%,rgba(227,28,61,.08),transparent 45%),
  var(--bg);color:var(--tx);height:100vh;display:flex;flex-direction:column}
header{background:linear-gradient(125deg,var(--hdr1) 0%,var(--hdr2) 48%,var(--hdr3) 100%);
  color:#fff;padding:10px 16px;display:flex;align-items:center;gap:12px;flex-shrink:0;
  box-shadow:0 8px 24px rgba(200,16,46,.30);position:relative;z-index:4}
header:after{content:"";position:absolute;left:0;right:0;bottom:0;height:3px;
  background:linear-gradient(90deg,#ffffff,#C8102E,#ffffff)}
header .logo{width:40px;height:40px;flex-shrink:0;border-radius:50%;object-fit:contain;
  box-shadow:0 4px 12px rgba(0,0,0,.28),0 0 0 2px rgba(255,255,255,.35)}
@media(min-width:800px){header .logo{width:44px;height:44px}}
header h1{margin:0;font-size:20px;font-weight:800;letter-spacing:.01em;text-shadow:0 2px 8px rgba(0,0,0,.25)}
header h1 span{color:#fff}
header .sub{opacity:.9;font-size:12px}
.theme-toggle{margin-left:auto;width:40px;height:40px;padding:0;border-radius:50%;
  display:inline-flex;align-items:center;justify-content:center;background:rgba(255,255,255,.14);
  border:1px solid rgba(255,255,255,.35);color:#fff;box-shadow:var(--inset),0 4px 10px rgba(0,0,0,.2);
  cursor:pointer}
.theme-toggle:hover{background:rgba(255,255,255,.24)}
.theme-toggle svg{width:20px;height:20px;fill:currentColor}
.theme-toggle .sun{display:none}
html.dark .theme-toggle .sun,body.dark .theme-toggle .sun{display:block}
html.dark .theme-toggle .moon,body.dark .theme-toggle .moon{display:none}
button{background:linear-gradient(180deg,#e31c3d 0%,#C8102E 55%,#9a0c22 100%);color:#fff;border:0;
  border-radius:10px;padding:8px 14px;cursor:pointer;font-weight:700;
  box-shadow:var(--btn-sh)}
button:active{transform:translateY(1px)}
button.ghost{background:var(--card);border:1px solid var(--bd);color:var(--tx);
  box-shadow:var(--shadow-sm),var(--inset)}
.wrap{display:grid;grid-template-columns:250px 1fr;gap:14px;padding:14px;flex:1;min-height:0}
.side,.main{background:var(--card);border:1px solid var(--bd);border-radius:16px;
  display:flex;flex-direction:column;min-height:0;box-shadow:var(--shadow),var(--inset)}
.side h3{margin:12px 12px 6px;font-size:12px;color:var(--cu);text-transform:uppercase;letter-spacing:.04em;font-weight:800}
input,select{width:100%;padding:8px 10px;border:1px solid var(--bd);border-radius:10px;
  background:var(--bg);color:var(--tx);font:inherit;box-shadow:inset 0 1px 3px rgba(200,16,46,.06)}
input:focus,select:focus{outline:0;border-color:var(--cu);box-shadow:0 0 0 3px rgba(200,16,46,.22)}
#mlist,#vlist{overflow:auto;flex:1;padding:0 6px 8px}
.v{padding:7px 10px;border-radius:10px;cursor:pointer;display:flex;justify-content:space-between;gap:8px}
.v:hover{background:var(--hl)}.v.on{background:linear-gradient(135deg,#8B1020,#C8102E);color:#fff;box-shadow:0 4px 12px rgba(200,16,46,.35)}
.v small{color:var(--mu);flex-shrink:0}.v.on small{color:#ffe0e4}
.top{padding:12px;border-bottom:1px solid var(--bd)}
#vt{font-size:18px;font-weight:800;margin-bottom:8px}#vt b{color:var(--cu)}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.filters select{width:auto;min-width:140px;background:var(--card)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.chip{border:1px solid var(--bd);border-radius:16px;padding:5px 12px;cursor:pointer;font-size:12px;
  background:var(--card);color:var(--tx);font-weight:600;box-shadow:var(--shadow-sm)}
.chip.on{background:linear-gradient(180deg,#e31c3d,#C8102E);color:#fff;border-color:transparent;box-shadow:var(--btn-sh)}
.bar{display:flex;align-items:center;gap:8px;margin-top:8px;color:var(--mu)}
.bar .sp{flex:1}
.tbl{overflow:auto;flex:1}
table{border-collapse:collapse;width:100%}
th{position:sticky;top:0;background:linear-gradient(135deg,var(--hdr1),var(--hdr2));color:#fff;text-align:left;padding:8px 7px;font-size:12px;z-index:1;box-shadow:0 2px 8px rgba(0,0,0,.12)}
td{padding:7px 7px;border-bottom:1px solid var(--bd);font-size:13px;vertical-align:top}
tr:hover td{background:var(--hl);cursor:pointer}
.tag{display:inline-block;background:linear-gradient(180deg,var(--bd),transparent);border:1px solid var(--bd);
  border-radius:6px;padding:1px 6px;margin:1px;font-size:11px;box-shadow:var(--inset)}
#det{position:fixed;right:0;top:0;bottom:0;width:380px;background:var(--card);border-left:3px solid var(--cu);
  padding:18px;transform:translateX(100%);transition:.2s;overflow:auto;box-shadow:-12px 0 40px rgba(200,16,46,.22);z-index:6}
#det.open{transform:none}
#det h2{color:var(--cu);margin-top:0;word-break:break-all}
#det .k{color:var(--mu);font-size:12px;margin-top:10px}
footer{text-align:center;font-size:12px;color:var(--mu);padding:8px 12px;flex-shrink:0}
PLACEHOLDER_HOME_CSS
@media(max-width:800px){.wrap{grid-template-columns:1fr}}
</style>
"""

NEW_STYLE = NEW_STYLE.replace("PLACEHOLDER_HOME_CSS", HOME_CSS)

HEAD_META = """
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#C8102E" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#3a0a10" media="(prefers-color-scheme: dark)">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Easy Finder">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="application-name" content="Easy Finder Product">
<title>Easy Finder Product</title>
<link rel="manifest" href="manifest.json">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="icon" type="image/png" sizes="32x32" href="favicon.png">
<link rel="icon" href="icon-192.png">
<script>
(function(){
  try{
    var t=localStorage.getItem('efp-theme')||localStorage.getItem('cef-theme')||localStorage.getItem('af2Theme');
    var dark=t==='d'||(t!=='l'&&window.matchMedia('(prefers-color-scheme: dark)').matches);
    if(dark) document.documentElement.classList.add('dark');
  }catch(e){}
})();
</script>
"""

HEADER = """
<header>
  <img class="logo" src="logo.png" width="40" height="40" alt="">
  <div>
    <h1>Easy Finder <span>Product</span></h1>
    <div class="sub">SHYBIN — vehicle-first parts lookup with prices · make → model → year / engine</div>
  </div>
  <button type="button" class="theme-toggle" id="th" aria-label="Switch to dark mode" title="Toggle dark mode">
    <svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 14.5A8.5 8.5 0 0 1 9.5 3 7 7 0 1 0 21 14.5z"/></svg>
    <svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4.5a1 1 0 0 1 1-1h0a1 1 0 0 1 1 1v1a1 1 0 0 1-2 0zm0 14a1 1 0 0 1 1 1v1a1 1 0 1 1-2 0v-1a1 1 0 0 1 1-1zm7.5-6.5a1 1 0 0 1 1-1h1a1 1 0 1 1 0 2h-1a1 1 0 0 1-1-1zM4.5 12a1 1 0 0 1-1 1h-1a1 1 0 1 1 0-2h1a1 1 0 0 1 1 1zm13.07-5.57a1 1 0 0 1 1.41 0l.71.7a1 1 0 1 1-1.41 1.42l-.71-.71a1 1 0 0 1 0-1.41zM4.93 17.66a1 1 0 0 1 1.41 0l.71.71a1 1 0 0 1-1.41 1.41l-.71-.7a1 1 0 0 1 0-1.42zm12.73 2.12a1 1 0 0 1 0-1.41l.71-.71a1 1 0 0 1 1.41 1.41l-.7.71a1 1 0 0 1-1.42 0zM5.64 5.64a1 1 0 0 1 1.41 0l.71.71A1 1 0 0 1 6.35 7.76l-.71-.71a1 1 0 0 1 0-1.41zM12 8a4 4 0 1 1 0 8 4 4 0 0 1 0-8z"/></svg>
  </button>
</header>
"""

THEME_JS = r"""
function applyTheme(dark, persist){
  document.documentElement.classList.toggle('dark', dark);
  document.body.classList.toggle('dark', dark);
  var c=dark?'#3a0a10':'#C8102E';
  document.querySelectorAll('meta[name="theme-color"]').forEach(function(m){m.setAttribute('content',c);m.removeAttribute('media');});
  var btn=$('th');
  if(btn) btn.setAttribute('aria-label', dark?'Switch to light mode':'Switch to dark mode');
  if(persist){ try{ localStorage.setItem('efp-theme', dark?'d':'l'); }catch(e){} }
}
(function(){
  var t=null;
  try{ t=localStorage.getItem('efp-theme')||localStorage.getItem('cef-theme')||localStorage.getItem('af2Theme'); }catch(e){}
  var q=window.matchMedia('(prefers-color-scheme: dark)');
  applyTheme(t==='d'||(t!=='l'&&q.matches), false);
  q.addEventListener('change', function(e){
    var cur=null; try{ cur=localStorage.getItem('efp-theme'); }catch(x){}
    if(cur!=='d'&&cur!=='l') applyTheme(e.matches, false);
  });
  $('th').onclick=function(){ applyTheme(!document.documentElement.classList.contains('dark'), true); };
})();
"""

SW_REG = """
<script>if('serviceWorker' in navigator){addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));}</script>
"""

SW_JS = f"""const C='{SW_CACHE}';const A=['./','./index.html','./manifest.json','./icon-192.png','./icon-512.png','./icon-512-maskable.png','./icon-180.png','./favicon.png','./favicon.ico','./logo.png','./extras.js','./embeddings.json'];
self.addEventListener('install',e=>{{e.waitUntil(caches.open(C).then(c=>c.addAll(A)));self.skipWaiting();}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))));self.clients.claim();}});
self.addEventListener('fetch',e=>{{
  if(e.request.method!=='GET')return;
  const u=new URL(e.request.url);
  const local=u.origin===location.origin;
  e.respondWith(caches.match(e.request,{{ignoreSearch:true}}).then(r=>r||fetch(e.request).then(res=>{{
    if(local && res.ok){{const cp=res.clone();caches.open(C).then(c=>c.put(e.request,cp));}}
    return res;
  }}).catch(()=>caches.match('./index.html'))));
}});
"""

MANIFEST = {
    "name": "Easy Finder Product",
    "short_name": "Easy Finder",
    "description": "Vehicle-first parts lookup with prices — make, model, year and engine",
    "start_url": "./index.html",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#ffffff",
    "theme_color": "#C8102E",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icon-512-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}

PAGES_YML = """name: Publish site to gh-pages
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: write
  pages: write
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build site folder
        run: |
          mkdir site
          cp app/index.html app/manifest.json app/sw.js site/
          [ -f app/extras.js ] && cp app/extras.js site/
          [ -f app/embeddings.json ] && cp app/embeddings.json site/
          [ -f app/pf-data.json ] && cp app/pf-data.json site/
          for f in icon-180 icon-192 icon-512 icon-512-maskable favicon logo; do
            base64 -d app/$f.png.b64 > site/$f.png
          done
          base64 -d app/favicon.ico.b64 > site/favicon.ico
          if [ -f app/assets.tar.gz.b64 ]; then
            base64 -d app/assets.tar.gz.b64 | tar -xz -C site
          elif ls app/assets.tar.gz.b64.p* >/dev/null 2>&1; then
            cat app/assets.tar.gz.b64.p* | base64 -d | tar -xz -C site
          elif [ -f app/assets.tar.b64 ]; then
            base64 -d app/assets.tar.b64 | tar -x -C site
          fi
          touch site/.nojekyll
          printf 'User-agent: *\\nDisallow: /\\n' > site/robots.txt
      - name: Push to gh-pages branch
        run: |
          cd site
          git init -q -b gh-pages
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add -A
          git commit -q -m "Publish ${GITHUB_SHA::7}"
          git push -f "https://x-access-token:${{ secrets.GITHUB_TOKEN }}@github.com/${GITHUB_REPOSITORY}.git" gh-pages
      - name: Try to enable Pages from gh-pages
        continue-on-error: true
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          gh api -X POST "repos/${GITHUB_REPOSITORY}/pages" -f "source[branch]=gh-pages" -f "source[path]=/" || gh api "repos/${GITHUB_REPOSITORY}/pages"
"""

README = """# Easy Finder Product

Vehicle-first parts lookup as a mobile home-screen app (offline-capable PWA).

Open the published HTTPS link on your phone, then:

- **Android (Chrome):** menu → Add to Home screen / Install app
- **iPhone (Safari):** Share → Add to Home Screen

Dark mode follows the phone setting and can be toggled in the header. A sun/moon button remembers your choice.

To update the catalogue later: rebuild the app from the latest catalogue and push to this repository (the workflow publishes the `gh-pages` site).
"""


def likely_error(model_tag: str, desc: str) -> bool:
    d = (desc or "").upper()
    m = (model_tag or "").upper().strip()
    if not m:
        return False
    if re.search(r"(?<![A-Z0-9])" + re.escape(m) + r"(?![A-Z0-9])", d):
        return False
    if re.search(re.escape(m), d):
        return True
    compact = re.sub(r"[^A-Z0-9]", "", m)
    if compact and len(compact) >= 3:
        words = re.findall(r"[A-Z0-9]+", d)
        if any(compact != w and compact in w for w in words):
            return True
    return False


def intern(lst, val):
    if val not in lst:
        lst.append(val)
    return lst.index(val)


def split_make_model(full: str, tag: str):
    full = (full or "").strip()
    tag = (tag or "").strip()
    if tag and full.upper().endswith(tag.upper()):
        make = full[: len(full) - len(tag)].strip()
        model = full[len(full) - len(tag):].strip()  # keep Vehicle_Full_Name casing (Rio, not RIO)
        return make, model
    parts = full.split(None, 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return full, tag or ""


def load_vehicles():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = list(wb["Vehicle not in desc"].iter_rows(values_only=True))
    wb.close()
    hdr = [str(h) for h in rows[0]]
    assert "Vehicle_Full_Name" in hdr and "Item_No" in hdr
    return [dict(zip(hdr, r)) for r in rows[1:]]


def infer_brand_cat_uom(sku, desc, extra):
    # extra from data.json: [sku, desc, qty, uom, oems, ?, cat]
    uom = "PCS"
    cat = "Other Parts"
    brand = "UNIDENTIFIED"
    if extra:
        uom = extra[3] or uom
        cmap = {
            "filter": "Filters",
            "steering": "Steering & Suspension",
            "other": "Other Parts",
        }
        cat = cmap.get((extra[6] or "").lower(), "Other Parts")
        if "fuel filter" in desc.lower():
            cat = "Filters"
        if "spark plug" in desc.lower():
            cat = "Electrical & Sensors"
        if "door handle" in desc.lower():
            cat = "Body & Lighting"
    d = desc.upper()
    if "DIESEL TECHNIC" in d or sku.upper().endswith("-DT"):
        brand = "DIESEL TECHNIC"
    elif re.search(r"\bMANN\b", d) or sku.upper().endswith("-MAN"):
        brand = "MANN"
    elif re.search(r"\bNGK\b", d):
        brand = "NGK"
    elif re.search(r"\bCTR\b", d) or sku.upper().startswith("CTR-"):
        brand = "CTR"
    return brand, cat, uom


def patch_data(raw, vehicles):
    makes, models = raw["makes"], raw["models"]
    brands, cats, uoms = raw["brands"], raw["cats"], raw["uoms"]
    by_sku = {r[0]: r for r in raw["rows"]}

    extras = {}
    if DATA_JSON.exists():
        for rec in json.loads(DATA_JSON.read_text()):
            if rec and rec[0] in {v["Item_No"] for v in vehicles}:
                extras[rec[0]] = rec

    added_apps = 0
    new_rows = 0
    missing_after = []
    # unique pairs for the app, all 114 for csv already handled outside
    seen_pairs = set()
    for v in vehicles:
        sku, full, tag = v["Item_No"], v["Vehicle_Full_Name"], v["Index_Tag"]
        make, model = split_make_model(full, tag)
        key = (sku, make, model)
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        mi, mdi = intern(makes, make), intern(models, model)
        row = by_sku.get(sku)
        if row is None:
            desc = v.get("Description") or ""
            if sku in extras:
                desc = extras[sku][1] or desc
            brand, cat, uom = infer_brand_cat_uom(sku, desc, extras.get(sku))
            p = parse_description(desc)
            apps, seen = [], set()
            for a in p["apps"]:
                ami = intern(makes, a["make"])
                amdi = intern(models, a["model"]) if a.get("model") else -1
                if (ami, amdi) not in seen:
                    seen.add((ami, amdi))
                    apps.append([ami, amdi])
            years = [[int(y0), int(y1)] for y0, y1 in p.get("years") or []]
            engines = [intern(raw["engines"], e) for e in (p.get("engines") or [])]
            row = [
                sku, desc, intern(brands, brand), intern(cats, cat), intern(uoms, uom),
                apps, years, engines,
            ]
            raw["rows"].append(row)
            by_sku[sku] = row
            new_rows += 1
        apps = row[5]
        already = any(a[0] == mi and a[1] == mdi for a in apps)
        if not already:
            apps.append([mi, mdi])
            added_apps += 1
    return {"added_apps": added_apps, "new_rows": new_rows, "unique_pairs": len(seen_pairs)}


def write_csv(vehicles):
    n_err = 0
    with CSV_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item No", "description", "Vehicle_Full_Name", "Likely text-match error"])
        for v in vehicles:
            err = likely_error(v["Index_Tag"] or "", v.get("Description") or "")
            if err:
                n_err += 1
            w.writerow([
                v["Item_No"],
                v.get("Description") or "",
                v["Vehicle_Full_Name"],
                "Yes" if err else "No",
            ])
    return n_err


def hide_distributor_in_ui(html: str) -> str:
    """Display helper so the distributor name is not shown in brand/table UI.
    Descriptions in the data payload are left unchanged."""
    # Inject a display helper after RAW/ROWS constants, and use it when rendering brand.
    html = html.replace(
        "r._brand=BRANDS[r[2]]||'';",
        "r._brand=showBrand(BRANDS[r[2]]);",
        1,
    )
    helper = (
        "function showBrand(b){if(!b)return '';"
        "if(/^new\\\\s*east$/i.test(b)||String(b).toUpperCase()==='NEWEAST')return '\\u2014';"
        "return b;}\n"
    )
    html = html.replace(
        "const N=s=>String(s).toUpperCase().replace(/[-\\s.\\/]/g,'');",
        helper + "const N=s=>String(s).toUpperCase().replace(/[-\\s.\\/]/g,'');",
        1,
    )
    return html


def apply_async_catalogue(html: str) -> str:
    """Load pf-data.json after first paint. Keep helpers global so extras.js can use them."""
    a = (
        "const RAW=JSON.parse(document.getElementById('pf-data').textContent);\n"
        "const CATS=RAW.cats, BRANDS=RAW.brands, UOMS=RAW.uoms, MAKES=RAW.makes, MODELS=RAW.models, ENGS=RAW.engines, ROWS=RAW.rows;\n"
    )
    b = (
        "var RAW,CATS,BRANDS,UOMS,MAKES,MODELS,ENGS,ROWS;\n"
        "var makeCount,modelCount,MAKE_LIST;\n"
        "var make='',model=null,year='',eng='',cat='',shown=80,res=[];\n"
        "var STEP=80;\n"
    )
    if a not in html:
        raise SystemExit("catalogue boot: RAW declaration not found")
    html = html.replace(a, b, 1)
    mid = (
        "ROWS.forEach(r=>{\n"
        "  r._sku=r[0]; r._desc=r[1]; r._brand=showBrand(BRANDS[r[2]]); r._cat=CATS[r[3]]||''; r._uom=UOMS[r[4]]||'';\n"
        "  r._apps=(r[5]||[]).map(([mk,md])=>({mk, md, make:MAKES[mk], model: md>=0?MODELS[md]:''}));\n"
        "  r._years=r[6]||[];\n"
        "  r._eng=(r[7]||[]).map(i=>ENGS[i]).filter(Boolean);\n"
        "  r.u=(r._sku+' '+r._desc+' '+r._brand+' '+r._cat+' '+r._apps.map(a=>a.make+' '+a.model).join(' ')+' '+r._eng.join(' ')).toUpperCase();\n"
        "  r.k=N(r._sku+' '+r._desc);\n"
        "});\n"
        "const makeCount={}; const modelCount={}; // modelCount[make+'|'+model]\n"
        "ROWS.forEach(r=>{\n"
        "  const seenM=new Set(), seenV=new Set();\n"
        "  r._apps.forEach(a=>{\n"
        "    if(!seenM.has(a.make)){makeCount[a.make]=(makeCount[a.make]||0)+1; seenM.add(a.make);}\n"
        "    const key=a.make+'|'+a.model;\n"
        "    if(!seenV.has(key)){modelCount[key]=(modelCount[key]||0)+1; seenV.add(key);}\n"
        "  });\n"
        "});\n"
        "const MAKE_LIST=Object.keys(makeCount).sort((a,b)=>makeCount[b]-makeCount[a]||a.localeCompare(b));\n"
        "\n"
        "let make='', model=null, year='', eng='', cat='', shown=80, res=[];\n"
        "const STEP=80;\n"
    )
    # After hide_distributor, r._brand already uses showBrand
    mid2 = mid.replace("r._brand=BRANDS[r[2]]||'';", "r._brand=showBrand(BRANDS[r[2]]);")
    src = mid2 if mid2 in html else mid
    if src not in html:
        raise SystemExit("catalogue boot: row-init block not found")
    wrapped = (
        "function efpHydrate(data){\n"
        "RAW=data; window.RAW=RAW;\n"
        "CATS=RAW.cats; BRANDS=RAW.brands; UOMS=RAW.uoms; MAKES=RAW.makes; MODELS=RAW.models; ENGS=RAW.engines; ROWS=RAW.rows;\n"
        + src.replace("const makeCount={}; const modelCount={}; // modelCount[make+'|'+model]\n", "makeCount={}; modelCount={};\n", 1)
              .replace("const MAKE_LIST=", "MAKE_LIST=", 1)
              .replace("let make='', model=null, year='', eng='', cat='', shown=80, res=[];\nconst STEP=80;\n", "", 1)
        + "mlist(); vlist(); run();\n"
        + "}\n"
    )
    html = html.replace(src, wrapped, 1)
    # Drop the original top-level init; efpHydrate calls it after the catalogue arrives.
    html = html.replace("})();\nmlist(); vlist(); run();\n", "})();\n", 1)
    # strip inlined catalogue payload so first paint is not a 3MB HTML download
    html = re.sub(
        r'<script type="application/json" id="pf-data">.*?</script>',
        "",
        html,
        count=1,
        flags=re.S,
    )
    return html



def build_html(raw):
    html = SRC_HTML.read_text(encoding="utf-8")
    # head
    html = html.replace(
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>SHYBIN Application Finder</title>\n',
        HEAD_META,
        1,
    )
    # style
    html = re.sub(r"<style>.*?</style>", NEW_STYLE.strip(), html, count=1, flags=re.S)
    # header
    html = re.sub(
        r"<header>.*?</header>",
        HEADER.strip(),
        html,
        count=1,
        flags=re.S,
    )
    # Homepage: featured + VIN + variant + diagrams, in the main column, first paint
    if '<div class="main">' in html and 'id="home-front"' not in html:
        home = featured_html(collect_featured(raw))
        html = html.replace(
            '<div class="main">',
            '<div class="main">\n' + home + '\n<p id="cat-status">Loading the full catalogue\u2026</p>',
            1,
        )
    # footer count
    n = len(raw["rows"])
    html = re.sub(
        r"Data from Product Catalogue \([^)]* items\)\.",
        f"Prices in AED incl. 5% VAT (price list); parts without a price show Price on request. Data from Product Catalogue ({n:,} items).",
        html,
        count=1,
    )
    # csv filename
    html = html.replace(
        "a.download='SHYBIN-application-finder-'+",
        "a.download='easy-finder-product-'+",
        1,
    )
    # replace old theme JS
    html = html.replace(
        "$('th').onclick=()=>{document.body.classList.toggle('dark'); localStorage.af2Theme=document.body.classList.contains('dark')?'d':'l';};\n"
        "if(localStorage.af2Theme==='d') document.body.classList.add('dark');\n",
        THEME_JS,
        1,
    )
    # hide distributor name in brand display
    html = hide_distributor_in_ui(html)
    # Catalogue payload is a separate pf-data.json so the homepage can paint first.
    payload = json.dumps(raw, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<" + "\\/")
    (ROOT / "pf-data.json").write_text(payload, encoding="utf-8")
    (ROOT / "data" / "featured.json").write_text(
        json.dumps(collect_featured(raw), ensure_ascii=False, indent=1), encoding="utf-8"
    )
    html = apply_async_catalogue(html)
    # Boot script: fetch pf-data.json after first paint, then extras already listening
    # SW + body class from early html.dark
    extras = ROOT / "extras.js"
    if extras.exists() and "</body>" in html:
        html = html.replace("</body>", '<script src="extras.js"></script>\n' + BOOT_JS + '</body>', 1)
    if "</body>" in html:
        html = html.replace("</body>", SW_REG + "\n</body>", 1)
    # if html.dark, also set body.dark on load via THEME_JS (already does)
    # no "Customer" left in chrome
    return html


def write_b64_and_repo(html: str):
    global SW_JS
    precache=[]
    pp=ROOT/"data"/"approx-precache.json"
    if pp.exists():
        precache=json.loads(pp.read_text(encoding="utf-8"))
    feat=ROOT/"data"/"featured.json"
    if feat.exists():
        for it in json.loads(feat.read_text(encoding="utf-8")):
            f=(it.get("photo") or {}).get("f")
            if f:
                precache.append(f if str(f).startswith("./") else "./"+str(f).lstrip("./"))
    SW_JS=make_sw(precache)
    app = ROOT  # local PWA root
    (app / "index.html").write_text(html, encoding="utf-8")
    (app / "manifest.json").write_text(json.dumps(MANIFEST, indent=1), encoding="utf-8")
    (app / "sw.js").write_text(SW_JS, encoding="utf-8")

    repo = ROOT / "github-pages"
    app_dir = repo / "app"
    wf = repo / ".github" / "workflows"
    app_dir.mkdir(parents=True, exist_ok=True)
    wf.mkdir(parents=True, exist_ok=True)
    (app_dir / "index.html").write_text(html, encoding="utf-8")
    (app_dir / "manifest.json").write_text(json.dumps(MANIFEST, indent=1), encoding="utf-8")
    (app_dir / "sw.js").write_text(SW_JS, encoding="utf-8")
    extras = ROOT / "extras.js"
    if extras.exists():
        (app / "extras.js").write_bytes(extras.read_bytes())
        (app_dir / "extras.js").write_bytes(extras.read_bytes())
    emb = ROOT / "embeddings.json"
    if emb.exists():
        (app / "embeddings.json").write_bytes(emb.read_bytes())
        (app_dir / "embeddings.json").write_bytes(emb.read_bytes())
    pf = ROOT / "pf-data.json"
    if pf.exists():
        (app / "pf-data.json").write_bytes(pf.read_bytes())
        (app_dir / "pf-data.json").write_bytes(pf.read_bytes())
        print("pf-data.json bytes", pf.stat().st_size)
    # pack images/ + vendor/ as one text-safe archive for the Pages workflow
    import tarfile, io
    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w") as tar:
        for folder in ("images", "vendor"):
            d = app / folder
            if d.exists():
                tar.add(d, arcname=folder)
    raw_tar = tar_buf.getvalue()
    # rewrite as gzip for a smaller Pages payload
    import io, tarfile, gzip
    gz_buf = io.BytesIO()
    with tarfile.open(fileobj=gz_buf, mode="w:gz", compresslevel=9) as tar:
        for folder in ("images", "vendor"):
            d = app / folder
            if d.exists():
                tar.add(d, arcname=folder)
    gz = gz_buf.getvalue()
    b64 = base64.b64encode(gz).decode()
    (app_dir / "assets.tar.gz.b64").write_text(b64, encoding="ascii")
    # also split for GitHub MCP file-size limits
    part = 3_500_000
    for old in app_dir.glob("assets.tar.gz.b64.p*"):
        old.unlink()
    for i in range(0, len(b64), part):
        (app_dir / f"assets.tar.gz.b64.p{i//part:02d}").write_text(b64[i:i+part], encoding="ascii")
    print("assets.tar.gz bytes", len(gz), "b64", len(b64), "parts", (len(b64)+part-1)//part)
    for name in [
        "icon-180.png", "icon-192.png", "icon-512.png", "icon-512-maskable.png",
        "favicon.png", "logo.png", "favicon.ico",
    ]:
        data = (app / name).read_bytes()
        (app_dir / (name + ".b64")).write_text(base64.b64encode(data).decode(), encoding="ascii")
    (wf / "pages.yml").write_text(PAGES_YML, encoding="utf-8")
    (repo / "README.md").write_text(README, encoding="utf-8")
    print("local PWA at", app)
    print("repo staging at", repo)
    print("index.html bytes", (app / "index.html").stat().st_size)


def main():
    vehicles = load_vehicles()
    print("vehicle rows", len(vehicles), Counter(v["Pair"].split()[0] for v in vehicles))
    n_err = write_csv(vehicles)
    print("csv", CSV_OUT, "likely errors", n_err, "/", len(vehicles))

    html0 = SRC_HTML.read_text(encoding="utf-8")
    m = re.search(r'<script[^>]*id="pf-data"[^>]*>(.*?)</script>', html0, re.S)
    raw = json.loads(m.group(1))
    stats = patch_data(raw, vehicles)
    import merge_prices
    pstats = merge_prices.apply(raw)
    print("price merge", pstats)
    stats["price_merge"] = pstats
    print("patch", stats, "rows now", len(raw["rows"]))

    xref_p = ROOT / "data" / "xrefs.json"
    img_p = ROOT / "data" / "images.json"
    if xref_p.exists():
        raw["xrefs"] = json.loads(xref_p.read_text(encoding="utf-8"))
    if img_p.exists():
        all_imgs = json.loads(img_p.read_text(encoding="utf-8"))
        raw["imgs"] = {
            sku: lst for sku, lst in all_imgs.items()
            if lst and (lst[0] or {}).get("k") not in ("approx", "approximate")
        }
    approx_map = ROOT / "data" / "approx-map.json"
    if approx_map.exists():
        raw["approx"] = json.loads(approx_map.read_text(encoding="utf-8"))
    print(
        "xrefs items", len(raw.get("xrefs") or {}),
        "exact img items", len(raw.get("imgs") or {}),
        "approx types", len(raw.get("approx") or {}),
    )

    html = build_html(raw)
    # sanity: no "Customer" in chrome (payload descriptions might not have it)
    # check title/header/manifest strings
    for bad in ("Customer Easy Finder", "apple-mobile-web-app-title\" content=\"Customer"):
        if bad in html:
            raise SystemExit("unexpected Customer branding: " + bad)
    if "Easy Finder Product" not in html:
        raise SystemExit("missing new title")
    if "New East" in html:
        # descriptions / payload might still contain NEWEAST as one word; "New East" with space should not appear
        raise SystemExit("New East appeared in output")
    write_b64_and_repo(html)
    # write a small stats file for the report
    (ROOT / "build-notes.txt").write_text(
        f"sw={SW_CACHE}\nlikely_errors={n_err}\ntotal_vehicle_rows={len(vehicles)}\n"
        f"unique_pairs={stats['unique_pairs']}\nadded_apps={stats['added_apps']}\nnew_rows={stats['new_rows']}\n"
        f"rows={len(raw['rows'])}\n"
        f"xref_items={len(raw.get('xrefs') or {})}\n"
        f"img_items={len(raw.get('imgs') or {})}\nprice_merge={pstats}\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
