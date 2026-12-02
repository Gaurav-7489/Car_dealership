"""Post-process a mirrored Framer site so it runs from any static host.

usage: python3 finalize.py OUT_DIR
"""
import os, re, sys

OUT = sys.argv[1]
A, B = b"https://framerusercontent.com/", b"/assets/framerusercontent.com/"
assert len(A) == len(B)  # same length keeps byte offsets in CMS files intact

# 1. CMS binaries: point embedded image URLs at local copies.
for root, _, files in os.walk(os.path.join(OUT, "assets")):
    for fn in files:
        p = os.path.join(root, fn)
        if fn.endswith(".framercms"):
            d = open(p, "rb").read()
            if A in d:
                open(p, "wb").write(d.replace(A, B))
        # 2. Disable the Framer editor bar (only works on framer.app).
        if fn.startswith("script_main") and fn.endswith(".mjs"):
            s = open(p, encoding="utf-8").read()
            s = s.replace("await import(`https://framer.com/edit/init.mjs`)",
                          "await Promise.resolve({createEditorBar:()=>()=>null})")
            open(p, "w", encoding="utf-8").write(s)

# 3. Runtime shims, injected first in <head>.
URL_SHIM = """<script>/* Resolve root-relative asset URLs passed to new URL() against this origin */(function(){var U=window.URL;function R(u,b){try{return b===undefined?new U(u):new U(u,b)}catch(e){var s=String(u);if(b===undefined){if(s.charAt(0)==="/")return new U(s,location.origin);throw e}var bs=String(b);if(bs.charAt(0)==="/")return new U(s,new U(bs,location.origin));throw e}}R.prototype=U.prototype;Object.setPrototypeOf(R,U);window.URL=R})();</script>"""
CMS_SHIM = """<script>/* Serve Framer CMS ?range= requests from the full static file */(function(){var f=window.fetch.bind(window),c={};window.fetch=function(i,o){try{var u=new URL(typeof i==="string"?i:(i&&i.url)||String(i),location.href);if(/\\.framercms$/.test(u.pathname)&&u.searchParams.has("range")){var r=u.searchParams.get("range");u.search="";var k=u.href;if(!c[k])c[k]=f(k).then(function(x){if(!x.ok)throw new Error("HTTP "+x.status);return x.arrayBuffer()}).catch(function(e){delete c[k];throw e});return c[k].then(function(b){var p=r.split(",").map(function(s){var a=s.split("-");return new Uint8Array(b,+a[0],+a[1]-a[0]+1)});return new Response(new Blob(p),{status:200})})}}catch(e){}return f(i,o)}})();</script>"""

for root, _, files in os.walk(OUT):
    if os.path.join(OUT, "assets") in root:
        continue
    for fn in files:
        if not fn.endswith(".html"):
            continue
        p = os.path.join(root, fn)
        s = open(p, encoding="utf-8").read()
        s = re.sub(r"<script>/\* (Resolve root-relative|Serve Framer CMS).*?</script>", "", s, flags=re.S)
        s = s.replace("<head>", "<head>" + URL_SHIM + CMS_SHIM, 1)
        s = re.sub(r'<script>try\{if\(localStorage\.getItem\("__framer_force_showing_editorbar_since"\)\).*?</script>', "", s, flags=re.S)
        s = re.sub(r'<link (href="https://fonts\.gstatic\.com" rel="preconnect"|rel="preconnect" href="https://fonts\.gstatic\.com") crossorigin>', "", s)
        open(p, "w", encoding="utf-8").write(s)
print("finalized")
