#!/usr/bin/env python3
"""Build a SizeMyPhoto landing page from the US passport page template.

Usage: python3 tools/make_page.py pages/<slug>.json
The JSON holds: slug, doc (preset id), title, description, h1, lead,
body (HTML for the guide article) and faq (list of [question, answer]).
After building, it refreshes the footer links, home-page list and sitemap
on every page from tools/pages.json.
"""
import json, re, sys, html, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "us-passport-photo" / "index.html"
SITE = "https://sizemyphoto.github.io/"


def build(spec):
    t = TEMPLATE.read_text(encoding="utf-8")
    url = SITE + spec["slug"] + "/"
    title = html.escape(spec["title"], quote=True)
    desc = html.escape(spec["description"], quote=True)
    t = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", t, count=1)
    t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', t, count=1)
    t = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', t, count=1)
    t = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', t, count=1)
    t = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{title}">', t, count=1)
    t = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{desc}">', t, count=1)
    t = re.sub(r'window\.DEFAULT_DOC="[^"]*"', f'window.DEFAULT_DOC="{spec["doc"]}"', t, count=1)
    t = re.sub(r'(<header class="strip">\s*<h1>).*?(</h1>\s*<p>).*?(</p>)',
               lambda m: m.group(1) + spec["h1"] + m.group(2) + spec["lead"] + m.group(3), t, count=1, flags=re.S)
    faq_html = "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in spec.get("faq", []))
    body = spec["body"] + ("<h2>Questions</h2>" + faq_html if faq_html else "")
    t = re.sub(r'<article class="guide">.*?</article>', lambda m: f'<article class="guide">\n{body}\n</article>', t, count=1, flags=re.S)
    # FAQ structured data
    t = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", t, flags=re.S)
    if spec.get("faq"):
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": re.sub("<[^>]+>", "", q),
             "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}} for q, a in spec["faq"]]}
        t = t.replace("<!--/SEO-HEAD-->", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n<!--/SEO-HEAD-->", 1)
    out = ROOT / spec["slug"] / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(t, encoding="utf-8")
    return out


def refresh_links():
    pages = json.loads((ROOT / "tools" / "pages.json").read_text(encoding="utf-8"))
    nav = '<a href="">Passport & visa photo maker</a>' + "".join(f'<a href="{p["slug"]}/">{p["nav"]}</a>' for p in pages)
    lis = "\n".join(f'<li><a href="{p["slug"]}/">{p["link"]}</a> – {p["blurb"]}</li>' for p in pages)
    today = datetime.date.today().isoformat()
    for f in [ROOT / "index.html"] + sorted(ROOT.glob("*/index.html")):
        s = f.read_text(encoding="utf-8")
        s = re.sub(r'(<nav aria-label="Guides">).*?(</nav>)', lambda m: m.group(1) + nav + m.group(2), s, count=1, flags=re.S)
        if f == ROOT / "index.html":
            s = re.sub(r'(<ul class="guides">).*?(</ul>)', lambda m: m.group(1) + "\n" + lis + "\n" + m.group(2), s, count=1, flags=re.S)
        f.write_text(s, encoding="utf-8")
    urls = [SITE] + [SITE + p["slug"] + "/" for p in pages]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n"
    (ROOT / "sitemap.xml").write_text(sm, encoding="utf-8")


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print("built", build(json.loads(pathlib.Path(path).read_text(encoding="utf-8"))))
    refresh_links()
    print("links + sitemap refreshed")
