import html
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
POSTS = ROOT / "posts"
PUBLIC = ROOT / "public"
ASSETS = ROOT / "assets"

SITE = "https://blogs.lonelyguy.tech"
MAIN = "https://www.lonelyguy.tech"
AUTHOR = "Greeshma Surya"
HANDLE = "@lonelyguyse1"

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<meta name="description" content="{description}" />
<meta name="author" content="{author}" />
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
<link rel="canonical" href="{canonical}" />
<link rel="alternate" type="application/rss+xml" title="Lonely Guy blogs" href="{site}/feed.xml" />
<meta property="og:site_name" content="Lonely Guy blogs" />
<meta property="og:type" content="{ogtype}" />
<meta property="og:title" content="{title}" />
<meta property="og:description" content="{description}" />
<meta property="og:url" content="{canonical}" />
<meta property="og:image" content="{image}" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:locale" content="en_US" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:site" content="{handle}" />
<meta name="twitter:creator" content="{handle}" />
<meta name="twitter:title" content="{title}" />
<meta name="twitter:description" content="{description}" />
<meta name="twitter:image" content="{image}" />
<link rel="icon" href="/assets/SE1.jpg" />
<link rel="stylesheet" href="/assets/main.css" />
<style>
  .blog-nav {{ display:flex; gap:18px; flex-wrap:wrap; }}
  .reader-body pre {{ overflow-x:auto; padding:16px; border:1px solid var(--line); background:rgba(255,107,53,.04); border-radius:4px; }}
  .reader-body table {{ width:100%; border-collapse:collapse; margin:22px 0; font-size:.94em; display:block; overflow-x:auto; }}
  .reader-body th, .reader-body td {{ border:1px solid var(--line); padding:9px 12px; text-align:left; }}
  .reader-body th {{ color:var(--text-gold); font-weight:600; }}
  .reader-body td {{ color:var(--muted); }}
  .reader-body h2 {{ margin:38px 0 14px; }}
  .reader-body h3 {{ margin:28px 0 10px; }}
  .reader-body ul {{ margin:16px 0; padding-left:22px; }}
  .reader-body li {{ margin:8px 0; color:var(--muted); }}
  .reader-body p {{ margin:16px 0; }}
  .post-tags {{ display:flex; gap:10px; flex-wrap:wrap; margin:18px 0 0; }}
  .post-tags span {{ font-size:.78em; border:1px solid var(--line); padding:3px 9px; border-radius:999px; color:var(--muted-gold); }}
</style>
{jsonld}
</head>
<body>
<header class="site-header" id="top">
  <div class="site-width header-inner">
    <a class="brand" href="{site}/">
      <img class="brand-mark" src="/assets/SE1.jpg" alt="" />
      <span class="brand-copy"><strong>lonely guy</strong></span>
    </a>
    <nav class="breadcrumbs header-breadcrumbs" aria-label="Breadcrumb">
      <ol class="breadcrumb-list">{crumbs}</ol>
    </nav>
    <div class="header-actions">
      <nav class="header-nav blog-nav" aria-label="Header">
        <a class="tab-button" href="{site}/" aria-selected="{home_sel}">blogs</a>
        <a class="tab-button" href="{main}/">home</a>
        <a class="tab-button" href="{main}/stack">stack</a>
        <a class="tab-button" href="{main}/updates">updates</a>
      </nav>
    </div>
  </div>
</header>
"""

FOOT = """<footer class="site-footer" id="footer" data-nosnippet>
  <div class="site-width footer-inner">
    <p class="footer-kicker">stuck in my head while making this</p>
    <blockquote class="footer-quote">
      "Your enemy is a resilient one. The thing you all oppose isn't just me.
      Nor is it heretics. It's part imagination and part curiosity. In short,
      it's truth itself"
    </blockquote>
    <div class="footer-meta">
      <span>this quote from ORB feels so deep, it was a banger. iykyk</span>
      <a href="#top">back to top</a>
    </div>
    <p class="footer-copy">&copy; 2026 Lonely Guy. All rights reserved.</p>
  </div>
</footer>
</body>
</html>
"""


def inline(text: str) -> str:
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if len(part) > 2 and part.startswith("`") and part.endswith("`"):
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
            continue
        s = html.escape(part, quote=False)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(
            r"\[([^\]]+)\]\((https?://[^)]+)\)",
            r'<a href="\2" target="_blank" rel="noreferrer">\1</a>',
            s,
        )
        out.append(s)
    return "".join(out)


def figure(src: str, alt: str) -> str:
    return (
        f'<div class="reader-media"><picture>'
        f'<img src="{src}" alt="{html.escape(alt, quote=True)}" loading="lazy" decoding="async">'
        f"</picture></div>"
    )


def table(rows: list[str]) -> str:
    def cells(line):
        return [c.strip() for c in line.strip().strip("|").split("|")]

    head = cells(rows[0])
    body = [cells(r) for r in rows[2:]]
    out = ["<table><thead><tr>"]
    out += [f"<th>{inline(c)}</th>" for c in head]
    out.append("</tr></thead><tbody>")
    for row in body:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def blocks(text: str) -> str:
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(buf))}</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            i += 1
            continue
        if line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(lines[i])
                i += 1
            if len(rows) >= 3:
                out.append(table(rows))
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{inline(lines[i][2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", line.strip())
        if m:
            out.append(figure(m.group(2), m.group(1)))
            i += 1
            continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"^(#{1,4}\s|\||- |```|!\[)", lines[i]
        ):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


def read_post(path: Path) -> dict:
    raw = path.read_text()
    meta, body = {}, raw
    if raw.startswith("---"):
        _, front, body = raw.split("---", 2)
        for line in front.strip().splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
    words = len(body.split())
    meta["slug"] = path.stem[11:]
    meta["body"] = body.strip()
    meta["minutes"] = max(1, round(words / 220))
    meta["date"] = meta.get("date", path.stem[:10])
    return meta


def page(title, description, canonical, image, ogtype, crumbs, jsonld, content, home_sel="false"):
    return HEAD.format(
        title=title,
        description=html.escape(description, quote=True),
        author=AUTHOR,
        canonical=canonical,
        image=image,
        ogtype=ogtype,
        handle=HANDLE,
        site=SITE,
        main=MAIN,
        crumbs=crumbs,
        jsonld=jsonld,
        home_sel=home_sel,
    ) + content + FOOT


def crumbs_html(items):
    parts = []
    for idx, (label, href) in enumerate(items):
        if href:
            parts.append(f'<li><a href="{href}">{label}</a></li>')
        else:
            parts.append(f'<li aria-current="page">{label}</li>')
    return "".join(parts)


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj) + "</script>"


def build() -> None:
    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    PUBLIC.mkdir(parents=True)
    shutil.copytree(ASSETS, PUBLIC / "assets")

    posts = sorted((read_post(p) for p in POSTS.glob("*.md")), key=lambda p: p["date"], reverse=True)

    for post in posts:
        url = f"{SITE}/articles/{post['slug']}/"
        image = SITE + post["image"] if post["image"].startswith("/") else post["image"]
        body = (
            f'<main class="site-width static-page" id="main"><article>'
            f'<div class="reader-head"><div>'
            f'<p class="reader-kicker">{post["date"]} / {post["minutes"]} min read</p>'
            f"<h1>{inline(post['title'])}</h1></div>"
            f'<div class="reader-head-actions"><a href="/">back to blogs</a></div></div>'
            f'<p class="static-page-summary">{inline(post["summary"])}</p>'
            f'<div class="post-tags">'
            + "".join(f"<span>{t.strip()}</span>" for t in post.get("tags", "").split(","))
            + "</div>"
            f'<div class="reader-body">{blocks(post["body"])}</div>'
            f"</article></main>"
        )
        jsonld = ld(
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "BlogPosting",
                        "headline": post["title"],
                        "description": post["summary"],
                        "image": image,
                        "datePublished": post["date"],
                        "dateModified": post["date"],
                        "url": url,
                        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
                        "author": {"@type": "Person", "name": AUTHOR, "url": MAIN},
                        "publisher": {"@type": "Person", "name": AUTHOR, "url": MAIN},
                        "keywords": post.get("tags", ""),
                    },
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "blogs", "item": f"{SITE}/"},
                            {"@type": "ListItem", "position": 2, "name": post["title"], "item": url},
                        ],
                    },
                ],
            }
        )
        out = PUBLIC / "articles" / post["slug"]
        out.mkdir(parents=True)
        (out / "index.html").write_text(
            page(
                f"{post['title']} - Lonely Guy blogs",
                post["summary"],
                url,
                image,
                "article",
                crumbs_html([("blogs", f"{SITE}/"), (post["title"], None)]),
                jsonld,
                body,
            )
        )

    items = "".join(
        f'<li><a href="/articles/{p["slug"]}/"><strong>{inline(p["title"])}</strong></a>'
        f'<span>{p["date"]} / {p["minutes"]} min read</span>'
        f'<p>{inline(p["summary"])}</p></li>'
        for p in posts
    )
    index = (
        f'<main class="site-width static-page" id="main"><article>'
        f'<div class="reader-head"><div><p class="reader-kicker">blogs</p><h1>Blogs</h1></div>'
        f'<div class="reader-head-actions"><a href="{MAIN}/">home</a></div></div>'
        f'<p class="static-page-summary">Longer technical write-ups on reinforcement learning, '
        f"systems, and measurement. Everything here is reproducible from a public repo.</p>"
        f'<ol class="static-link-list">{items}</ol></article></main>'
    )
    jsonld = ld(
        {
            "@context": "https://schema.org",
            "@type": "Blog",
            "name": "Lonely Guy blogs",
            "url": f"{SITE}/",
            "author": {"@type": "Person", "name": AUTHOR, "url": MAIN},
        }
    )
    (PUBLIC / "index.html").write_text(
        page(
            "Blogs - Lonely Guy",
            "Technical write-ups on reinforcement learning, systems, and measurement by Lonely Guy.",
            f"{SITE}/",
            f"{SITE}/assets/rl-throughput/cover.png",
            "website",
            crumbs_html([("blogs", None)]),
            jsonld,
            index,
            home_sel="true",
        )
    )

    urls = [f"{SITE}/"] + [f"{SITE}/articles/{p['slug']}/" for p in posts]
    (PUBLIC / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc></url>" for u in urls)
        + "</urlset>"
    )
    (PUBLIC / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: " + SITE + "/sitemap.xml\n"
    )

    now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    entries = "".join(
        f"<item><title>{html.escape(p['title'])}</title>"
        f"<link>{SITE}/articles/{p['slug']}/</link>"
        f"<guid>{SITE}/articles/{p['slug']}/</guid>"
        f"<pubDate>{now}</pubDate>"
        f"<description>{html.escape(p['summary'])}</description></item>"
        for p in posts
    )
    (PUBLIC / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f"<title>Lonely Guy blogs</title><link>{SITE}/</link>"
        f"<description>Technical write-ups on reinforcement learning, systems, and measurement.</description>"
        f"{entries}</channel></rss>"
    )
    print(f"built {len(posts)} post(s) into {PUBLIC}")


if __name__ == "__main__":
    build()
