"""Freeze the crawled location-26 pages into a static site with local assets."""
import os, re, shutil, subprocess, sys
from urllib.parse import urljoin, urlparse

RAW, SITE = sys.argv[1], sys.argv[2]
PAGES = os.path.join(RAW, "pages")
PUB = "https://stpublic-drewlocal.drewssandboxenv.com"
APP = "https://st-drewlocal.drewssandboxenv.com"
PORTAL = "https://smoothtransitions.com/my-portal"  # production portal link (dev host in source)

ASSET_RE = re.compile(r"\.(css|js|png|jpe?g|gif|svg|webp|ico|webmanifest|woff2?|ttf|eot|otf|pdf|mp4)$", re.I)
fetched = {}

def local_path(url):
    """Map an absolute asset URL to a site-root path, or None to leave external."""
    u = urlparse(url)
    if u.netloc == urlparse(PUB).netloc:
        return u.path
    if u.netloc == urlparse(APP).netloc and u.path.startswith("/storage/"):
        return "/assets/brand/" + "/".join(u.path.split("/")[-3:])
    if u.netloc.endswith("smoothtransitions.com") and "/userfiles/" in u.path:
        return "/assets/userfiles/" + os.path.basename(u.path)
    return None

def grab(url):
    """Download an asset (and, for CSS, its url() deps); return its site-root path."""
    url = url.split("#")[0]
    clean = url.split("?")[0]
    lp = local_path(clean)
    if lp is None:
        return None
    if clean in fetched:
        return fetched[clean]
    fetched[clean] = lp
    dest = os.path.join(SITE, lp.lstrip("/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    r = subprocess.run(["curl", "-sf", "-o", dest, url])
    if r.returncode:
        print("MISSING", url)
        return lp
    if dest.endswith(".css"):
        css = open(dest, errors="replace").read()
        def fix(m):
            ref = m.group(2).strip()
            if ref.startswith("data:"):
                return m.group(0)
            p = grab(urljoin(clean, ref))
            return f"url({m.group(1)}{p}{m.group(1)})" if p else m.group(0)
        open(dest, "w").write(re.sub(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", fix, css))
    return lp

def cf_decode(hexstr):
    key = int(hexstr[:2], 16)
    return "".join(chr(int(hexstr[i:i + 2], 16) ^ key) for i in range(2, len(hexstr), 2))

def page_out(name):
    if name == "_home.html":
        return "index.html"
    return name[:-5].replace("__", "/") + "/index.html"

def freeze(html):
    # dev-only / dynamic bits
    html = re.sub(r'<meta name="csrf-token"[^>]*>\s*', "", html)
    html = re.sub(r"<!--\[if lt IE 9\]>.*?<!\[endif\]-->\s*", "", html, flags=re.S)
    html = re.sub(r'<script[^>]*(cdn-cgi|embedly|nwmatcher|selectivizr|floatbutton)[^>]*></script>\s*', "", html)
    html = re.sub(r'<link[^>]*(floatbutton|safari-pinned-tab|/icon/(small|large|favicon)/)[^>]*>\s*', "", html)
    html = re.sub(r'<form name="catcustomcontentform\d+"[^>]*>.*?</form>', "", html, flags=re.S)
    html = re.sub(r'<span class="__cf_email__" data-cfemail="([0-9a-f]+)">.*?</span>',
                  lambda m: cf_decode(m.group(1)), html)
    html = re.sub(r'href="/cdn-cgi/l/email-protection#([0-9a-f]+)"',
                  lambda m: f'href="mailto:{cf_decode(m.group(1))}"', html)
    html = html.replace(APP + "/my-portal", PORTAL)
    # assets
    def asset(m):
        attr, q, ref = m.group(1), m.group(2), m.group(3)
        absu = urljoin(PUB + "/", ref)
        if not ASSET_RE.search(urlparse(absu).path):
            return m.group(0)
        p = grab(absu)
        return f"{attr}={q}{p}{q}" if p else m.group(0)
    html = re.sub(r'\b(src|href|data-src|poster)=(["\'])([^"\']+)\2', asset, html)
    html = re.sub(r"url\(\s*(['\"]?)(/[^'\")]+)\1\s*\)",
                  lambda m: f"url({m.group(1)}{grab(PUB + m.group(2)) or m.group(2)}{m.group(1)})", html)
    # internal page links → root-relative
    html = html.replace(f'"{PUB}/', '"/').replace(f'"{PUB}"', '"/"')
    # links that redirect or 404 on the live app
    html = html.replace('href="/staff/289"', 'href="/us/mo/st-louis/staff/beth-shapard/"')
    html = html.replace('href="/services/Smooth_Transitions_of_St._Louis_LLC/"', 'href="/services/"')
    html = html.replace('href="/page/Smooth_Transitions_of_St._Louis_LLC"', 'href="/"')
    return html

if os.path.isdir(SITE):
    shutil.rmtree(SITE)
os.makedirs(SITE)
for name in sorted(os.listdir(PAGES)):
    out = os.path.join(SITE, page_out(name))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(freeze(open(os.path.join(PAGES, name)).read()))
    print("page", page_out(name))
print(len(fetched), "assets")
