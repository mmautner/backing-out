"""Build the backing-out page into dist/<base>/.

    python3 build_site.py          # build
    python3 build_site.py --dev    # local preview: no analytics, plus a stand-in for maxmautner.com's stylesheet

One page: site/template.html with maxmautner.com's head, header and footer filled in, and
site/app.js (the street, the traffic slider and the close-call model) inlined.
Preview image: site/og/make_og.py, run by deploy.sh after this.
"""
import argparse
import datetime
import html
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

HERE = ROOT = Path(__file__).parent
SITE = ROOT / "site"
DIST = ROOT / "dist"
CFG = json.loads((SITE / "config.json").read_text())
BASE = CFG["base"]
OUT = DIST / BASE.strip("/")
e = html.escape
DEV = False  # set by --dev

TITLE = "Every car that goes by makes leaving your driveway riskier"
DESCRIPTION = ("Add cars to the street and watch the odds change. Your neighbors are backing out, too: "
               "is there one trip this week you could walk or bike?")

# the same header as maxmautner.com and its other tools
HEADER = """<header role="banner">
  <a href="/" class="site-title">Max Mautner</a>
  <nav role="navigation"><ul>
    <li><a href="/writing/">Essays</a></li>
    <li><a href="/tools/" class="active">Tools</a></li>
    <li><a href="/about/">About</a></li>
    <li><a href="/subscribe/" class="nav-button">Subscribe</a></li>
    <li><button class="dark-mode-toggle" id="darkModeToggle" aria-label="Toggle dark mode">
      <svg class="icon-sun" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>
      <svg class="icon-moon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
    </button></li>
  </ul></nav>
</header>
<script>(function(){var t=document.getElementById('darkModeToggle'),r=document.documentElement;t.addEventListener('click',function(){var d=r.getAttribute('data-theme')!=='dark';r.setAttribute('data-theme',d?'dark':'light');try{localStorage.setItem('theme',d?'dark':'light')}catch(e){}});})();</script>"""


def analytics():
    """The same Google Analytics tag as maxmautner.com (_includes/analytics.html in the blog); left out of --dev builds."""
    key = CFG.get("google_analytics_key")
    if DEV or not key:
        return ""
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={key}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{key}');
  </script>"""


def head(title, description, path, image="og/index.png"):
    page_url = f"{CFG['site_url']}{path}"
    img = f"{CFG['site_url']}{BASE}{image}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script>(function(){{var s=null;try{{s=localStorage.getItem('theme')}}catch(e){{}}var r=document.documentElement;r.setAttribute('data-theme',s||(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'));}})();</script>
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <link rel="canonical" href="{e(page_url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Max Mautner">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(page_url)}">
  <meta property="og:image" content="{e(img)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{e(description)}">
  <meta name="twitter:card" content="summary_large_image">
  {analytics()}
  <link rel="icon" href="/favicon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{CFG['site_css']}">"""


def footer():
    issue = "mailto:" + CFG["contact_email"] + "?" + urllib.parse.urlencode(
        {"subject": "Possible error: driveway page"}, quote_via=urllib.parse.quote)
    updated = datetime.date.fromisoformat(CFG["updated"])
    code = (f' <a href="{e(CFG["repo_url"])}">The code is public</a>, so anyone can check how each number is reached.'
            if CFG.get("repo_url") else "")
    return f"""<footer class="bo-foot">
  <p>A model of a typical street, not a measurement of yours: it counts close calls, not crashes. <a href="#how">How this is worked out</a>.</p>
  <p>Made by <a href="/about/">Max Mautner</a>.{code} <a href="{e(issue)}">Report an error</a>.</p>
  <p>Updated {updated.strftime('%B')} {updated.day}, {updated.year}.</p>
  <p><a href="/tools/">More tools</a></p>
</footer>"""


def page():
    t = (SITE / "template.html").read_text()
    js = (SITE / "app.js").read_text()
    if "</script" in js:
        sys.exit("site/app.js contains </script, which would end the inline script early")
    parts = {"/*HEAD*/": head(TITLE, DESCRIPTION, BASE), "/*HEADER*/": HEADER, "/*FOOTER*/": footer(),
             "/*SCRIPT*/": f"<script>\n{js}</script>"}
    for k, v in parts.items():
        if t.count(k) != 1:
            sys.exit(f"site/template.html must hold {k} exactly once")
        t = t.replace(k, v)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    global DEV
    DEV = a.dev
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "index.html").write_text(page())
    if a.dev:
        blog = ROOT.parent / "maxmautner" / "_site" / "index.html"
        m = re.search(r"<style>(.*?)</style>", blog.read_text(), re.S) if blog.exists() else None
        if m:
            css = DIST / CFG["site_css"].lstrip("/")
            css.parent.mkdir(parents=True, exist_ok=True)
            css.write_text(m.group(1))
        else:
            print("no built blog found for --dev stylesheet", file=sys.stderr)
    print(f"built {OUT / 'index.html'}", file=sys.stderr)


if __name__ == "__main__":
    main()
