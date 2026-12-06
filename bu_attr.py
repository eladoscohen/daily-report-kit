"""Daily report - attribution census aggregation.
Input: one or more compact order files (only orders INSIDE the store-TZ window), one order per line:
  NAME|TAGS|TOTAL|FIRST_SRC FIRST_UTM|LAST_SRC LAST_UTM
  TAGS: '-' or any of F (first_order), R (return-fee), X (exchange), e.g. 'XR'
  SRC codes: G=Google D=direct U=an unknown source IG=Instagram FB=Facebook FBC=https://facebook.com/
             AFB=android-app://m.facebook.com/ RUN=*.run.app SHOP=shopify.com PAY=payplus
             GM=android-app://com.google.android.gm/ GQS=android-app://...googlequicksearchbox/ EM=email
             or any other raw host (e.g. mail.walla.co.il) -> treated as Other(<host>) unless a UTM matches
  UTM codes: -=none fc=facebook/cpc fp=facebook/paid f-=facebook/(none) gps=google/product_sync gc=google/cpc
             fs=flashyapp/sms fe=flashyapp/email fw=flashyapp/whatsapp st=sms/text igs=ig/social jm=judgeme/email
             or raw 'source/medium'
  An empty journey field (or '-' or 'NJ') = the order has no journey data -> counted in the 'No journey data' bucket,
  so the census N and total still match the order count.
Usage: python3 bu_attr.py out.json orders1.txt [orders2.txt ...]
"""
import json,sys
from collections import defaultdict
UTM={'fc':('facebook','cpc'),'fp':('facebook','paid'),'f-':('facebook',None),'gps':('google','product_sync'),'gc':('google','cpc'),
     'fs':('flashyapp','sms'),'fe':('flashyapp','email'),'fw':('flashyapp','whatsapp'),'st':('sms','text'),'igs':('ig','social'),'jm':('judgeme','email'),'-':(None,None)}
SRC={'G':'google','GQS':'google','D':'direct','U':'unknown','IG':'instagram','FB':'facebook','FBC':'facebook','AFB':'facebook',
     'RUN':'run.app','SHOP':'shopify.com','PAY':'payplus','GM':'android-app gm','EM':'email'}
def utm(c):
    if c in UTM: return UTM[c]
    s,_,m=c.partition('/'); return (s or None, m or None)
NOJ='No journey data'
def bucket(v):
    if not v or v[0] in ('-','NJ'): return NOJ
    s=SRC.get(v[0],v[0].lower()); us,um=utm(v[1] if len(v)>1 else '-')
    if us in('flashyapp','flashy') and um=='sms': return 'SMS (Flashy)'
    if us in('flashyapp','flashy'): return 'Email (Flashy)'
    if us in('back-in-stock','sms'): return 'SMS (Flashy)'
    if 'flashy' in s: return 'Email (Flashy)'
    if us=='humanz' or 'humanz' in s: return 'Influencer (Humanz)'
    if us in('facebook','fb') and um in('cpc','paid'): return 'Paid Social (Meta)'
    if us=='google' and um in('cpc','product_sync'): return 'Paid Search (Google)'
    if us in('instagram','ig') and um in('bio','social'): return 'Organic Social (Instagram)'
    if us=='facebook' and um=='bio': return 'Organic Social (Facebook)'
    if us=='buyme' or 'buyme' in s: return 'Referral (BuyMe)'
    if 'icoupons' in s: return 'Referral (iCoupons)'
    if s=='android-app gm' and not us: return 'Email (Gmail, no UTM)'
    if s=='google': return 'Organic Search (Google)'
    if s=='facebook' or us=='facebook': return 'Organic Social (Facebook)'
    if s=='instagram': return 'Organic Social (Instagram)'
    if s=='direct': return 'Direct'
    if s=='unknown' and not us: return 'Unknown'
    if any(k in s for k in('run.app','shopify.com','payplus')): return 'PASS'
    return 'Other (%s)'%(us or s)
def main(out,files):
    rows=[]
    for f in files:
        for ln in open(f,encoding='utf-8'):
            ln=ln.strip()
            if not ln: continue
            p=ln.split('|')
            assert 3<=len(p)<=5,'bad line: '+ln
            p+=['']*(5-len(p)); n,t,a,fv,lv=p; rows.append(dict(name=n,tags=t,amt=float(a),fv=fv.split(),lv=lv.split()))
    names=[r['name'] for r in rows]; assert len(names)==len(set(names)),'duplicate orders'
    ft=defaultdict(lambda:[0,0.0]); lt=defaultdict(lambda:[0,0.0]); re_n=0; re_a=0.0
    for r in rows:
        f=bucket(r['fv']); l=bucket(r['lv'])
        f2=f if f!='PASS' else (l if l!='PASS' else 'Unknown'); l2=l if l!='PASS' else (f if f!='PASS' else 'Unknown')
        if 'PASS' in (f,l): re_n+=1; re_a+=r['amt']
        ft[f2][0]+=1; ft[f2][1]+=r['amt']; lt[l2][0]+=1; lt[l2][1]+=r['amt']
    tot=sum(r['amt'] for r in rows)
    att=[]
    for c in sorted(set(ft)|set(lt),key=lambda c:-(ft[c][1]+lt[c][1])):
        a=dict(ch=c,fo=ft[c][0],fr=ft[c][1],lo=lt[c][0],lr=lt[c][1]); a['fp']=a['fr']/tot*100; a['lp']=a['lr']/tot*100; a['d']=a['fr']-a['lr']; att.append(a)
        print(f"{c:28s} FT {a['fo']:4d} {a['fr']:9.0f} {a['fp']:5.1f}%  LT {a['lo']:4d} {a['lr']:9.0f} {a['lp']:5.1f}%  D {a['d']:+8.0f}")
    fo=[r for r in rows if 'F' in r['tags']]
    fee20=[r['name'] for r in rows if r['amt']==20 and 'R' not in r['tags']]
    noj=[r['name'] for r in rows if bucket(r['fv'])==NOJ or bucket(r['lv'])==NOJ]
    res=dict(att=att,total=tot,re_n=re_n,re_amt=re_a,N=len(rows),no_journey=noj,fo_n=len(fo),fo_amt=sum(r['amt'] for r in fo),
             fee_orders=[r['name'] for r in rows if 'R' in r['tags']],untagged_20=fee20)
    json.dump(res,open(out,'w'),ensure_ascii=False,indent=1)
    print('N',len(rows),'total',round(tot,2),'reattributed',re_n,round(re_a),'first_order',len(fo),'R-tagged',len(res['fee_orders']),'untagged ₪20 (check line items):',fee20,'no journey data:',noj)
if __name__=='__main__': main(sys.argv[1],sys.argv[2:])
