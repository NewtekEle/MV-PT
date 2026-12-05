import os,json,urllib.request,urllib.parse,sys
sys.stdout.reconfigure(encoding="utf-8")
S=os.environ["NEWTEK_SITE"].rstrip("/")
H={"Authorization":"token %s:%s"%(os.environ["NEWTEK_API_KEY"].strip(),os.environ["NEWTEK_API_SECRET"].strip()),"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) newtek-deploy/1.0","Accept":"application/json","Content-Type":"application/json"}
def call(p,q=None,data=None,method=None):
    u=S+urllib.parse.quote(p)+("?"+urllib.parse.urlencode(q) if q else "")
    b=json.dumps(data).encode() if data is not None else None
    r=urllib.request.urlopen(urllib.request.Request(u,data=b,headers=H,method=method or ("POST" if b else "GET")),timeout=300)
    return json.loads(r.read())
def lst(dt,filters=None,fields=None,limit=50,**kw):
    q={"filters":json.dumps(filters or []),"fields":json.dumps(fields or ["name"]),"limit_page_length":limit}
    q.update(kw); return call("/api/resource/"+dt,q)["data"]
