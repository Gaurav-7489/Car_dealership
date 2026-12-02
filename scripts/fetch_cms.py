"""Download every .framercms CMS file referenced by the mirrored modules (some load only on interaction).

usage: python3 fetch_cms.py OUT_DIR
"""
import os, re, sys, urllib.request
OUT=sys.argv[1]; A,B=b"https://framerusercontent.com/", b"/assets/framerusercontent.com/"
pat=re.compile(r"new URL\(`\./([^`]+\.framercms)`,`/assets/framerusercontent\.com/modules/([^`]+)/[^/`]+\.js`\)")
need=set()
for root,_,fs in os.walk(os.path.join(OUT,'assets')):
    for f in fs:
        if f.endswith('.mjs'):
            for name,d in pat.findall(open(os.path.join(root,f),encoding='utf-8',errors='replace').read()):
                need.add(f"cms/{d}/{name}")
got=0
for rel in sorted(need):
    dest=os.path.join(OUT,'assets/framerusercontent.com',rel)
    if os.path.exists(dest): continue
    data=urllib.request.urlopen(urllib.request.Request("https://framerusercontent.com/"+rel,headers={"User-Agent":"Mozilla/5.0"}),timeout=60).read()
    os.makedirs(os.path.dirname(dest),exist_ok=True); open(dest,'wb').write(data.replace(A,B)); got+=1
    for u in set(re.findall(rb"https://framerusercontent\.com/images/[A-Za-z0-9._-]+",data)):
        d2=os.path.join(OUT,'assets/framerusercontent.com/images',u.decode().rsplit('/',1)[1])
        if not os.path.exists(d2): open(d2,'wb').write(urllib.request.urlopen(u.decode(),timeout=60).read()); print('img',u.decode())
print('cms referenced:',len(need),'newly downloaded:',got)
