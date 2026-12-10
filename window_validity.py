#!/usr/bin/env python3
"""Validity-period mix of precertificate entries logged in a fixed UTC window, across paired
temporal shards of two public RFC 6962 logs. Read-only get-sth/get-entries; sequential; paced.
Needs: pip install cryptography.  CT logs are append-only, so the same window re-fetches identically.
Usage: python3 window_validity.py [CHUNKS=5] [CHUNK_SIZE=200]"""
import base64, json, struct, sys, time, urllib.request, datetime, collections
from cryptography import x509
from cryptography.hazmat.primitives import hashes
T0 = int(datetime.datetime(2026,12,10,18,0,0,tzinfo=datetime.timezone.utc).timestamp()*1000)
T1 = T0 + 10*60*1000
CH = int(sys.argv[1]) if len(sys.argv)>1 else 5
CS = int(sys.argv[2]) if len(sys.argv)>2 else 200
SHARDS = {
 "Sectigo Elephant2026h2": "https://elephant2026h2.ct.sectigo.com/",
 "Sectigo Elephant2027h1": "https://elephant2027h1.ct.sectigo.com/",
 "DigiCert Wyvern2026h2": "https://wyvern.ct.digicert.com/2026h2/",
 "DigiCert Wyvern2027h1": "https://wyvern.ct.digicert.com/2027h1/",
}
def get(u):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"ct-sample/0.1 (research)"}), timeout=30))
        except Exception as e: err=e; time.sleep(2+i*2)
    raise err
def entries(base, a, b):
    out=[]
    while a<=b:
        es=get(f"{base}ct/v1/get-entries?start={a}&end={b}")["entries"]
        if not es: break
        out+=es; a+=len(es); time.sleep(0.4)
    return out
def ts(e): return struct.unpack(">Q", base64.b64decode(e["leaf_input"])[2:10])[0]
def first_at_or_after(base, size, t):
    lo, hi = 0, size  # first index with ts>=t
    while lo<hi:
        mid=(lo+hi)//2
        if ts(get(f"{base}ct/v1/get-entries?start={mid}&end={mid}")["entries"][0])>=t: hi=mid
        else: lo=mid+1
        time.sleep(0.2)
    return lo
res={}; rows=[]
for name, base in SHARDS.items():
    size=get(base+"ct/v1/get-sth")["tree_size"]
    a=first_at_or_after(base,size,T0); b=first_at_or_after(base,size,T1)
    n=b-a; print(f"{name}: window [{a},{b}) = {n} entries", file=sys.stderr)
    res[name]=dict(start=a,end=b,count=n,sampled=0,precerts=0,buckets=collections.Counter())
    if n==0: continue
    for k in range(CH):
        s=a+(n*k)//CH; e=min(s+CS,b)-1
        for j,en in enumerate(entries(base,s,e)):
            leaf=base64.b64decode(en["leaf_input"]); extra=base64.b64decode(en["extra_data"])
            res[name]["sampled"]+=1
            if struct.unpack(">H",leaf[10:12])[0]!=1: continue
            l=int.from_bytes(extra[0:3],"big"); c=x509.load_der_x509_certificate(extra[3:3+l])
            d=(c.not_valid_after_utc-c.not_valid_before_utc).total_seconds()/86400
            bk="<=7d" if d<=7 else "<=47.5d" if d<=47.5 else "<=100d" if d<=100 else "<=200d" if d<=200.0001 else ">200d"
            res[name]["precerts"]+=1; res[name]["buckets"][bk]+=1
            rows.append(dict(shard=name,index=s+j,days=round(d,4),nb=c.not_valid_before_utc.isoformat(),issuer=c.issuer.rfc4514_string()[:70],sha256=c.fingerprint(hashes.SHA256()).hex()))
json.dump(rows,open("window_rows.json","w"))
json.dump({n_:{k:r[k] for k in ("start","end","count","sampled","precerts")} for n_,r in res.items()},open("window_shards.json","w"),indent=1)
# weight each shard's sample by that shard's window entry count
tot=collections.Counter(); W=0
for n_,r in res.items():
    print(n_, {k:r[k] for k in("start","end","count","sampled","precerts")}, dict(r["buckets"]))
    if r["precerts"]:
        w=r["count"]/r["sampled"]  # scale sampled entries up to window population
        for k,v in r["buckets"].items(): tot[k]+=v*w
        W+=r["precerts"]*w
print("weighted precert-entry share by validity bucket:", {k:round(100*v/W,1) for k,v in tot.items()}, "weighted precert entries ~", round(W))
print("any >200d:", [r for r in rows if r["days"]>200.0001][:10])
