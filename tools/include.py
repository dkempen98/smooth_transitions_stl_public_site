"""Stamp shared partials into every page under site/.

partials/header.html and partials/footer.html replace each page's <header>...</header> and
<footer>...</footer>. Internal links in the partials are written root-relative ("/about/") and
rewritten relative to each page, so the site keeps working under any base path. Safe to run repeatedly.

    python3 tools/include.py            # from the repo root
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
sys.path.insert(0, HERE)
from tidy_html import tidy  # noqa: E402

PARTIALS = {
    "header": re.compile(r"<header>.*?</header>", re.S),
    "footer": re.compile(r"<footer>.*?</footer>", re.S),
}


def load(name):
    text = open(os.path.join(ROOT, "partials", name + ".html")).read()
    text = re.sub(r"^\s*<!--.*?-->\s*", "", text, count=1, flags=re.S)  # drop the editing note
    return text.strip()


def relativize(html, page_dir):
    def rel(m):
        attr, q, target = m.groups()
        path, sep, rest = re.match(r"([^?#]*)([?#]?)(.*)", target).groups()
        abs_path = os.path.join(SITE, path.lstrip("/"))
        r = os.path.relpath(abs_path, page_dir)
        if os.path.isdir(abs_path):
            r = "./" if r == "." else r + "/"
        return f"{attr}={q}{r}{sep}{rest}{q}"
    return re.sub(r'\b(href|src)=(["\'])(/(?!/)[^"\']*)\2', rel, html)


def main():
    parts = {name: load(name) for name in PARTIALS}
    changed = 0
    for root, _, files in os.walk(SITE):
        for f in files:
            if not f.endswith(".html"):
                continue
            fp = os.path.join(root, f)
            before = open(fp).read()
            html = before
            for name, pattern in PARTIALS.items():
                block = relativize(parts[name], root)
                html, n = pattern.subn(lambda m: block, html, count=1)
                if n != 1:
                    sys.exit(f"{os.path.relpath(fp, ROOT)}: no <{name}> block found")
            html = tidy(html)
            if html != before:
                open(fp, "w").write(html)
                changed += 1
    print(f"partials applied; {changed} page(s) updated")


if __name__ == "__main__":
    main()
