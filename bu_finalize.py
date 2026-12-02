"""Daily report - make the static-image report (no canvas/script/CDN) and run the JS-disabled mobile check.
Usage: python3 bu_finalize.py <workdir> <YYYY-MM-DD>   -> <report_file_prefix>-<date>.html (prefix from config.json) ; exits 1 on failure
"""
import json,re,sys,os,subprocess
W=os.path.abspath(sys.argv[1]); DATE=sys.argv[2]
h=open(os.path.join(W,'live.html'),encoding='utf-8').read(); imgs=json.load(open(os.path.join(W,'imgs.json')))
h=re.sub(r'<script src="[^"]*"></script>\n','',h); h=re.sub(r'<script>\n.*?</script>\n','',h,flags=re.S)
for k,v in imgs.items(): h=h.replace(f'<canvas id="{k}"></canvas>',f'<img class="cimg" alt="{k}" src="{v}">')
assert '<canvas' not in h and '<script' not in h
C=json.load(open(os.path.join(W,'config.json'),encoding='utf-8'))
OUT=os.path.join(W,f"{C['report_file_prefix']}-{DATE}.html"); open(OUT,'w',encoding='utf-8').write(h)
js=f'''const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();let ok=true;
for(const w of [360,390,414,900]){{const c=await b.newContext({{viewport:{{width:w,height:800}},javaScriptEnabled:false}});const p=await c.newPage();
await p.goto('file://{OUT}',{{waitUntil:'load'}});
const r=await p.evaluate(()=>({{imgs:[...document.querySelectorAll('img.cimg')].map(i=>i.naturalWidth),sw:document.documentElement.scrollWidth,iw:window.innerWidth}}));
const g=r.imgs.length===9&&r.imgs.every(x=>x>0)&&r.sw<=r.iw;ok=ok&&g;console.log(w,r.imgs.length,r.sw,r.iw,g);await c.close();}}
console.log('MOBILE_OK',ok);await b.close();process.exit(ok?0:1);}})();'''
open(os.path.join(W,'_mobile.js'),'w').write(js)
rc=subprocess.run(['node',os.path.join(W,'_mobile.js')],cwd=W).returncode
print('final file',OUT,os.path.getsize(OUT)); sys.exit(rc)
