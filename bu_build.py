"""Daily report - build the live report (live.html) and the email body (email_body.html).
Mechanics only: numbers, tables, charts, layout. ALL interpretation (exec summary, anomalies, tracker,
notes, bullets, actions, email narrative) comes from text.json, written fresh by the AI every run.
Usage: python3 bu_build.py <workdir>   (expects data.json, text.json, attr.json, ga4.json, style.css, config.json in workdir)
style.css = the exact <style> block of the report template (copy verbatim).
config.json = store/account identifiers (not in the repo; written by the run - see config.example.json).
"""
import json,sys,os
W=sys.argv[1] if len(sys.argv)>1 else '.'
J=lambda f:json.load(open(os.path.join(W,f),encoding='utf-8'))
D=J('data.json'); T=J('text.json'); A=J('attr.json'); G=J('ga4.json')
CSS=open(os.path.join(W,'style.css'),encoding='utf-8').read()
C=J('config.json'); SN=C['store_name']; GP=C['ga4_property']; CA=C['composio_account']; AE=C['agent_email']
CHARTJS=D.get('chartjs_src','node_modules/chart.js/dist/chart.umd.js')

def m(x,sign=False):
    s=f"₪{abs(round(x)):,}"
    if round(x)<0: return '-'+s
    return ('+'+s) if sign else s
def n(x): return f"{round(x):,}"
def pct(x): return ('+' if x>=0 else '-')+f"{abs(x):.1f}%"

days=D['days']            # [[label, gross, discounts(+), returns(+), net, orders, sessions, total_sales], ...] 7 prior days + yesterday LAST
for x in days:
    if len(x)<8: sys.exit(f'data.json days row {x[0]} has no total_sales (8th value) - ShopifyQL total_sales incl. VAT+shipping is required')
PEAK=set(D.get('peak_days',[]))
w=days[:-1]; y=days[-1]; k=len(w)
avg=dict(g=sum(x[1] for x in w)/k,d=sum(x[2] for x in w)/k,r=sum(x[3] for x in w)/k,net=sum(x[4] for x in w)/k,o=sum(x[5] for x in w)/k,s=sum(x[6] for x in w)/k,tot=sum(x[7] for x in w)/k)
avg['aov']=sum(x[1]-x[2] for x in w)/sum(x[5] for x in w); avg['cr']=sum(x[5] for x in w)/sum(x[6] for x in w)*100
Y=dict(g=y[1],d=y[2],r=y[3],net=y[4],o=y[5],s=y[6],tot=y[7],aov=(y[1]-y[2])/y[5],cr=y[5]/y[6]*100)
dl={q:(Y[q]/avg[q]-1)*100 if avg[q] else 0 for q in ['tot','net','o','aov','s','cr','r']}
AVGL=D['avg_label']       # e.g. "24-30"
json.dump(dict(avg=avg,y=Y,delta=dl),open(os.path.join(W,'computed.json'),'w'),ensure_ascii=False,indent=1)
print('deltas',{q:round(v,1) for q,v in dl.items()},'avg',{q:round(v,3) for q,v in avg.items()})

def kpi(lbl,val,q,sub,good_up=True):
    up=dl[q]>=0; cls='up' if up==good_up else 'down'
    return f'<div class="kpi"><div class="kl">{lbl}</div><div class="kv">{val}</div><div class="kd {cls}">{"▲" if up else "▼"} {pct(dl[q])} מול ממוצע</div><div class="ks">{sub}</div></div>'
kgrid=(kpi('סה״כ מכירות (כולל מע״מ)',m(Y['tot']),'tot','ממוצע '+m(avg['tot'])+' · נטו '+m(Y['net']))+kpi('הזמנות',str(Y['o']),'o','ממוצע '+str(round(avg['o'])))
 +kpi('AOV (תקן Shopify)',m(Y['aov']),'aov','ממוצע '+m(avg['aov']))+kpi('כניסות (Shopify)',n(Y['s']),'s','ממוצע '+n(avg['s']))
 +kpi('יחס המרה (הזמ׳/כניסות)',f"{Y['cr']:.3f}%",'cr',f"ממוצע {avg['cr']:.3f}%"+T.get('cr_avg_suffix',''))
 +kpi('החזרות (זיכויי מכר)',m(Y['r']),'r','ממוצע '+m(avg['r'])+T.get('ret_kpi_suffix',''),good_up=False))

def drow(x,cls=''):
    c=f' class="{cls}"' if cls else ''
    return f'<tr{c}><td>{x[0]}{" ◆" if x[0] in PEAK else " "}</td><td>{m(x[1])}</td><td>{m(x[2])}</td><td>{m(x[3])}</td><td>{m(x[4])}</td><td>{m(x[7])}</td><td>{x[5]}</td><td>{m((x[1]-x[2])/x[5])}</td><td>{n(x[6])}</td><td>{x[5]/x[6]*100:.3f}%</td></tr>'
trend=''.join(drow(x) for x in w)+drow(y,'yrow')+f'<tr class="avgrow"><td>ממוצע {AVGL}</td><td>{m(avg["g"])}</td><td>{m(avg["d"])}</td><td>{m(avg["r"])}</td><td>{m(avg["net"])}</td><td>{m(avg["tot"])}</td><td>{round(avg["o"])}</td><td>{m(avg["aov"])}</td><td>{n(avg["s"])}</td><td>{avg["cr"]:.3f}%</td></tr>'

trk=''.join(f'<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td><span class="badge {r[3].lower()}">{r[3]}</span></td><td>{r[4]}</td></tr>' for r in T['tracker'])

cats=sorted(D['categories'],key=lambda c:-c[1])   # [name, net, gross, discounts(+), orders, units]
cat_rows=''.join(f'<tr><td>{c[0]}</td><td>{m(c[1])}</td><td>{m(c[2])}</td><td>{m(c[3])}</td><td>{c[4]}</td><td>{c[5]}</td><td>{m((c[2]-c[3])/c[4]) if c[4] else "-"}</td></tr>' for c in cats)
cat_chart=[c for c in cats if c[1]>0][:12]

NR=D['new_ret']   # {"new":[orders, net, aov], "ret":[orders, net, aov]}
no=NR['new'][0]+NR['ret'][0]
nr_rows=(f'<tr><td>חדשים (first_order)</td><td>{NR["new"][0]}</td><td>{NR["new"][0]/no*100:.1f}%</td><td>{m(NR["new"][1])}</td><td>{m(NR["new"][2])}</td></tr>'
         f'<tr><td>חוזרים</td><td>{NR["ret"][0]}</td><td>{NR["ret"][0]/no*100:.1f}%</td><td>{m(NR["ret"][1])}</td><td>{m(NR["ret"][2])}</td></tr>')

att=A['att']; dsorted=sorted(att,key=lambda a:-a['d'])
att_rows=''.join(f'<tr><td>{a["ch"]}</td><td>{a["fo"]}</td><td>{m(a["fr"])}</td><td>{a["fp"]:.1f}%</td><td>{a["lo"]}</td><td>{m(a["lr"])}</td><td>{a["lp"]:.1f}%</td><td>{m(a["d"],sign=True) if round(a["d"]) else "+₪0"}</td></tr>' for a in att)
gd=Y['g']-Y['d']
assert A['N']==Y['o'], f"CENSUS MISMATCH: attribution N={A['N']} vs ShopifyQL orders={Y['o']} - STOP"

items=G['items']; top12=items[:12]
ga_rows=''.join(f'<tr><td>{i[0]}</td><td>{i[1]}</td><td>{i[2]}</td><td>{i[3]}</td><td>{m(i[4])}</td><td>{round(i[2]/i[1]*100)}%</td></tr>' for i in top12)
zero=sorted([i for i in items[:40] if i[3]==0],key=lambda i:-i[1])
z_rows=''.join(f'<tr><td>{i[0]}</td><td>{i[1]}</td><td>{i[2]}</td><td>{i[3]}</td></tr>' for i in zero)
GT=G['totals']

anoms=''.join(f'<div class="anom">{a}</div>' for a in T['anomalies'])
acts=''.join(f'<div class="anom"><span class="badge {p.lower()}">{p}</span> {h}</div>' for p,h in T['actions'])
bullets=''.join(f'<li>{b}</li>' for b in T['attr_bullets'])
F=D['funnel']

charts=dict(net=dict(labels=[x[0] for x in days],net=[round(x[4]) for x in days],ret=[round(x[3]) for x in days]),
 ord=dict(labels=[x[0] for x in days],o=[x[5] for x in days],aov=[round((x[1]-x[2])/x[5]) for x in days]),
 funnel=F,cat=dict(labels=[c[0] for c in cat_chart],v=[round(c[1]) for c in cat_chart]),nr=[NR['new'][0],NR['ret'][0]],
 ft=dict(labels=[a['ch'] for a in att if a['fr']>0],v=[round(a['fr']) for a in att if a['fr']>0]),
 lt=dict(labels=[a['ch'] for a in att if a['lr']>0],v=[round(a['lr']) for a in att if a['lr']>0]),
 delta=dict(labels=[a['ch'] for a in dsorted],v=[round(a['d']) for a in dsorted]),
 ga4=dict(labels=[i[0] for i in top12],views=[i[1] for i in top12],purch=[i[3] for i in top12]))
yi=len(days)-1
JS=f'''const D={json.dumps(charts,ensure_ascii=False)};
Chart.defaults.color='#9aa7c2';Chart.defaults.borderColor='#2a3550';Chart.defaults.font.family="'Segoe UI',Arial,sans-serif";Chart.defaults.animation=false;
const P=['#8b5cf6','#34d399','#60a5fa','#fbbf24','#f87171','#22d3ee','#f472b6','#a3e635','#fb923c','#c084fc','#94a3b8','#2dd4bf','#e879f9','#facc15'];
new Chart(c_net,{{type:'bar',data:{{labels:D.net.labels,datasets:[{{type:'bar',label:'נטו ₪',data:D.net.net,backgroundColor:D.net.labels.map((l,i)=>i=={yi}?'#34d399':'#8b5cf6'),yAxisID:'y',order:2}},{{type:'line',label:'החזרות ₪',data:D.net.ret,borderColor:'#f87171',backgroundColor:'#f87171',yAxisID:'y1',order:1,tension:.3}}]}},options:{{maintainAspectRatio:true,aspectRatio:1.6,scales:{{y:{{beginAtZero:true}},y1:{{beginAtZero:true,position:'right',grid:{{drawOnChartArea:false}}}}}}}}}});
new Chart(c_ord,{{type:'bar',data:{{labels:D.ord.labels,datasets:[{{type:'bar',label:'הזמנות',data:D.ord.o,backgroundColor:D.ord.labels.map((l,i)=>i=={yi}?'#34d399':'#60a5fa'),yAxisID:'y',order:2}},{{type:'line',label:'AOV ₪',data:D.ord.aov,borderColor:'#fbbf24',backgroundColor:'#fbbf24',yAxisID:'y1',order:1,tension:.3}}]}},options:{{maintainAspectRatio:true,aspectRatio:1.6,scales:{{y:{{beginAtZero:true}},y1:{{position:'right',grid:{{drawOnChartArea:false}}}}}}}}}});
new Chart(c_funnel,{{type:'bar',data:{{labels:['כניסות','הוספה לסל','צ׳קאאוט','רכישה'],datasets:[{{label:'סשנים',data:D.funnel,backgroundColor:['#8b5cf6','#60a5fa','#fbbf24','#34d399']}}]}},options:{{maintainAspectRatio:true,aspectRatio:2.4,plugins:{{legend:{{display:false}}}}}}}});
new Chart(c_cat,{{type:'bar',data:{{labels:D.cat.labels,datasets:[{{label:'נטו ₪',data:D.cat.v,backgroundColor:'#8b5cf6'}}]}},options:{{maintainAspectRatio:true,aspectRatio:2.2,plugins:{{legend:{{display:false}}}},scales:{{x:{{ticks:{{maxRotation:60,minRotation:45,autoSkip:false}}}},y:{{beginAtZero:true}}}}}}}});
new Chart(c_nr,{{type:'doughnut',data:{{labels:['חדשים','חוזרים'],datasets:[{{data:D.nr,backgroundColor:['#34d399','#8b5cf6'],borderColor:'#141b2d'}}]}},options:{{maintainAspectRatio:true,aspectRatio:1.6}}}});
new Chart(c_ft,{{type:'doughnut',data:{{labels:D.ft.labels,datasets:[{{data:D.ft.v,backgroundColor:P,borderColor:'#141b2d'}}]}},options:{{maintainAspectRatio:true,aspectRatio:1.3,plugins:{{legend:{{position:'bottom',labels:{{boxWidth:10,font:{{size:10}}}}}}}}}}}});
new Chart(c_lt,{{type:'doughnut',data:{{labels:D.lt.labels,datasets:[{{data:D.lt.v,backgroundColor:P,borderColor:'#141b2d'}}]}},options:{{maintainAspectRatio:true,aspectRatio:1.3,plugins:{{legend:{{position:'bottom',labels:{{boxWidth:10,font:{{size:10}}}}}}}}}}}});
new Chart(c_delta,{{type:'bar',data:{{labels:D.delta.labels,datasets:[{{label:'Δ ₪',data:D.delta.v,backgroundColor:D.delta.v.map(v=>v>=0?'#34d399':'#f87171')}}]}},options:{{maintainAspectRatio:true,aspectRatio:2.2,plugins:{{legend:{{display:false}}}},scales:{{x:{{ticks:{{maxRotation:60,minRotation:45,autoSkip:false}}}}}}}}}});
new Chart(c_ga4,{{type:'bar',data:{{labels:D.ga4.labels,datasets:[{{label:'צפיות',data:D.ga4.views,backgroundColor:'#8b5cf6'}},{{label:'רכישות',data:D.ga4.purch,backgroundColor:'#34d399'}}]}},options:{{maintainAspectRatio:true,aspectRatio:2.0,scales:{{x:{{ticks:{{maxRotation:60,minRotation:45,autoSkip:false}}}},y:{{beginAtZero:true}}}}}}}});'''

RD=D['report_date']; L=D['window_label']
html=f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SN} · דוח יומי {RD}</title>
<style>
{CSS}</style>
<script src="{CHARTJS}"></script>
</head>
<body>
<div class="wrap">
<h1>🛍️ {SN} - דוח יומי</h1>
<div class="sub">יום {D["weekday"]} · {RD} (שעון חנות IST) · מקור אמת: Shopify Plus Analytics (ShopifyQL + Admin GraphQL) · GA4 משלים · הופק {D["generated"]} ע״י ליה 🤖, עוזרת ה-AI של אלעד כהן</div>

<div class="exec">
<b>⭐ סיכום מנהלים - {T["exec_title"]}</b>
{T["exec_body"]}
</div>

<h2>📊 מדדי מפתח - אתמול מול ממוצע 7 ימים ({D["avg_range"]})</h2>
<div class="kgrid">{kgrid}</div>
<div class="note">{T["kpi_note"]}</div>

<h2>🚨 אנומליות וקריאה נכונה</h2>
{anoms}

<h2>📈 מגמת 7 ימים ({L})</h2>
<div class="twocol">
<div class="chartbox"><h3>מכירות נטו (עמודות) מול החזרות (קו) · ₪</h3><canvas id="c_net"></canvas></div>
<div class="chartbox"><h3>הזמנות (עמודות) מול AOV (קו) · ₪</h3><canvas id="c_ord"></canvas></div>
</div>
<div class="panel" style="padding:8px">
<table>
<tr><th>תאריך</th><th>ברוטו ₪</th><th>הנחות ₪</th><th>החזרות ₪</th><th>נטו ₪</th><th>סה״כ ₪</th><th>הזמנות</th><th>AOV ₪</th><th>כניסות</th><th>המרה %</th></tr>
{trend}
</table>
</div>
<div class="note">{T["trend_note"]}</div>

<h2>🧭 מעקב רציפות (Continuity Tracker)</h2>
<div class="panel" style="padding:8px">
<table>
<tr><th>חוט מתמשך</th><th>מגמה שבועית</th><th>ערך אתמול</th><th>עדיפות</th><th>הערכה</th></tr>
{trk}
</table>
</div>

<h2>🪜 משפך המרה (Shopify, אתמול)</h2>
<div class="chartbox"><h3>מכניסות ועד רכישה · מספר סשנים</h3><canvas id="c_funnel"></canvas></div>
<div class="note">{T["funnel_note"]}</div>

<h2>🏷️ מכירות לפי קטגוריה (product_type)</h2>
<div class="chartbox"><h3>מכירות נטו לפי קטגוריה · ₪ (בסיס תקן Shopify)</h3><canvas id="c_cat"></canvas></div>
<div class="panel" style="padding:8px">
<table>
<tr><th>קטגוריה</th><th>נטו ₪</th><th>ברוטו ₪</th><th>הנחות ₪</th><th>הזמנות</th><th>יחידות</th><th>AOV ₪</th></tr>
{cat_rows}
</table>
</div>
<div class="note">{T["cat_note"]}</div>

<h2>🛠️ תפוקת שירות: החלפות/החזרות (KPI תפעולי, לא מכירות)</h2>
<div class="panel">{T["service_panel"]}</div>

<h2>👥 לקוחות חדשים מול חוזרים</h2>
<div class="twocol">
<div class="chartbox"><h3>נתח הזמנות · חדשים מול חוזרים</h3><canvas id="c_nr"></canvas></div>
<div class="panel" style="padding:8px">
<table>
<tr><th>סגמנט</th><th>הזמנות</th><th>נתח</th><th>מכירות נטו</th><th>AOV (תקן)</th></tr>
{nr_rows}
</table>
</div>
</div>
<div class="note">{T["nr_note"]}</div>

<h2>🧭 Marketing Attribution - מסע מלא</h2>
<div class="hl">מבוסס על <b>מפקד מלא של N={A["N"]} הזמנות</b> שעובדו אתמול (אזור זמן החנות) - <b>תואם במדויק לספירת ההזמנות בדוח הראשי ({Y["o"]})</b>. {D.get("no_journey",0)} הזמנות ללא נתוני מסע. ⚠️ סכומי ההכנסה בסעיף זה על בסיס <b>GraphQL totalPriceSet (כולל משלוח+מע״מ, סה״כ {m(A["total"])})</b> - שונה מבסיס ה-AOV התקן של הדוח הראשי ({m(gd)}), ולכן גבוה בכ-{A["total"]/gd:.2f}×. יחסי הערוצים תקפים.</div>
<div class="twocol">
<div class="chartbox"><h3>First-Touch - הכנסה לפי ערוץ</h3><canvas id="c_ft"></canvas></div>
<div class="chartbox"><h3>Last-Touch - הכנסה לפי ערוץ</h3><canvas id="c_lt"></canvas></div>
</div>
<div class="chartbox"><h3>Δ הכנסה (First-Touch - Last-Touch) · ירוק = מאבד קרדיט ב-LT · אדום = מקבל עודף</h3><canvas id="c_delta"></canvas></div>
<div class="panel" style="padding:8px">
<table>
<tr><th>ערוץ</th><th>FT הזמ׳</th><th>FT הכנסה</th><th>FT %</th><th>LT הזמ׳</th><th>LT הכנסה</th><th>LT %</th><th>Δ הכנסה</th></tr>
{att_rows}
</table>
</div>
<ul>
{bullets}
</ul>
<div class="note">🔁 <b>{A["re_n"]} הזמנות ({m(A["re_amt"])})</b> שהמגע שלהן נבלע בדומייני מעבר טכניים (התחברות run.app / צ׳קאאוט shopify.com / תשלום payplus) נזקפו מחדש אוטומטית למקור האמיתי במסע (בעיקר אורגני Google / Meta / Flashy). הזיקוף-מחדש אינו משנה את מפקד ההזמנות ({A["N"]}) או סך ההכנסה.</div>

<h2>🔎 GA4 - מוצרים עם צפיות גבוהות והמרה נמוכה</h2>
<div class="note">נתוני התנהגות מ-Google Analytics 4 (נכס {GP}, חשבון Composio "{CA}") - <b>משלים</b> ל-Shopify, לא מחליף. צפיות עמודים: {n(GT["screenPageViews"])} · הוספות-לסל: {n(GT["addToCarts"])} · סשנים GA4: {n(GT["sessions"])} (מול {Y["o"]} הזמנות ו-{n(Y["s"])} כניסות Shopify - GA4 מודד נמוך יותר, פער מדידה רגיל).</div>
<div class="chartbox"><h3>Top 12 פריטים לפי צפיות · צפיות (סגול) מול רכישות (ירוק)</h3><canvas id="c_ga4"></canvas></div>
<div class="panel" style="padding:8px">
<table>
<tr><th>פריט</th><th>צפיות</th><th>הוספות-לסל</th><th>רכישות</th><th>הכנסת פריט</th><th>צפייה→סל %</th></tr>
{ga_rows}
</table>
</div>
<div class="panel">
<b>🚩 צפיות גבוהות / 0 רכישות (מועמדי נטישת-סל ברמת פריט):</b>
<table style="margin-top:8px">
<tr><th>פריט</th><th>צפיות</th><th>הוספות-לסל</th><th>רכישות</th></tr>
{z_rows}
</table>
<div class="note" style="margin-top:8px">{T["ga4_zero_note"]}</div>
</div>

<h2>✅ פעולות מתועדפות (Action Items)</h2>
{acts}

<div class="foot">
דוח אוטומטי · מקור אמת Shopify Plus (ShopifyQL + Admin GraphQL, מפקד מלא N={A["N"]}) · GA4 משלים (נכס {GP}) · הופק ע״י ליה 🤖, עוזרת ה-AI של אלעד כהן, עבור {SN}. כל ה-AOV בבסיס תקן Shopify פרט לסעיף האטריבוציה (GraphQL totalPrice).
</div>
</div>
<script>
{JS}
</script>
</body>
</html>
'''
open(os.path.join(W,'live.html'),'w',encoding='utf-8').write(html)

# ---------- email body (email template structure) ----------
TD='padding:6px 9px;border:1px solid #ddd'; TH='padding:7px 9px;text-align:right;border:1px solid #2a3550'
def tr(c,st='background:#ffffff'): return f'<tr style="{st}">'+''.join(f'<td style="{TD}">{x}</td>' for x in c)+'</tr>'
def ek(name,val,q,good_up=True):
    good=(dl[q]>=0)==good_up; mark=T.get('email_kpi_marks',{}).get(q,'')
    return f'<tr><td style="{TD}">{name}</td><td style="{TD}">{val}</td><td style="{TD};color:{"#1e8449" if good else "#c0392b"}">{pct(dl[q]) if q!="r" else ("+" if dl[q]>=0 else "-")+str(abs(round(dl[q])))+"%"}{mark}</td></tr>'
ekp=(ek('סה״כ מכירות (כולל מע״מ)',m(Y['tot']),'tot')+ek('מכירות נטו',m(Y['net']),'net')+ek('הזמנות',str(Y['o']),'o')+ek('AOV (תקן Shopify)',m(Y['aov']),'aov')+ek('כניסות',n(Y['s']),'s')
     +ek('יחס המרה',f"{Y['cr']:.3f}%",'cr')+ek('החזרות',m(Y['r']),'r',good_up=False))
last5=days[-6:-1]
e5=''.join(tr((x[0]+(' ◆' if x[0] in PEAK else ''),m(x[7]),m(x[4]),x[5],m((x[1]-x[2])/x[5]),n(x[6]),f"{x[5]/x[6]*100:.3f}%")) for x in last5)
e5+=tr((y[0],m(y[7]),m(y[4]),y[5],m(Y['aov']),n(y[6]),f"{Y['cr']:.3f}%"),'background:#eafbea;font-weight:bold')
e5+=tr((f'ממוצע {AVGL}',m(avg['tot']),m(avg['net']),round(avg['o']),m(avg['aov']),n(avg['s']),f"{avg['cr']:.3f}%"),'background:#f3ecff;font-weight:bold')
SIG='<table dir="rtl" role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin-top:28px;border-top:1px solid #E3E6EA;"><tr><td style="padding:14px 0 0 16px;vertical-align:middle;"><img src="cid:lia-mark" width="52" height="52" alt="ליה" style="display:block;border:0;"></td><td style="padding-top:14px;vertical-align:middle;text-align:right;font-family:Arial,Helvetica,sans-serif;"><div style="font-size:15px;font-weight:bold;color:#232F3E;line-height:1.4;">ליה</div><div style="font-size:13px;color:#5A6470;line-height:1.4;">עוזרת ה-AI של אלעד כהן</div><div style="font-size:12px;line-height:1.4;text-align:right;"><a href="mailto:'+AE+'" style="color:#05A0D1;text-decoration:none;">'+AE+'</a></div></td></tr></table>'
email=f'''<div dir="rtl" lang="he" style="text-align:right">
<div style="background:#fff8d6;border:1px solid #e3cf57;border-radius:8px;padding:12px 14px;margin-bottom:16px;font-size:14px;color:#5b4a00">
<p style="margin:0 0 8px"><strong>כדי לראות את כל הנתונים באופן ויזואלי ובצורה נוחה פתחו את קובץ ה HTML המצורף 📎</strong></p>
<p style="margin:0">📩 שאלות והבהרות? אפשר להשיב למייל הזה - אני (ליה, עוזרת ה-AI של אלעד) או אלעד נחזור אליכם עם תשובה על כל שאלה לגבי הנתונים, האטריבוציה, או ההמלצות בדוח.</p>
</div>

<h2 style="font-size:19px;margin:0 0 4px;color:#1b2439">🛍️ {SN} - דוח יומי {RD}</h2>
<p style="color:#666;font-size:13px;margin:0 0 14px">יום {D["weekday"]} · שעון חנות IST · מקור אמת: Shopify Plus (ShopifyQL + Admin GraphQL) · GA4 משלים</p>

<p style="font-size:15px;line-height:1.7"><strong>תקציר:</strong> {T["email_summary"]}</p>

<h3 style="font-size:15px;margin:18px 0 8px;color:#1b2439">מדדי מפתח - אתמול מול ממוצע 7 ימים</h3>
<table style="border-collapse:collapse;font-size:13px;width:100%;max-width:560px">
<tr style="background:#1b2439;color:#fff"><th style="{TH}">מדד</th><th style="{TH}">אתמול</th><th style="{TH}">מול ממוצע</th></tr>
{ekp}
</table>
<p style="color:#888;font-size:12px;margin:6px 0 0">{T["email_kpi_footnote"]}</p>

<h3 style="font-size:15px;margin:18px 0 8px;color:#1b2439">מגמת 7 ימים (5 ימים אחרונים + ממוצע)</h3>
<table style="border-collapse:collapse;font-size:13px;width:100%;max-width:620px">
<tr style="background:#1b2439;color:#fff"><th style="{TH}">תאריך</th><th style="{TH}">סה״כ</th><th style="{TH}">נטו</th><th style="{TH}">הזמנות</th><th style="{TH}">AOV</th><th style="{TH}">כניסות</th><th style="{TH}">המרה</th></tr>
{e5}
</table>

<h3 style="font-size:15px;margin:18px 0 8px;color:#1b2439">מעקב רציפות - חוטים פתוחים</h3>
<p style="font-size:14px;line-height:1.7;margin:0">{T["email_threads"]}</p>

<p style="font-size:14px;line-height:1.7;margin:16px 0 0"><strong>אטריבוציה (מפקד מלא N={A["N"]}):</strong> {T["email_attr"]}</p>

{SIG}
</div>
'''
open(os.path.join(W,'email_body.html'),'w',encoding='utf-8').write(email)
for name,txt in (('report',html),('email',email),('subject',T['subject'])):
    for bad in ('—','–','−','Dana','Q-Biz','q-biz'):
        assert bad not in txt, f'forbidden "{bad}" in {name}'
print('built live.html',len(html),'email_body.html',len(email))
