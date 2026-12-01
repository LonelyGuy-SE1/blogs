# blogs

Static blog for blogs.lonelyguy.tech, built from markdown into `public/`.

## Write a post

Add `posts/YYYY-MM-DD-slug.md` with frontmatter:

```
---
title: The title
date: 2026-12-01
summary: One or two sentences used for the index card, meta description and social preview.
image: /assets/<slug>/cover.png
tags: reinforcement learning, benchmarking
repo: https://github.com/LonelyGuy-SE1/<repo>
---
```

Then `python3 build.py` and commit. The build emits `public/index.html`, one page per post under `public/articles/<slug>/`, plus `sitemap.xml`, `robots.txt` and `feed.xml`.

The markdown subset is headings, paragraphs, tables, fenced code, unordered lists, bold, inline code, links and images. Images render as figures using the site's `reader-media` markup.

## Deploy

```
lhost deploy blogs
```

Requires `VERCEL_TOKEN` and `CLOUDFLARE_API_TOKEN` in the environment, or the global `~/.lhost/config.json` written by `lhost init`. Static output directory is `public/`.

## Layout

```
build.py              markdown to HTML, sitemap, feed
posts/                source markdown
assets/               stylesheet, brand mark, figures
public/               generated output, committed
```
