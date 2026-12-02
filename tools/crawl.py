"""Crawl stpublic (location 26 selected via cookie jar) and save raw HTML pages."""
import json, os, re, subprocess, sys
from collections import deque
from urllib.parse import urljoin, urlparse

RAW = sys.argv[1]
HOST = "stpublic-drewlocal.drewssandboxenv.com"
BASE = f"https://{HOST}"
JAR = os.path.join(RAW, "jar.txt")
OUT = os.path.join(RAW, "pages")
os.makedirs(OUT, exist_ok=True)

SKIP = re.compile(r"\.(css|js|png|jpe?g|gif|svg|webp|ico|pdf|webmanifest|woff2?|ttf|mp4)(\?|$)|^/(cdn-cgi|clockwork|__clockwork|set-location|login|logout|my-portal)", re.I)

def fetch(path):
    r = subprocess.run(["curl", "-s", "-b", JAR, "-w", "\n__META__%{http_code} %{redirect_url}", BASE + path],
                       capture_output=True, text=True, errors="replace")
    body, meta = r.stdout.rsplit("\n__META__", 1)
    code, _, redir = meta.partition(" ")
    return int(code), redir.strip(), body

seen, q, index = set(), deque(["/"]), {}
while q and len(seen) < 300:
    path = q.popleft()
    if path in seen:
        continue
    seen.add(path)
    code, redir, body = fetch(path)
    index[path] = {"code": code, "redirect": redir}
    print(code, path, redir, flush=True)
    if code != 200:
        continue
    fn = os.path.join(OUT, (path.strip("/").replace("/", "__") or "_home") + ".html")
    open(fn, "w").write(body)
    index[path]["file"] = os.path.basename(fn)
    for href in re.findall(r'href="([^"#]+)', body):
        u = urlparse(urljoin(BASE + path, href.strip()))
        if u.netloc != HOST or SKIP.search(u.path):
            continue
        p = u.path or "/"
        if p not in seen:
            q.append(p)

json.dump(index, open(os.path.join(RAW, "index.json"), "w"), indent=1)
