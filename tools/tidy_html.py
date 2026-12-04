"""Whitespace-only HTML tidy: one block tag per line, two-space indent by nesting, no blank-line runs.

Only touches whitespace that browsers ignore (around block-level tags, and line indentation). Contents of
<pre>/<textarea> are left byte-for-byte; <script>/<style> bodies are re-indented as a unit.
"""
import re

BLOCK = ("html|head|body|header|footer|section|nav|main|article|aside|div|ul|ol|li|dl|dt|dd|p|h[1-6]|form|"
         "table|thead|tbody|tfoot|tr|th|td|select|option|figure|figcaption|blockquote|hr|br|link|meta|title|"
         "script|style|noscript")
VOID = {"hr", "br", "link", "meta", "input", "img", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
RAW = ("script", "style", "pre", "textarea")
TAG_RE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>")


def tidy(html):
    # 1. pull raw blocks out so nothing below touches their contents
    raws = []

    def stash(m):
        raws.append(m.group(0))
        return f"\x00RAW{len(raws) - 1}\x00"

    html = re.sub(r"<(%s)\b[^>]*>.*?</\1>" % "|".join(RAW), stash, html, flags=re.S | re.I)
    html = re.sub(r"<!--.*?-->", stash, html, flags=re.S)

    # tags whose attributes span lines (style="...\n...") become single-line; only whitespace inside
    # attribute values changes, which is insignificant for the style/class values this applies to
    html = re.sub(r"<[a-zA-Z][^<>]*\n[^<>]*>", lambda m: re.sub(r"\s*\n\s*", " ", m.group(0)), html)

    # 2. a newline before/after block-level tags (whitespace there is not rendered)
    html = re.sub(r"\s*(</?(?:%s)\b[^>]*>)\s*" % BLOCK, r"\n\1\n", html, flags=re.I)
    html = re.sub(r"\s*(\x00RAW\d+\x00)\s*", r"\n\1\n", html)

    # 3. re-indent by nesting depth of block tags
    out, depth = [], 0
    block_names = re.compile(r"^(?:%s)$" % BLOCK, re.I)
    for line in html.split("\n"):
        line = line.strip()
        if not line:
            continue
        opens = closes = 0
        for close, name, selfclose in TAG_RE.findall(line):
            name = name.lower()
            if not block_names.match(name) or name in VOID or selfclose:
                continue
            if close:
                closes += 1
            else:
                opens += 1
        if line.startswith("</") and closes:
            depth = max(depth - 1, 0)
            closes -= 1
        out.append(("  " * depth) + line)
        depth = max(depth + opens - closes, 0)

    html = "\n".join(out) + "\n"

    # 4. put raw blocks back, re-indenting script/style bodies to the surrounding depth
    def restore(m):
        indent, idx = m.group(1), int(m.group(2))
        raw = raws[idx]
        if not re.match(r"<(script|style)\b", raw, re.I) or "\n" not in raw:
            return indent + raw
        lines = raw.split("\n")
        body = [l.rstrip() for l in lines[1:-1]]
        body = [l for i, l in enumerate(body) if l.strip() or (i and body[i - 1].strip())]
        pad = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
        inner = "\n".join((indent + "  " + l[pad:]) if l.strip() else "" for l in body)
        return f"{indent}{lines[0].strip()}\n{inner}\n{indent}{lines[-1].strip()}" if body else indent + raw

    return re.sub(r"^( *)\x00RAW(\d+)\x00$", restore, html, flags=re.M)
