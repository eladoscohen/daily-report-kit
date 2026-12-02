"""Daily report - send via the Make webhook (-> Resend). Dry-run by default; pass SEND to post (exactly once per run).
Usage:
  report : python3 -I bu_send.py <workdir> report <YYYY-MM-DD> "<subject>" <to1,to2,...> [<cc1,...>] [SEND]
  alert  : python3 -I bu_send.py <workdir> alert  -            "<subject>" <alert_email> - [SEND]   (body from <workdir>/alert_body.html)
Needs <workdir>/config.json (see config.example.json; NOT in the repo), <workdir>/hook.txt = the Make webhook URL (from the prompt doc, NOT in the repo) and <workdir>/lia.b64 = the LIA_MARK_PNG_BASE64 string from the prompt doc (one line).
"""
import json,base64,sys,os,urllib.request,urllib.error
W,kind,DATE,subj,to=sys.argv[1:6]; rest=sys.argv[6:]
send='SEND' in rest; rest=[r for r in rest if r!='SEND']; cc=[c for c in (rest[0].split(',') if rest and rest[0]!='-' else []) if c]
to=[t for t in to.split(',') if t]
for bad in ('—','–','−'): assert bad not in subj, 'forbidden dash in subject'
lia=open(os.path.join(W,'lia.b64')).read().strip()
C=json.load(open(os.path.join(W,'config.json'),encoding='utf-8'))
HOOK=open(os.path.join(W,'hook.txt')).read().strip()  # the Make webhook URL from the prompt doc; never committed
body=open(os.path.join(W,'email_body.html' if kind=='report' else 'alert_body.html'),encoding='utf-8').read()
att=[{"filename":"lia-mark.png","content":lia,"content_id":"lia-mark"}]
if kind=='report':
    f=os.path.join(W,f"{C['report_file_prefix']}-{DATE}.html")
    att.insert(0,{"filename":os.path.basename(f),"content":base64.b64encode(open(f,'rb').read()).decode()})
else:
    assert to==[C['alert_email']] and not cc, 'alerts go to the alert_email address ONLY'
p={"from":C['from_header'],"to":to,"subject":subj,"html":body,"attachments":att}
if cc: p["cc"]=cc
print('to',to,'cc',cc,'subject',subj,'bytes',len(json.dumps(p)))
if not send: print('DRY RUN - not sent'); sys.exit(0)
req=urllib.request.Request(HOOK,data=json.dumps(p).encode('utf-8'),headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
try:
    with urllib.request.urlopen(req,timeout=120) as r: print('STATUS',r.status,r.read()[:300].decode('utf-8','replace'))
except urllib.error.HTTPError as e: print('STATUS',e.code,e.read()[:300].decode('utf-8','replace')); sys.exit(1)
