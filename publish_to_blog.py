#!/usr/bin/env python3
"""Sync completed daily Mathematics & Computation interactive HTML guides (and labs)
to the GitHub Pages blog repo under /books/math-comp/ and /books/math-comp.html,
rebuild the live index, update /books.html + /books/index.html, and optionally push."""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

CURRICULUM_PATH = Path("/Users/khoanguyen/Documents/Math_Comp_Daily_Guides/curriculum.json")
BLOG_REPO = Path("/Users/khoanguyen/Documents/blog")
GUIDES_SUBDIR = Path("books/math-comp")
GUIDES_DIR = BLOG_REPO / GUIDES_SUBDIR
LABS_DIR = GUIDES_DIR / "labs"
INDEX_SUBPATH = Path("books/math-comp.html")
INDEX_HTML_PATH = BLOG_REPO / INDEX_SUBPATH
REDIRECT_INDEX_PATH = GUIDES_DIR / "index.html"
SITE_BASE_URL = "https://nguyendangkhoa.info/books"
GITHUB_LAB_BASE = "https://github.com/khoa-nd/blog/blob/main/books/math-comp/labs"

BOOK_FULL_TITLE = "Mathematics and Computation: A Theory Revolutionizing Technology and Science"

PUBLIC_THEME_STYLE = """<!-- published-web-theme -->
<style>
  :root {
    --background: #ffffff;
    --content: #f8fafc;
    --card: #ffffff;
    --sidebar: #f8fafc;
    --border: #e2e8f0;
    --card-border: #e2e8f0;
    --foreground: #0f172a;
    --muted-foreground: #475569;
    --placeholder: #94a3b8;
    --code-foreground: #0f172a;
    --primary: #2563eb;
    --primary-foreground: #ffffff;
    --secondary: #eff6ff;
    --secondary-foreground: #1d4ed8;
    --accent: #dbeafe;
    --link: #2563eb;
    --success: #16a34a;
    --warning: #d97706;
    --error: #dc2626;
    --chart-1: #2563eb;
    --chart-2: #0d9488;
    --chart-3: #d97706;
    --chart-4: #16a34a;
    --chart-5: #7c3aed;
    --chart-6: #dc2626;
  }
  body {
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  .pub-nav-bar {
    background: #f8fafc;
    border-bottom: 1px solid #e2e8f0;
    padding: 0.55rem 1.25rem;
    font-size: 0.78rem;
    color: #475569;
  }
  .pub-nav-inner {
    max-width: 72rem;
    margin: 0 auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
  }
  .pub-nav-bar a {
    color: #2563eb;
    text-decoration: none;
    font-weight: 600;
  }
  .pub-nav-bar a:hover {
    text-decoration: underline;
  }
  .pub-nav-pills {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.65rem;
  }
  .pub-pill {
    padding: 0.2rem 0.6rem;
    border-radius: 9999px;
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    color: #1d4ed8 !important;
    font-size: 0.74rem;
  }
</style>
"""


def make_web_ready_html(
    src_html: str,
    day_entry: dict,
    prev_entry: dict | None,
    next_entry: dict | None,
    total_days: int,
) -> str:
    content = src_html

    if "<!-- published-web-theme -->" not in content:
        if "</head>" in content:
            content = content.replace("</head>", PUBLIC_THEME_STYLE + "\n</head>", 1)
        else:
            content = PUBLIC_THEME_STYLE + content

    day_num = day_entry["day"]
    sections = html.escape(day_entry.get("sections", ""))
    links = ['<a href="../math-comp.html">&larr; Math &amp; Computation</a>']
    if day_entry.get("lab_file"):
        lab_name = Path(day_entry["lab_file"]).name
        links.append(
            f'<a class="pub-pill" href="{GITHUB_LAB_BASE}/{html.escape(lab_name)}" target="_blank" rel="noopener">Hands-On Lab (GitHub)</a>'
        )

    pager = []
    if prev_entry and prev_entry.get("output_html"):
        prev_file = Path(prev_entry["output_html"]).name
        pager.append(f'<a href="{html.escape(prev_file)}">&larr; Day {prev_entry["day"]:02d}</a>')
    pager.append(
        f'<span style="font-weight:600;color:#0f172a;">Day {day_num:02d} / {total_days} &middot; {sections}</span>'
    )
    if next_entry and next_entry.get("output_html"):
        next_file = Path(next_entry["output_html"]).name
        pager.append(f'<a href="{html.escape(next_file)}">Day {next_entry["day"]:02d} &rarr;</a>')

    nav_bar = (
        '\n<!-- published-web-nav -->\n'
        '<nav class="pub-nav-bar" aria-label="Series navigation">'
        '<div class="pub-nav-inner">'
        f'<div class="pub-nav-pills">{" ".join(links)}</div>'
        f'<div class="pub-nav-pills">{" &middot; ".join(pager)}</div>'
        '</div></nav>\n'
    )

    if "<!-- published-web-nav -->" not in content:
        content = re.sub(r"(<body[^>]*>)", r"\1" + nav_bar, content, count=1)

    return content


def build_redirect_html() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="refresh" content="0; url=../math-comp.html" />
  <title>Redirecting to Mathematics and Computation...</title>
  <script>window.location.replace("../math-comp.html");</script>
</head>
<body>
  <p>Redirecting to <a href="../math-comp.html">Mathematics and Computation</a>...</p>
</body>
</html>
"""


def build_index_html(curriculum: dict, published_days: list[dict]) -> str:
    days = curriculum.get("days", [])
    total = len(days)
    done_count = len(published_days)
    pct = round((done_count / total) * 100) if total else 0

    # Group all days by Feynman Arc -> Chapter preserving order
    arcs: list[tuple[str, list[tuple[int, str, list[dict]]]]] = []
    arc_map: dict[str, list[tuple[int, str, list[dict]]]] = {}
    chap_map: dict[tuple[str, int], list[dict]] = {}
    for d in days:
        arc = d.get("arc", "Curriculum")
        ch = d.get("chapter", 1)
        ch_title = d.get("chapter_title", f"Chapter {ch}")
        if arc not in arc_map:
            arc_map[arc] = []
            arcs.append((arc, arc_map[arc]))
        key = (arc, ch)
        if key not in chap_map:
            chap_map[key] = []
            arc_map[arc].append((ch, ch_title, chap_map[key]))
        chap_map[key].append(d)

    # Recent gallery cards (at most 3 newest)
    gallery_cards = []
    for d in list(reversed(published_days))[:3]:
        day_num = d["day"]
        title = html.escape(d["title"])
        core_idea = html.escape(d.get("core_idea", ""))
        ch = d.get("chapter", 1)
        ch_title = html.escape(d.get("chapter_title", ""))
        sections = html.escape(d.get("sections", ""))
        html_file = Path(d["output_html"]).name if d.get("output_html") else None
        lab_file = Path(d["lab_file"]).name if d.get("lab_file") else None
        completed = (d.get("completed_at") or "")[:10]

        actions = []
        if html_file:
            actions.append(
                f'<a href="math-comp/{html.escape(html_file)}" class="flex-1 text-center px-3 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition">Interactive Guide &rarr;</a>'
            )
        if lab_file:
            actions.append(
                f'<a href="{GITHUB_LAB_BASE}/{html.escape(lab_file)}" target="_blank" rel="noopener" class="px-3 py-2 rounded-lg text-xs font-semibold border border-slate-300 text-slate-800 bg-white hover:bg-slate-50 transition">Python Lab</a>'
            )

        gallery_cards.append(f"""
        <article class="rounded-2xl border border-slate-200 bg-white p-4 flex flex-col gap-3 shadow-sm hover:shadow-md transition">
          <div class="flex items-center justify-between gap-2 text-xs">
            <span class="px-2.5 py-0.5 rounded-full font-bold bg-blue-50 text-blue-700 border border-blue-200">Day {day_num:02d} &middot; {sections}</span>
            <span class="text-slate-500">Ch. {ch} &middot; {html.escape(completed)}</span>
          </div>
          <div class="space-y-1.5 flex-1">
            <h3 class="font-bold text-base text-slate-900 leading-snug">{title}</h3>
            <p class="text-xs text-slate-500">Ch. {ch}: {ch_title}</p>
            <code class="inline-block mt-1 text-[0.72rem] px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 break-words">{core_idea}</code>
          </div>
          <div class="flex items-center gap-2 pt-2 border-t border-slate-100">
            {"".join(actions)}
          </div>
        </article>""")

    # Roadmap sections grouped by Feynman Arc and Chapter
    arc_sections = []
    for arc_idx, (arc_name, ch_groups) in enumerate(arcs, start=1):
        arc_days = [x for _, _, lst in ch_groups for x in lst]
        arc_done = sum(1 for x in arc_days if x.get("status") == "done")
        chapter_blocks = []
        for ch_num, ch_title, ch_days in ch_groups:
            ch_done = sum(1 for x in ch_days if x.get("status") == "done")
            rows = []
            for d in ch_days:
                day_num = d["day"]
                is_done = d.get("status") == "done"
                title = html.escape(d["title"])
                sections = html.escape(d.get("sections", ""))
                core_idea = html.escape(d.get("core_idea", ""))
                book_pages = html.escape(d.get("book_pages", ""))
                html_file = Path(d["output_html"]).name if d.get("output_html") else None
                lab_file = Path(d["lab_file"]).name if d.get("lab_file") else None

                if is_done:
                    links_html = []
                    if html_file:
                        links_html.append(
                            f'<a href="math-comp/{html.escape(html_file)}" class="px-2.5 py-1 rounded-md text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700">Guide</a>'
                        )
                    if lab_file:
                        links_html.append(
                            f'<a href="{GITHUB_LAB_BASE}/{html.escape(lab_file)}" target="_blank" rel="noopener" class="px-2.5 py-1 rounded-md text-xs font-semibold border border-slate-300 bg-white text-slate-800 hover:bg-slate-50">Lab</a>'
                        )
                    status_badge = '<span class="px-2 py-0.5 rounded-full text-[0.7rem] font-semibold bg-emerald-100 text-emerald-800 border border-emerald-300">Live</span>'
                    row_cls = "bg-white border-slate-300"
                    title_el = f'<a href="math-comp/{html.escape(html_file or "#")}" class="font-bold text-slate-900 hover:text-blue-600">{title}</a>'
                else:
                    lab_hint = ' <span class="px-1.5 py-0.5 rounded text-[0.65rem] font-medium bg-amber-50 text-amber-700 border border-amber-200">+Lab</span>' if d.get("has_lab") else ""
                    links_html = [f'<span class="text-xs italic text-slate-400">Queued{lab_hint}</span>']
                    status_badge = '<span class="px-2 py-0.5 rounded-full text-[0.7rem] font-medium bg-slate-100 text-slate-500 border border-slate-200">Upcoming</span>'
                    row_cls = "bg-slate-50/70 border-slate-200 text-slate-500"
                    title_el = f'<span class="font-medium text-slate-600">{title}</span>'

                rows.append(f"""
                <div class="rounded-xl border {row_cls} px-4 py-3 flex flex-wrap items-center justify-between gap-3" data-status="{'done' if is_done else 'pending'}">
                  <div class="flex items-start gap-3 min-w-0 flex-1">
                    <span class="font-mono text-xs font-bold px-2 py-1 rounded-md {'bg-slate-900 text-white' if is_done else 'bg-slate-200 text-slate-600'} shrink-0">D{day_num:02d}</span>
                    <div class="min-w-0">
                      <div class="flex flex-wrap items-center gap-2">{title_el} <span class="font-mono text-[0.7rem] text-slate-500">{sections} (pp. {book_pages})</span> {status_badge}</div>
                      <div class="text-xs text-slate-500 font-mono truncate mt-0.5">{core_idea}</div>
                    </div>
                  </div>
                  <div class="flex items-center gap-2 shrink-0">{"".join(links_html)}</div>
                </div>""")

            chapter_blocks.append(f"""
            <div class="space-y-2">
              <div class="flex items-baseline justify-between gap-2 pt-1">
                <h4 class="text-sm font-bold text-slate-800">Chapter {ch_num}: {html.escape(ch_title)}</h4>
                <span class="text-xs text-slate-500">{ch_done} / {len(ch_days)}</span>
              </div>
              {"".join(rows)}
            </div>""")

        arc_sections.append(f"""
        <section id="arc-{arc_idx}" class="space-y-4 scroll-mt-20">
          <div class="flex flex-wrap items-baseline justify-between gap-3 border-b-2 border-slate-200 pb-2">
            <h3 class="text-lg font-bold text-slate-900">{html.escape(arc_name)}</h3>
            <span class="text-xs font-semibold text-blue-700 bg-blue-50 border border-blue-200 px-2.5 py-0.5 rounded-full">{arc_done} / {len(arc_days)} published</span>
          </div>
          <div class="space-y-5">
            {"".join(chapter_blocks)}
          </div>
        </section>""")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{BOOK_FULL_TITLE}</title>
  <meta name="description" content="A {total}-day visual guide series for Avi Wigderson's Mathematics and Computation (2019), combining Feynman pedagogy, 3Blue1Brown visual discovery, Gemma/Raschka diagrams, origin stories, and hands-on labs." />
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    html {{
      scroll-behavior: smooth;
      font-size: 118%;
    }}
    body {{
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #ffffff;
      color: #0f172a;
    }}
  </style>
</head>
<body class="antialiased m-0 p-0">
  <header class="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200 px-4 md:px-8 py-3">
    <div class="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <span class="w-6 h-6 rounded-md flex items-center justify-center text-xs font-bold text-white bg-blue-600">&#10022;</span>
        <span class="font-bold text-sm tracking-tight text-slate-900">Mathematics and Computation</span>
      </div>
      <nav class="flex items-center gap-4 text-xs font-medium text-slate-600">
        <a href="#published" class="hover:text-blue-600">Recent ({min(done_count, 3)})</a>
        <a href="#roadmap" class="hover:text-blue-600">{total}-Day Roadmap</a>
        <a href="../books.html" class="hover:text-blue-600">Books</a>
        <a href="https://nguyendangkhoa.info/" class="text-blue-600 font-semibold hover:underline">Home &rarr;</a>
      </nav>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-4 md:px-8 py-10 space-y-12">
    <!-- HERO -->
    <section class="space-y-5">
      <div class="flex flex-wrap items-center gap-3">
        <a href="../books.html" class="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline">&larr; Back to Books</a>
        <span class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
          Visual Study Companion &middot; Updated Daily at 1:00 AM GMT+7
        </span>
      </div>
      <h1 class="text-3xl md:text-4xl font-bold tracking-tight text-slate-900 leading-tight">
        {BOOK_FULL_TITLE}
      </h1>
      <p class="text-base text-slate-600 max-w-3xl leading-relaxed">
        One digestible concept a day through Turing Award winner <strong class="text-slate-900">Avi Wigderson&rsquo;s</strong> masterpiece &mdash; organized with
        <strong class="text-slate-900">Richard Feynman&rsquo;s</strong> first-principles arcs, <strong class="text-slate-900">3Blue1Brown</strong> visual intuition,
        <strong class="text-slate-900">Gemma / Raschka</strong> projected diagrams, historical origin stories, and hands-on real-world labs.
      </p>

      <!-- Progress Card -->
      <div class="rounded-2xl border border-slate-200 bg-slate-50 p-5 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span class="font-bold text-slate-900">Curriculum Progress: {done_count} of {total} Guides Live</span>
          <span class="font-mono text-xs font-bold text-blue-700">{pct}% complete</span>
        </div>
        <div class="w-full h-3 rounded-full bg-slate-200 overflow-hidden border border-slate-300">
          <div class="h-full rounded-full bg-blue-600" style="width: {max(pct, 2)}%"></div>
        </div>
        <div class="flex flex-wrap gap-3 text-xs text-slate-500 pt-1">
          <span>Index: <code class="px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-700">/books/math-comp.html</code></span>
          <span>Guides: <code class="px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-700">/books/math-comp/</code></span>
          <span>Source: <em>Mathematics and Computation</em> (Avi Wigderson, 2019)</span>
        </div>
      </div>
    </section>

    <!-- RECENT GUIDES -->
    <section id="published" class="space-y-5 scroll-mt-20">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h2 class="text-2xl font-bold tracking-tight text-slate-900">Recent Interactive Guides</h2>
        <span class="text-xs text-slate-500">Latest 3 &middot; Visual intuition + origin story + hands-on lab</span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {"".join(gallery_cards) if gallery_cards else '<div class="col-span-full rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-6 text-sm text-slate-600">Curriculum initialized &mdash; Day 01 unlocks shortly.</div>'}
      </div>
    </section>

    <!-- FULL 75-DAY ROADMAP -->
    <section id="roadmap" class="space-y-6 scroll-mt-20">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="text-2xl font-bold tracking-tight text-slate-900">Complete {total}-Day Roadmap</h2>
          <p class="text-xs text-slate-500 mt-0.5">5 Feynman thematic arcs across Chapters 1&ndash;20 &mdash; unlocks daily at 1:00 AM GMT+7</p>
        </div>
        <div class="flex items-center gap-2 text-xs">
          <button id="btn-all" class="px-3 py-1.5 rounded-lg font-semibold bg-slate-900 text-white cursor-pointer">All ({total})</button>
          <button id="btn-live" class="px-3 py-1.5 rounded-lg font-semibold border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 cursor-pointer">Live Only ({done_count})</button>
        </div>
      </div>

      <div class="space-y-10">
        {"".join(arc_sections)}
      </div>
    </section>
  </main>

  <footer class="border-t border-slate-200 py-6 text-center text-xs text-slate-500">
    Automatically generated &amp; published to <a href="https://nguyendangkhoa.info/books/math-comp.html" class="text-blue-600 hover:underline">nguyendangkhoa.info/books/math-comp.html</a>
  </footer>

  <script>
    const btnAll = document.getElementById('btn-all');
    const btnLive = document.getElementById('btn-live');
    const items = document.querySelectorAll('[data-status]');
    function setFilter(liveOnly) {{
      items.forEach(el => {{
        el.style.display = (!liveOnly || el.dataset.status === 'done') ? '' : 'none';
      }});
      btnAll.className = liveOnly
        ? 'px-3 py-1.5 rounded-lg font-semibold border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 cursor-pointer'
        : 'px-3 py-1.5 rounded-lg font-semibold bg-slate-900 text-white cursor-pointer';
      btnLive.className = liveOnly
        ? 'px-3 py-1.5 rounded-lg font-semibold bg-slate-900 text-white cursor-pointer'
        : 'px-3 py-1.5 rounded-lg font-semibold border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 cursor-pointer';
    }}
    btnAll.addEventListener('click', () => setFilter(false));
    btnLive.addEventListener('click', () => setFilter(true));
  </script>
</body>
</html>
"""


def update_books_catalog(done_count: int, total: int) -> list[str]:
    extra_stage: list[str] = []
    books_json_path = BLOG_REPO / "content" / "books.json"
    if books_json_path.exists():
        books_data = json.loads(books_json_path.read_text(encoding="utf-8"))
        target_entry = {
            "title": BOOK_FULL_TITLE,
            "author": "Avi Wigderson",
            "year": 2019,
            "status": "reading",
            "progress": f"{done_count}/{total}",
            "url": "books/math-comp.html",
            "cta": f"Open visual guide ({done_count}/{total} live)",
            "cover": "books/math-comp/cover.jpg",
            "tags": ["Computation", "Theory", "Interactive Labs"],
            "desc": (
                f"{total}-day interactive visual companion to Turing Award winner Avi Wigderson's classic "
                "— combining Feynman intuition, 3Blue1Brown visuals, Gemma/Raschka diagrams, origin stories, and hands-on labs."
            ),
        }
        found_idx = next(
            (
                i
                for i, item in enumerate(books_data)
                if item.get("url") == "books/math-comp.html"
                or item.get("title", "").startswith("Mathematics and Computation")
            ),
            None,
        )
        changed = False
        if found_idx is None:
            books_data.append(target_entry)
            changed = True
        else:
            existing = books_data[found_idx]
            if any(existing.get(k) != v for k, v in target_entry.items()) or "rating" in existing:
                existing.update(target_entry)
                existing.pop("rating", None)
                changed = True

        if changed:
            books_json_path.write_text(json.dumps(books_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            extra_stage.append("content/books.json")
            check_proc = subprocess.run(["node", "tools/check-content.js"], cwd=str(BLOG_REPO), text=True, capture_output=True)
            if check_proc.returncode != 0:
                print("node tools/check-content.js failed:", check_proc.stderr or check_proc.stdout, file=sys.stderr)
                sys.exit(check_proc.returncode)
            build_proc = subprocess.run(["node", "tools/build.js"], cwd=str(BLOG_REPO), text=True, capture_output=True)
            if build_proc.returncode != 0:
                print("node tools/build.js failed:", build_proc.stderr or build_proc.stdout, file=sys.stderr)
                sys.exit(build_proc.returncode)
            extra_stage.extend(["books.html", "index.html", "sitemap.xml", "robots.txt"])

    alex_index = BLOG_REPO / "books" / "index.html"
    if alex_index.exists():
        alex_text = alex_index.read_text(encoding="utf-8")
        eyebrow = f"Math &amp; Computation &middot; Updated Daily ({done_count}/{total} live)"
        if 'href="math-comp.html"' in alex_text:
            new_alex = re.sub(
                r"Math &amp; Computation (?:&middot;|·) Updated Daily \(\d+/\d+ live\)",
                eyebrow,
                alex_text,
            )
        else:
            card = (
                f'    <a href="math-comp.html"><div class="item">\n'
                f'      <span class="eyebrow">{eyebrow}</span>\n'
                f'      <div><strong>{BOOK_FULL_TITLE}</strong> — Avi Wigderson</div>\n'
                f'    </div></a>\n\n'
            )
            new_alex = alex_text.replace('<div class="list">\n', f'<div class="list">\n\n{card}', 1)
        if new_alex != alex_text:
            alex_index.write_text(new_alex, encoding="utf-8")
            extra_stage.append("books/index.html")

    return extra_stage


def run_git(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(BLOG_REPO), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish daily Math & Computation HTML visual guides to GitHub Pages.")
    parser.add_argument("--no-push", action="store_true", help="Sync files and rebuild index without git commit/push.")
    args = parser.parse_args()

    curriculum = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    days = curriculum.get("days", [])
    total = len(days)
    published_days = [d for d in days if d.get("status") == "done"]

    GUIDES_DIR.mkdir(parents=True, exist_ok=True)
    LABS_DIR.mkdir(parents=True, exist_ok=True)

    synced = 0
    for idx, d in enumerate(published_days):
        prev_d = published_days[idx - 1] if idx > 0 else None
        next_d = published_days[idx + 1] if idx + 1 < len(published_days) else None

        html_src = Path(d["output_html"]) if d.get("output_html") else None
        if html_src and html_src.exists():
            raw_html = html_src.read_text(encoding="utf-8")
            web_html = make_web_ready_html(raw_html, d, prev_d, next_d, total)
            (GUIDES_DIR / html_src.name).write_text(web_html, encoding="utf-8")
            synced += 1

    index_html = build_index_html(curriculum, published_days)
    INDEX_HTML_PATH.write_text(index_html, encoding="utf-8")
    REDIRECT_INDEX_PATH.write_text(build_redirect_html(), encoding="utf-8")
    print(f"Synced {synced} guide(s) and rebuilt {INDEX_HTML_PATH} ({len(published_days)}/{total} days live).")

    extra_stage = update_books_catalog(len(published_days), total)

    if args.no_push:
        return

    pull = run_git(["pull", "--rebase", "--autostash", "origin", "main"], check=False)
    if pull.returncode != 0:
        print("git pull --rebase failed:", pull.stderr, file=sys.stderr)
        sys.exit(pull.returncode)

    run_git(["add", str(GUIDES_SUBDIR), str(INDEX_SUBPATH), *extra_stage])
    diff_check = run_git(["diff", "--cached", "--quiet"], check=False)
    if diff_check.returncode == 0:
        print("No new changes in books/math-comp to commit.")
        return

    latest = published_days[-1] if published_days else None
    if latest:
        msg = f"books(math-comp): publish Day {latest['day']:02d} — {latest['title']} ({len(published_days)}/{total})"
    else:
        msg = "books(math-comp): initialize visual companion index"

    commit = run_git(["commit", "-m", msg])
    print(commit.stdout.strip())

    push = run_git(
        ["-c", "http.postBuffer=524288000", "-c", "http.version=HTTP/1.1", "push", "origin", "main"],
        check=False,
    )
    if push.returncode != 0:
        print("git push failed:", push.stderr or push.stdout, file=sys.stderr)
        sys.exit(push.returncode)
    print(push.stdout.strip() or push.stderr.strip() or "Pushed to origin/main.")

    print(f"Live index: {SITE_BASE_URL}/math-comp.html")
    if latest:
        if latest.get("output_html"):
            print(f"Latest HTML: {SITE_BASE_URL}/math-comp/{Path(latest['output_html']).name}")
        if latest.get("lab_file"):
            print(f"Latest Lab:  {GITHUB_LAB_BASE}/{Path(latest['lab_file']).name}")


if __name__ == "__main__":
    main()
