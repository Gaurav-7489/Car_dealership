"""Mirror a Framer site into a static folder.

usage: python3 mirror.py OUT_DIR [extra_urls_file]
"""
import urllib.error, os, re, sys, urllib.parse, urllib.request, concurrent.futures as cf, threading

SITE = "https://favorable-exceptions-718215.framer.app"
OUT = sys.argv[1]
EXTRA = sys.argv[2] if len(sys.argv) > 2 else None
ASSET_HOSTS = ["framerusercontent.com", "fonts.gstatic.com", "app.framerstatic.com"]
LOCAL_PREFIX = "/assets/"  # https://host/path -> /assets/host/path

URL_RE = re.compile(r"https:(?:\\?/){2}(?:%s)(?:\\?/)[^\s\"'`<>()\\,]*(?:\\/[^\s\"'`<>()\\,]*)*" % "|".join(re.escape(h) for h in ASSET_HOSTS))
REL_IMPORT_RE = re.compile(r"""(?:from|import)\s*\(?\s*["'](\.{1,2}/[^"']+)["']""")
TEXT_EXT = (".mjs", ".js", ".css", ".json", ".html", ".svg")

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
lock = threading.Lock()
seen = set()
failed = []


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        if "framer.app" in url and e.code == 404:
            return e.read(), ""
        raise


def clean(url):
    url = url.replace("\\/", "/")
    url = url.split("#")[0]
    base = url.split("?")[0]
    return base.rstrip(".;")


def local_path(url):
    p = urllib.parse.urlparse(url)
    path = urllib.parse.unquote(p.path)
    return os.path.join(OUT, "assets", p.netloc, path.lstrip("/"))


def discover(text, base_url):
    found = set()
    for m in URL_RE.findall(text):
        found.add(clean(m))
    if base_url:
        for rel in REL_IMPORT_RE.findall(text):
            found.add(clean(urllib.parse.urljoin(base_url, rel)))
    return {u for u in found if urllib.parse.urlparse(u).path not in ("", "/") and not u.endswith("/")}


def download(url):
    dest = local_path(url)
    if os.path.exists(dest):
        data = open(dest, "rb").read()
    else:
        try:
            data, _ = fetch(url)
        except Exception as e:
            failed.append((url, str(e)))
            return set()
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data)
    if dest.endswith(TEXT_EXT):
        return discover(data.decode("utf-8", "replace"), url)
    return set()


def crawl(urls):
    queue = set(urls)
    with cf.ThreadPoolExecutor(16) as ex:
        while queue:
            batch = [u for u in queue if u not in seen]
            seen.update(batch)
            queue = set()
            for res in ex.map(download, batch):
                queue |= res - seen


def page_file(path):
    path = urllib.parse.unquote(path).strip("/")
    if not path:
        return os.path.join(OUT, "index.html")
    return os.path.join(OUT, path + ".html")


def main():
    sitemap = fetch(SITE + "/sitemap.xml")[0].decode()
    paths = [urllib.parse.urlparse(u).path for u in re.findall(r"<loc>([^<]+)</loc>", sitemap)]
    pages = {}
    asset_urls = set()
    for p in paths:
        html = fetch(SITE + p)[0].decode("utf-8")
        pages[p] = html
        asset_urls |= discover(html, None)
        # sites/<id>/ modules referenced from html
    if EXTRA and os.path.exists(EXTRA):
        asset_urls |= {clean(l.strip()) for l in open(EXTRA) if l.strip()}
    crawl(asset_urls)

    # Write pages with rewritten URLs.
    for p, html in pages.items():
        html = rewrite(html)
        html = re.sub(r'<script async src="https://events\.framer\.com/script[^>]*></script>', "", html)
        html = html.replace(SITE + "/", "/").replace(SITE, "/")
        dest = page_file(p)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(html)

    # Rewrite text assets.
    for root, _, files in os.walk(os.path.join(OUT, "assets")):
        for fn in files:
            if fn.endswith(TEXT_EXT):
                fp = os.path.join(root, fn)
                s = open(fp, encoding="utf-8", errors="surrogateescape").read()
                n = rewrite(s)
                if n != s:
                    open(fp, "w", encoding="utf-8", errors="surrogateescape").write(n)

    print("pages:", len(pages), "assets:", len(seen), "failed:", len(failed))
    for u, e in failed:
        print("FAILED", u, e)


def rewrite(s):
    for h in ASSET_HOSTS:
        s = s.replace("https://%s/" % h, "%s%s/" % (LOCAL_PREFIX, h))
        s = s.replace("https:\\/\\/%s\\/" % h, "%s%s/" % (LOCAL_PREFIX.replace("/", "\\/"), h + "\\"))
    return s


if __name__ == "__main__":
    main()
