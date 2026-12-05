# Math & Computation Daily Visual Guide — 4-Pillar Style Guide

This guide synthesizes **Richard Feynman's First-Principles Pedagogy**, **Grant Sanderson's (3Blue1Brown) Visual Discovery**, **Google Gemma's Visual Guide**, and **Sebastian Raschka's Projected-Component Diagrams** for Avi Wigderson's *Mathematics and Computation* (2019).

---

## 1. Format, Scope & Cognitive Load
- **HTML ONLY**: Never generate infographic poster images and never invoke `image-generator`.
- **Concise & Scannable**: Target **~550–850 lines** of crisp, high-signal interactive HTML.
- **Chunked PDF Reading**: Read ONLY today's `pdf_pages` range (`pdftotext -f <p1> -l <p2> /Users/khoanguyen/Documents/Math_Comp_Daily_Guides/book.pdf -`). `pdf_page = book_page + 16`.
- **Cognitive Balance**: One focused subtopic (`1.1`, `3.5`, etc.) or single part (`Part 1` / `Part 2`) per day. Never dump a 10-page theorem list in one sitting.

## 2. Pillar 1 — Richard Feynman (Curriculum & Intuition First)
- **Hook with a Paradox / Real Question**: Open with something concrete and surprising (e.g., *"Why can a 5th-grader multiply two 500-digit primes in milliseconds, while the NSA can't factor the product?"*).
- **Strip Away Jargon Until the Mechanism Is Obvious**: Explain *why* a mathematician cared before introducing formal complexity classes or notation.
- **Feynman Check**: End the explanation arc with a compact **3-sentence plain-English checkpoint** ("If you explain today's idea at a coffee table without symbols, say this...").

## 3. Pillar 2 — Grant Sanderson / 3Blue1Brown (Discovery Before Definition)
- **Visual-First Proof/Intuition**: Build the visual picture or numerical puzzle *first*; let the formal definition emerge as the natural name for what the reader just saw.
- **Color-Coded Semantic Continuity**: Use consistent accent colors across equations, prose, and SVG components:
  - Input / Problem Instance: `#2563eb` / `#dbeafe` (sky blue)
  - Fast / Witness / Solution / Constructive: `#15803d` / `#c5f0b4` (mint green)
  - Machine / Verifier / Structural Math: `#7c3aed` / `#e9c5f5` (lavender)
  - Hardness / Enemy / Barrier / Explosion: `#dc2626` / `#fca5a5` (coral red)
  - Resource Knob / Focal Component: `#d97706` / `#fef3b0` (butter yellow)
- **Animated / Morphing Visuals**: Include at least one Play/Step/Slider visual showing a computation unfolding dynamically rather than static symbols alone.

## 4. Pillar 3 — Google Gemma + Sebastian Raschka (Layout, Palette & Architecture Diagrams)
Follow `/Users/khoanguyen/Documents/DL_Math_Daily_Infographics/gemma_style_reference.html`:
- Root scale: `html { scroll-behavior: smooth; font-size: 125%; }`
- Tailwind CDN: `<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>`
- Antigravity CSS vars ONLY in artifact HTML (do NOT declare `:root` fallbacks inside the artifact HTML; `publish_to_blog.py` injects `:root` variables when publishing to GitHub Pages).
- Layout: Sticky top docs header bar → 2-column grid (`max-w-[820px]` reading column + sticky right `"On This Page"` scroll-spy TOC) → Hero + soft blue Note box → short 1–3 sentence paragraphs alternating with white `gemma-stage` cards (`background: #ffffff; color: #111827; border: 1px solid var(--border); border-radius: 16px;`) → crisp `gemma-table` (`1.5px solid #1f2937`) → bottom 3-card `"What's Next"` grid.
- **Sebastian Raschka Projected-Component Diagram**: Keep the top-level overview diagram uncluttered, highlight ONE focal component (`#fef3b0` + bold dashed border), and project diverging guide rays (`<polygon fill="#dbeafe" opacity="0.35">` cone + dashed `#64748b` lines) outward into a zoomed-in detail panel beside or below it.

## 5. Pillar 4 — Retention Through Story & Creation ("You Create, You Remember")
Every daily guide MUST include both:
1. **Origin Story**: A vivid 1-paragraph human story of the invention, puzzle, or historical turning point behind today's idea (e.g., Turing 1936, Gauss 1805, RSA/Diffie-Hellman, Gödel, etc., grounded in Wigderson's text).
2. **Real-World Application / Hands-On Lab** (NOT a dry textbook proof exercise):
   - An interactive browser builder/experiment directly in a `gemma-stage` card, **AND/OR**
   - When `has_lab: true` (or algorithmic/real-world code applies), save a clean runnable Python script (standard library preferred) to:
     `/Users/khoanguyen/Documents/blog/books/math-comp/labs/day-XX-<slug>.py`
     record `"lab_file": "day-XX-<slug>.py"` in `curriculum.json`, and include a copyable preview card + link to `https://github.com/khoa-nd/blog/blob/main/books/math-comp/labs/day-XX-<slug>.py`.
