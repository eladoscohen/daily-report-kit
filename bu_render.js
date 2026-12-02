// Daily report - verification 1: render live.html in real Chromium, assert every chart drew data, export PNGs + screenshot.
// Usage: node bu_render.js <workdir>   -> imgs.json, live.png ; exits 1 if any chart is blank
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const W=path.resolve(process.argv[2]||'.');
(async()=>{
 const b=await chromium.launch();
 const ctx=await b.newContext({viewport:{width:900,height:1200},deviceScaleFactor:2});
 const p=await ctx.newPage();const errs=[];
 p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
 await p.goto('file://'+W+'/live.html',{waitUntil:'networkidle'});await p.waitForTimeout(2000);
 const res=await p.evaluate(()=>[...document.querySelectorAll('canvas')].map(c=>{const ch=Chart.getChart(c);const o={id:c.id,h:c.height,bad:0,n:0};
  if(!ch){o.bad=99;return o;}
  ch.data.datasets.forEach((ds,di)=>{const meta=ch.getDatasetMeta(di);meta.data.forEach((el,i)=>{o.n++;const v=ds.data[i];if(!v)return;
   if(el.outerRadius!==undefined){if(!(el.outerRadius>0&&Math.abs(el.endAngle-el.startAngle)>0))o.bad++;}
   else if(meta.type==='bar'){if(!(Math.abs(el.base-el.y)>0&&el.width>0))o.bad++;}
   else if(!(isFinite(el.x)&&isFinite(el.y)))o.bad++;});});return o;}));
 console.log(JSON.stringify(res));console.log('page errors:',errs);
 const imgs=await p.evaluate(()=>Object.fromEntries([...document.querySelectorAll('canvas')].map(c=>[c.id,c.toDataURL('image/png')])));
 fs.writeFileSync(W+'/imgs.json',JSON.stringify(imgs));
 await p.screenshot({path:W+'/live.png',fullPage:true});await b.close();
 const ok=res.length===9&&res.every(r=>r.bad===0&&r.h>0)&&errs.length===0;
 console.log('CHARTS_OK',ok);process.exit(ok?0:1);
})();
