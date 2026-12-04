"""Freeze the crawled location-26 pages into a static site with local assets."""
import json, os, re, shutil, subprocess, sys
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
    html = re.sub(r'<a href="/cdn-cgi/l/email-protection" class="__cf_email__" data-cfemail="([0-9a-f]+)">.*?</a>',
                  lambda m: f'<a href="mailto:{cf_decode(m.group(1))}">{cf_decode(m.group(1))}</a>', html)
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
    return customize(html)

EMAIL = "info@smoothtransitionsstl.com"
REVIEW_URL = "https://share.google/meNI6GibpN21GoWT6"
FAQS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "faqs.json")))
G_ICON = ('<svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.5 30.2 0 24 0 14.6 0 6.6 5.4 2.7 13.2l7.8 6C12.4 13.6 17.7 9.5 24 9.5z"/>'
          '<path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 2.9-2.2 5.4-4.7 7.1l7.6 5.9c4.4-4.1 6.9-10.1 6.9-17.5z"/>'
          '<path fill="#FBBC05" d="M10.5 28.8c-.5-1.5-.8-3.1-.8-4.8s.3-3.3.8-4.8l-7.8-6C1 16.5 0 20.1 0 24s1 7.5 2.7 10.8l7.8-6z"/>'
          '<path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.6-5.9c-2.1 1.4-4.9 2.3-8.3 2.3-6.3 0-11.6-4.1-13.5-9.7l-7.8 6C6.6 42.6 14.6 48 24 48z"/></svg>')
REVIEW_CSS = ('<style>.google-review-btn{display:inline-flex;align-items:center;gap:10px;background:#fff;color:#1a2d2a;'
              'border:2px solid #18b89e;border-radius:4px;padding:10px 18px;font-weight:600;font-size:15px;line-height:1;'
              'text-decoration:none;transition:background .15s,color .15s}.google-review-btn:hover,.google-review-btn:focus{'
              'background:#18b89e;color:#fff}.google-review-wrap{margin:14px 0 0}'
              '@media only screen and (min-width:40.063em){.top-bar-section li.has-dropdown:has(>a[href="/services"])>.dropdown'
              '{left:auto;right:0}}</style>')

def review_button(extra_style=""):
    return (f'<div class="google-review-wrap"{extra_style}><a class="google-review-btn" href="{REVIEW_URL}" '
            f'target="_blank" rel="noopener">{G_ICON}<span>Review us on Google</span></a></div>')

def customize(html):
    # nav: drop internal service categories, My Portal, Beth's Blog
    for label in ("Marketing &amp; Sales", "Other - Non-billable", "Other - Billable"):
        html = re.sub(r'<li class="">\s*<a\s+href="/services/">' + label + r'</a>\s*</li>\s*', "", html)
    html = re.sub(r'<li><a href="[^"]*my-portal"[^>]*>.*?</a></li>\s*', "", html, flags=re.S)
    html = re.sub(r'<a href="[^"]*my-portal"[^>]*>My Portal</a>', "", html)
    html = re.sub(r'<li><a href="https://bethsblog\.dream\.press"\s*>Beth&#039;s Blog</a>\s*</li>', "", html)
    # contact email everywhere
    html = re.sub(r"(cshapard|support)@smoothtransitions\.com", EMAIL, html)
    html = re.sub(r"bshapard@smoothtransitions\.com", "beth@smoothtransitionsstl.com", html)
    # Google review button: footer on every page, and under the contact details
    html = html.replace("</head>", REVIEW_CSS + "\n</head>", 1)
    html = re.sub(r'(<div class="social-icons">.*?</div>)', lambda m: m.group(1) + review_button(' style="text-align:right"'),
                  html, count=1, flags=re.S)
    html = re.sub(r'(<a href="mailto:' + re.escape(EMAIL) + r'" target="_blank"[^>]*>.*?</a>)',
                  lambda m: m.group(1) + review_button(), html, count=1, flags=re.S)
    # FAQs: hardcode the generic corporate set (STL's own rows were removed in the app)
    items = "".join(f'<div class="set"><a href="javascript:void(0)">{f["q"]}<i class="fa fa-plus"></i></a>'
                    f'<div class="content"><p>{f["a"]}</p></div></div>\n' for f in FAQS)
    html = re.sub(r'(<div class="accordion-container">)\s*(</div>)', lambda m: m.group(1) + "\n" + items + m.group(2), html)
    html = flatten_services(html)
    # home page review prompt
    html = re.sub(r'(\s*<div id="searchForm")',
                  lambda m: '<hr><div style="text-align:center;margin:10px 0 30px"><h2>Worked With Us?<br><small>'
                            'We would love to hear about your experience</small></h2>' + review_button() + '</div>' + m.group(1),
                  html, count=1)
    return locations_page(locations_no_map(trim_services(services_sidebar(contact_mailto(html)))))

SVC_CSS = ('<style>ul li.svc-heading,ul li.svc-buttons{list-style:none;margin-left:0}'
           '.solutions-detail{margin-bottom:24px}'
           'ul li.svc-heading{padding:0 0 10px;font-size:16px;color:#1a2d2a}'
           'ul li.svc-buttons a.svc-btn.svc-btn{display:block;margin:0 0 8px;padding:10px 14px;border:1px solid #18b89e;'
           'border-radius:4px;background:#fff;color:#1a2d2a;font-size:14px;line-height:1.3;text-decoration:none;'
           'transition:background .15s,color .15s}'
           'ul li.svc-buttons a.svc-btn.svc-btn:hover,ul li.svc-buttons a.svc-btn.svc-btn:focus,'
           'ul li.svc-buttons a.svc-btn.is-current{background:#18b89e;color:#fff}</style>')


CORPORATE_LOCATIONS = "https://smoothtransitions.com/locations"
LOCATIONS_MAIN = f"""<section class="main">
    <div class="row">
        <div class="medium-8 medium-centered columns" style="text-align:center;padding:20px 0 40px">
            <h2>Serving the Greater St. Louis Area</h2>
            <p>Smooth Transitions of St. Louis LLC is based in Richmond Heights, Missouri and serves families throughout the St. Louis area.</p>
            <p><span class="fa fa-map-marker"></span> 7340 La Veta Ave, Richmond Heights, MO 63117<br>
               <a href="tel:3143680285"><span class="fa fa-phone"></span> (314) 368-0285</a><br>
               <a href="mailto:{EMAIL}"><span class="fa fa-envelope"></span> {EMAIL}</a></p>
            <hr>
            <h2>Not in the St. Louis Area?</h2>
            <p>Smooth Transitions has locations across the country. Visit the Smooth Transitions website to find a location near you.</p>
            <a class="button radius" href="{CORPORATE_LOCATIONS}" target="_blank" rel="noopener">Find a Location Near You</a>
        </div>
    </div>
</section>"""

def locations_page(html):
    """Locations page: replace the national directory with the St. Louis service area and a link to the corporate locator."""
    if CURRENT_PAGE != "locations":
        return html
    html, n = re.subn(r'<section class="main">.*?<!--end location section-->.*?</section>', lambda m: LOCATIONS_MAIN,
                      html, count=1, flags=re.S)
    assert n == 1
    return html

def locations_no_map(html):
    """Locations page: drop the Google map (it needed the app's API key) and let the list use the full width."""
    if 'id="map_canvas"' not in html:
        return html
    html, n1 = re.subn(r'<div class="large-7 columns hide-for-small-only map"\s*>\s*<div id="map_wrapper">.*?</div>\s*</div>\s*</div>',
                       "", html, count=1, flags=re.S)
    html, n2 = re.subn(r'<style>\s*/\* Set the size of the div element that contains the map \*/.*?</style>\s*<script>.*?</script>\s*'
                       r'<script async defer src="https://maps\.googleapis\.com[^"]*">\s*</script>', "", html, count=1, flags=re.S)
    html, n3 = re.subn(r'<div class="medium-7 columns hide-for-small-only"\s*>\s*&nbsp;\s*</div>', "", html, count=1)
    html, n4 = re.subn(r'<div class="medium-4 columns small-12" style="height: 600px; overflow-y: scroll;">',
                       '<div class="medium-12 columns">', html, count=1)
    assert (n1, n2, n3, n4) == (1, 1, 1, 1), (n1, n2, n3, n4)
    return re.sub(r'\s*onclick="locationClick\(\d+\)"', "", html)


def services_sidebar(html):
    """Service pages: replace the collapsible Services Scope list with always-visible button links."""
    m = re.search(r'<li class="accordion-navigation">.*?</ul>\s*</div>\s*</li>', html, flags=re.S)
    if not m:
        return html
    links = re.findall(r'<a href="([^"]+)"[^>]*><div[^>]*>(.*?)</div></a>', m.group(0), flags=re.S)
    current = "/" + CURRENT_PAGE.strip("/")
    btns = "\n".join(f'<a class="svc-btn{" is-current" if h.rstrip("/") == current else ""}" href="{h}">{t.strip()}</a>'
                   for h, t in links if OVERVIEW not in h)
    block = f'<li class="svc-heading"><strong>Services Scope</strong></li><li class="svc-buttons">{btns}</li>'
    html = html[:m.start()] + block + html[m.end():]
    # the mobile side-nav only had a single "Services Scope" link; give it the same buttons
    html = re.sub(r'(<ul class="side-nav">)\s*<li><a href="/services/[^"]+">Services Scope</a></li>',
                  lambda mm: mm.group(1) + block, html)
    return html.replace("</head>", SVC_CSS + "\n</head>", 1)

OVERVIEW = "/5-cost-plus-services"  # empty "Services Scope Overview" page, dropped from the site

def trim_services(html):
    """Drop links to the overview page, breadcrumbs, and the "<u>Title</u> - " lead-in on service descriptions."""
    html = re.sub(r'<h4><a href="[^"]*' + OVERVIEW + r'">([^<]*)</a></h4>', r'<h4>\1</h4>', html)
    html = re.sub(r'<section class="breadcrumps-container">.*?</section>\s*', "", html, flags=re.S)
    html = re.sub(r'(<div class="medium-9 large-8 columns solutions-detail">\s*(?:<p>)?)\s*<u>[^<]*</u>\s*-\s*', r'\1', html)
    return five_services(html)

# Client wants five services. The "with … coordination" variants are dropped; Donation and Disposal
# take the description from their hauler-coordination versions.
SVC_BASE = "/services/Smooth_Transitions_of_St._Louis_LLC/"
DROPPED = ("full-service-move-clean-out-donations", "the-donation-with-hauler-coordination",
           "the-disposal-with-hauler-coordination")
DESC_FROM = {"the-donation": "the-donation-with-hauler-coordination",
             "the-disposal": "the-disposal-with-hauler-coordination"}
DETAIL_RE = r'(<div class="medium-9 large-8 columns solutions-detail">)(.*?)(</div>)'
TEXT_EDITS = {
    "the-move": [(" All third-party mover bookings, scheduling, coordination, and remuneration IS NOT included in the "
                  "estimate and will be invoiced to the client directly by a third party.", "")],
    "the-sale": [(" Estimate includes the labor for STSTL personnel to perform the above services.", ""),
                 ("to be coordinate and", "to be coordinated and")],
}

def raw_detail(slug):
    raw = open(os.path.join(PAGES, "services__Smooth_Transitions_of_St._Louis_LLC__" + slug + ".html")).read()
    body = re.search(DETAIL_RE, raw, flags=re.S).group(2)
    return re.sub(r'^(\s*(?:<p>)?)\s*<u>[^<]*</u>\s*-\s*', r'\1', body)

def five_services(html):
    for slug in DROPPED:
        href = re.escape(SVC_BASE + slug)
        html = re.sub(r'<li><a href="' + href + r'">[^<]*</a></li>\n?', "", html)
        html = re.sub(r'<a class="svc-btn[^"]*" href="' + href + r'">[^<]*</a>', "", html)
        html = re.sub(r'<br />\s*<a href="' + href + r'">[^<]*</a>', "", html)
    slug = CURRENT_PAGE.rstrip("/").rsplit("/", 1)[-1]
    if slug in DESC_FROM:
        body = raw_detail(DESC_FROM[slug])
        html = re.sub(DETAIL_RE, lambda m: m.group(1) + body + m.group(3), html, count=1, flags=re.S)
    for old, new in TEXT_EDITS.get(slug, []):
        # source text uses double spaces between sentences; match either
        pat = re.escape(old).replace(r"\ ", r"\s+")
        html, n = re.subn(pat, new, html)
        assert n == 1, f"{slug}: expected one match for {old[:40]!r}, got {n}"
    return html

def flatten_services(html):
    """Lift the Services Scope sub-menu items up to the top level of Our Services."""
    def lift(m):
        top = "" if OVERVIEW in m.group(1) else f'<li><a href="{m.group(1)}">{m.group(2)}</a></li>\n'
        subs = re.findall(r'<li class="sub-service-\d+"><a\s+href="([^"]+)"[^>]*>\s*(.*?)</a></li>', m.group(3), flags=re.S)
        return top + "".join(f'<li><a href="{h}">{t.strip()}</a></li>\n' for h, t in subs)
    return re.sub(r'<li class="has-dropdown">\s*<a\s+href="(/services/[^"]+)">([^<]+)</a>\s*'
                  r'<ul class="dropdown" style="margin-top:0px;">(.*?)</ul>\s*</li>', lift, html, flags=re.S)

MAILTO_JS = """<script>
function contactSubmit() {
    var v = function (id) { return (document.getElementById(id).value || '').trim(); };
    var name = v('full_name');
    var lines = [
        v('message'), '',
        'Name: ' + name,
        'Phone: ' + v('home_phone'),
        'Email: ' + v('email'),
        'Timing: ' + (v('timing') || 'Not specified'),
        'Service: ' + (v('service') || 'Not specified')
    ];
    var subject = 'Website inquiry' + (name ? ' from ' + name : '');
    window.location.href = 'mailto:%s?subject=' + encodeURIComponent(subject) +
        '&body=' + encodeURIComponent(lines.join('\\n'));
}
</script>""" % EMAIL

MAP_IFRAME = ('<iframe title="Map" src="https://www.google.com/maps?q=7340+La+Veta+Ave,+Richmond+Heights,+MO+63117&amp;output=embed" '
              'style="border:0;width:100%;height:400px" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>')

def contact_mailto(html):
    if 'id="catwebformbutton"' not in html:
        return html
    html = re.sub(r'<script type="text/javascript">\s*//&lt;!\[CDATA\[.*?function contactSubmit.*?</script>', lambda m: MAILTO_JS, html, flags=re.S)
    html = re.sub(r'<input type="hidden" name="_token"[^>]*>', "", html)
    html = html.replace("You can also use the form below to send us a message through the website.",
                        "Or fill out the form below and we will open a ready-to-send email in your email app.")
    html = re.sub(r'placeholder="Please tell us about your specific needs\.[^"]*"',
                  'placeholder="Please tell us about your specific needs."', html)
    html = html.replace('value="Contact Me" id="catwebformbutton" onclick="contactSubmit(this)"',
                        'value="Draft Email" id="catwebformbutton" onclick="contactSubmit()"')
    # keyless map embed (the original JS map needs a domain-restricted API key)
    html = re.sub(r'<div id="map">\s*</div>', MAP_IFRAME, html)
    html = re.sub(r'<script>\s*// Initialize and add the map.*?</script>\s*<script async defer src="https://maps\.googleapis\.com[^"]*">\s*</script>',
                  "", html, flags=re.S)
    return html

# empty site/ in place (not rmtree) so the Docker bind mount keeps pointing at the same directory
os.makedirs(SITE, exist_ok=True)
for entry in os.listdir(SITE):
    p = os.path.join(SITE, entry)
    shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
for name in sorted(os.listdir(PAGES)):
    if OVERVIEW.strip("/") in name or any(name.endswith("__" + d + ".html") for d in DROPPED):
        continue
    out = os.path.join(SITE, page_out(name))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    CURRENT_PAGE = os.path.dirname(page_out(name))
    open(out, "w").write(freeze(open(os.path.join(PAGES, name)).read()))
    print("page", page_out(name))

# One services page: all five descriptions in site/services/index.html, switched client-side (no reload).
SERVICE_IDS = {"the-move": "the-move", "clean-out": "the-family", "the-sale": "the-sale",
               "the-donation": "the-donation", "the-disposal": "the-disposal"}
SERVICES_JS = """<script>
(function () {
  var panels = [].slice.call(document.querySelectorAll('.svc-panel'));
  var buttons = [].slice.call(document.querySelectorAll('.svc-btn[data-service]'));
  var title = document.getElementById('svc-title');
  function show(id, updateUrl) {
    var panel = panels.filter(function (p) { return p.getAttribute('data-service') === id; })[0] || panels[0];
    id = panel.getAttribute('data-service');
    panels.forEach(function (p) { p.hidden = p !== panel; });
    buttons.forEach(function (b) {
      var on = b.getAttribute('data-service') === id;
      b.classList.toggle('is-current', on);
      if (on) { b.setAttribute('aria-current', 'page'); } else { b.removeAttribute('aria-current'); }
    });
    title.textContent = panel.getAttribute('data-title');
    if (updateUrl) { history.replaceState(null, '', '#' + id); }
  }
  buttons.forEach(function (b) {
    b.addEventListener('click', function (e) { e.preventDefault(); show(b.getAttribute('data-service'), true); });
  });
  window.addEventListener('hashchange', function () { show(location.hash.slice(1)); });
  show(location.hash.slice(1));
})();
</script>"""

def single_services_page():
    base = os.path.join(SITE, SVC_BASE.strip("/"))
    descs = []
    for slug, sid in SERVICE_IDS.items():
        html = open(os.path.join(base, slug, "index.html")).read()
        name = re.search(r"<h1>\s*(.*?)\s*</h1>", html, flags=re.S).group(1)
        body = re.search(DETAIL_RE, html, flags=re.S).group(2).strip()
        descs.append((slug, sid, name, body))
    page = open(os.path.join(base, "the-move", "index.html")).read()
    first = descs[0]
    page = re.sub(r"<h1>\s*.*?\s*</h1>", f'<h1 id="svc-title">{first[2]}</h1>', page, count=1, flags=re.S)
    panels = "\n".join(f'<div class="svc-panel" data-service="{sid}" data-title="{name}"{"" if sid == first[1] else " hidden"}>{body}</div>'
                       for _, sid, name, body in descs)
    page, n = re.subn(DETAIL_RE, lambda m: m.group(1) + panels + m.group(3), page, count=1, flags=re.S)
    assert n == 1
    def btn(m):
        slug = m.group(1).rstrip("/").rsplit("/", 1)[-1]
        sid = SERVICE_IDS[slug]
        cur = " is-current" if sid == first[1] else ""
        return f'<a class="svc-btn{cur}" href="#{sid}" data-service="{sid}">'
    page, n = re.subn(r'<a class="svc-btn[^"]*" href="(' + re.escape(SVC_BASE) + r'[^"]+)">', btn, page)
    assert n == 2 * len(descs), n
    page = page.replace("</body>", SERVICES_JS + "\n</body>", 1)
    open(os.path.join(SITE, "services", "index.html"), "w").write(page)
    shutil.rmtree(base)

CURRENT_PAGE = "services"
single_services_page()

# Make every root-relative URL ("/x") relative to the file that uses it, so the site works at any base
# path (e.g. user.github.io/repo/) as well as at a domain root.
def rel_url(target, from_dir):
    path, sep, rest = re.match(r"([^?#]*)([?#]?)(.*)", target).groups()
    abs_path = os.path.join(SITE, path.lstrip("/"))
    rel = os.path.relpath(abs_path, from_dir)
    if os.path.isdir(abs_path):
        rel = "./" if rel == "." else rel + "/"
    return rel + sep + rest

for root, _, files in os.walk(SITE):
    for f in files:
        fp = os.path.join(root, f)
        if f.endswith(".html"):
            text = open(fp).read()
            text = re.sub(r'\b(href|src|action|data-src|poster)=(["\'])(/(?!/)[^"\']*)\2',
                          lambda m: f"{m.group(1)}={m.group(2)}{rel_url(m.group(3), root)}{m.group(2)}", text)
        elif f.endswith(".css"):
            text = open(fp, errors="replace").read()
        else:
            continue
        text = re.sub(r"url\(\s*(['\"]?)(/(?!/)[^'\")]+)\1\s*\)",
                      lambda m: f"url({m.group(1)}{rel_url(m.group(2), root)}{m.group(1)})", text)
        open(fp, "w").write(text)

# readable output: whitespace-only reformat of every page
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tidy_html import tidy
for root, _, files in os.walk(SITE):
    for f in files:
        if f.endswith(".html"):
            fp = os.path.join(root, f)
            text = tidy(open(fp).read())
            open(fp, "w").write(text)

# shared partials (partials/footer.html) win over whatever the crawled page had
import include
include.main()

print(len(fetched), "assets")
