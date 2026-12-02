"""Local preview server with clean URLs (/contact -> contact.html), like Vercel/Netlify.

usage: python3 serve.py [port]   (run from the repository root)
"""
import http.server, os, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def send_head(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        fs = os.path.join(ROOT, path.lstrip("/"))
        if path != "/" and not os.path.splitext(path)[1] or path.endswith("/") and path != "/":
            cand = fs.rstrip("/") + ".html"
            if os.path.isfile(cand):
                self.path = path.rstrip("/") + ".html"
            elif not os.path.exists(fs):
                return self.not_found()
        elif path != "/" and not os.path.exists(fs):
            return self.not_found()
        return super().send_head()

    def not_found(self):
        body = open(os.path.join(ROOT, "404.html"), "rb").read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        return __import__("io").BytesIO(body)


Handler.extensions_map.update({".mjs": "text/javascript", ".framercms": "application/octet-stream"})

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Serving on http://localhost:{port}")
    http.server.ThreadingHTTPServer(("", port), Handler).serve_forever()
