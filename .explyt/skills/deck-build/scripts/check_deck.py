#!/usr/bin/env python3
"""Check a deck built on the deck-build engine in a headless browser.

Usage:
  python .explyt/skills/deck-build/scripts/check_deck.py <slug-or-path> [--screens DIR] [--width 1920 --height 1080]

Serves the repository root on a temporary local port, opens decks/<slug>/index.html
and reports, per slide: overflow and elements outside the stage, text under 24px
(stage px), images without alt, .icon-list bullets without their own SVG icon or
with an icon repeated on the same slide, missing assertion headline, slides with
no visual element, WCAG contrast of text against its background (where the
background is a plain colour), demo content left from the template. Then it
checks the engine itself: keyboard navigation, #/N deep link, overview, notes
drawer, presenter sync and print mode.

With --screens DIR it saves one PNG per slide (all builds shown) and
slide-01-1280x720.png, the gallery thumbnail view.

Exit code 1 if any error is found; warnings alone exit 0.
Needs the `playwright` package and a Chromium-based browser.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import os
import re
import sys
import threading
from collections import defaultdict
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent.parent

# Runs inside the page for the current slide (all builds shown). Returns errors,
# warnings and the normalised markup of every icon for the deck-wide duplicate check.
SLIDE_PROBE = r"""
(i) => {
  const s = deck.slides[i];
  const errors = [], warnings = [];
  const sr = s.getBoundingClientRect();
  const scale = sr.width / 1920;
  const text = (el) => (el.textContent || '').replace(/\s+/g, ' ').trim();
  const short = (el) => {
    const t = text(el);
    const names = Array.from(el.classList).filter((c) => !/^(overflow-el|is-shown)$/.test(c));
    return el.tagName.toLowerCase() + (names.length ? '.' + names.join('.') : '') + (t ? ` "${t.length > 36 ? t.slice(0, 36) + '...' : t}"` : '');
  };
  const isShown = (el) => {
    if (el.closest('.notes')) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility !== 'visible') return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const cls = s.classList;
  const has = (...names) => names.some((n) => cls.contains(n));

  // Overflow: element boxes outside the stage or clipped by their container. Element boxes,
  // not scrollWidth, because decorative pseudo-elements may bleed off the stage on purpose.
  const outside = [], clipped = [], spilled = [];
  for (const el of s.querySelectorAll('*')) {
    if (el.closest('.notes, [data-bleed]') || (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') || !isShown(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.left < sr.left - 1 || r.top < sr.top - 1 || r.right > sr.right + 1 || r.bottom > sr.bottom + 1) { outside.push(el); continue; }
    const cs = getComputedStyle(el);
    if (el.tagName.toLowerCase() === 'svg' || cs.display === 'inline' || !el.clientHeight) continue;
    if (cs.overflow !== 'visible') { if (el.scrollHeight > el.clientHeight + 2 || el.scrollWidth > el.clientWidth + 2) clipped.push(el); }
    else {
      // In-flow children hanging below their container (line boxes of tight headings do not count).
      const by = Math.max(0, ...Array.from(el.children).filter((c) => isShown(c) && !/absolute|fixed/.test(getComputedStyle(c).position))
        .map((c) => (c.getBoundingClientRect().bottom - r.bottom) / scale));
      if (by > 4) spilled.push([el, Math.round(by)]);
    }
  }
  // Report the outermost offenders only.
  const outermost = (list) => list.filter((el) => !list.some((o) => o !== el && o.contains(el)));
  outermost(outside).slice(0, 4).forEach((el) => {
    const r = el.getBoundingClientRect();
    const by = Math.round(Math.max(sr.left - r.left, sr.top - r.top, r.right - sr.right, r.bottom - sr.bottom) / scale);
    errors.push(`overflow: ${short(el)} extends ${by}px outside the stage`);
  });
  outermost(clipped).slice(0, 4).forEach((el) => errors.push(`overflow: content clipped inside ${short(el)}`));
  // A squeezed box whose content hangs below it overlaps whatever comes next.
  spilled.filter(([el]) => !spilled.some(([o]) => o !== el && el.contains(o))).slice(0, 4)
    .forEach(([el, by]) => errors.push(`overflow: content of ${short(el)} spills ${by}px below its box`));

  // Text size, measured in stage px (SVG text through its transform).
  const tiny = [];
  const walker = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
  const textEls = new Set();
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (!n.nodeValue.trim()) continue;
    const el = n.parentElement;
    if (!el || textEls.has(el) || !isShown(el)) continue;
    textEls.add(el);
    let px = parseFloat(getComputedStyle(el).fontSize);
    if (el instanceof SVGElement && el.getScreenCTM) {
      const m = el.getScreenCTM();
      if (m) px = px * Math.hypot(m.a, m.b) / scale;
    }
    if (px < 23.5) tiny.push(`${short(el)} at ${Math.round(px * 10) / 10}px`);
  }
  if (tiny.length) errors.push(`text smaller than 24px: ` + tiny.slice(0, 3).join('; ') + (tiny.length > 3 ? ` (+${tiny.length - 3} more)` : ''));

  // Images and SVG figures need text alternatives.
  s.querySelectorAll('img').forEach((img) => { if (!img.hasAttribute('alt')) errors.push(`image without alt: ${img.getAttribute('src') || '(no src)'}`); });
  s.querySelectorAll('svg[role="img"]').forEach((svg) => {
    if (!svg.getAttribute('aria-label') && !svg.getAttribute('aria-labelledby') && !svg.querySelector(':scope > title'))
      warnings.push(`svg with role="img" has no aria-label or <title>`);
  });

  // Bullets: every .icon-list item starts with its own unique inline SVG icon.
  const normalise = (svg) => {
    const c = svg.cloneNode(true);
    [c, ...c.querySelectorAll('*')].forEach((e) => {
      for (const a of Array.from(e.attributes)) {
        if (/^(class|style|id|role|focusable|width|height|aria-.*|data-.*)$/.test(a.name)) e.removeAttribute(a.name);
      }
    });
    return c.outerHTML.replace(/>\s+</g, '><').replace(/\s+/g, ' ').trim().toLowerCase();
  };
  const icons = [];
  s.querySelectorAll('.icon-list').forEach((list) => {
    const seen = new Map();
    list.querySelectorAll(':scope > li').forEach((li, k) => {
      const first = li.firstElementChild;
      if (!first || first.tagName.toLowerCase() !== 'svg' || !first.classList.contains('icon')) {
        errors.push(`bullet ${k + 1} ("${text(li).slice(0, 30)}") does not start with its own <svg class="icon">`);
        return;
      }
      if (first.getAttribute('aria-hidden') !== 'true') warnings.push(`bullet ${k + 1} icon lacks aria-hidden="true"`);
      const key = normalise(first);
      if (seen.has(key)) errors.push(`bullets ${seen.get(key)} and ${k + 1} use the same icon`);
      else seen.set(key, k + 1);
    });
  });
  s.querySelectorAll('svg.icon').forEach((svg) => { if (!svg.closest('[aria-hidden="true"]:not(svg)')) icons.push(normalise(svg)); });
  s.querySelectorAll('ul:not(.icon-list) > li, ol:not(.icon-list) > li').forEach((li) => {
    if (getComputedStyle(li).listStyleType !== 'none' && isShown(li)) warnings.push(`plain bullet "${text(li).slice(0, 30)}": use <ul class="icon-list"> with an icon per item`);
  });

  // Assertion headline.
  const headless = has('l-title', 'l-section', 'l-quote') || s.hasAttribute('data-no-headline');
  const heading = s.querySelector('h1, h2');
  if (!headless) {
    if (!heading || !text(heading)) errors.push('no headline: add an <h2> that states the takeaway as a sentence');
    else if (text(heading).split(' ').length < 4) warnings.push(`headline "${text(heading)}" reads like a topic label; state the takeaway`);
  }

  // A visual on every content slide.
  const visualSel = 'svg, img, canvas, video, picture, figure, [class*="diagram"], [class*="chart"], .visual, .timeline, .flow, .versus, .lanes, .cards, .bars, .donut';
  const noVisualOk = has('l-title', 'l-section', 'l-question', 'l-credits') || s.hasAttribute('data-no-visual');
  if (!noVisualOk && !Array.from(s.querySelectorAll(visualSel)).some((el) => !el.closest('.notes')))
    warnings.push('no visual element (svg, img, figure, diagram, chart): add one focal visual');

  // Contrast where the background is a plain colour.
  const parse = (c) => {
    const m = /^rgba?\(([^)]+)\)$/.exec(c);
    if (!m) return null;
    const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(parseFloat);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  };
  const over = (top, under) => {
    const a = top[3];
    return [0, 1, 2].map((k) => top[k] * a + under[k] * (1 - a)).concat(1);
  };
  const lum = (c) => {
    const ch = c.slice(0, 3).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };
  const background = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage !== 'none') return null;
      const c = parse(cs.backgroundColor);
      if (!c) return null;
      if (c[3] > 0) layers.push(c);
      if (c[3] >= 1) break;
    }
    let base = [255, 255, 255, 1];
    for (let k = layers.length - 1; k >= 0; k--) base = over(layers[k], base);
    return base;
  };
  const lowContrast = [];
  textEls.forEach((el) => {
    if (el.closest('svg') && !(el instanceof SVGTextElement || el.closest('text'))) return;
    const cs = getComputedStyle(el);
    const fg = parse(el instanceof SVGElement ? cs.fill : cs.color);
    if (!fg || fg[3] === 0) return;
    const bg = background(el instanceof SVGElement ? el.closest('svg').parentElement : el);
    if (!bg) return;
    const f = fg[3] < 1 ? over(fg, bg) : fg;
    const l1 = lum(f), l2 = lum(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const px = parseFloat(cs.fontSize), weight = parseInt(cs.fontWeight, 10) || 400;
    const need = px >= 32 || (px >= 24 && weight >= 700) ? 3 : 4.5;
    if (ratio < need) lowContrast.push(`${short(el)} ${ratio.toFixed(2)}:1 (needs ${need}:1)`);
  });
  lowContrast.slice(0, 3).forEach((m) => errors.push(`low contrast: ${m}`));
  if (lowContrast.length > 3) errors.push(`low contrast: ${lowContrast.length - 3} more element(s)`);

  // Notes must never render on the slide.
  s.querySelectorAll('.notes').forEach((n) => { if (getComputedStyle(n).display !== 'none') errors.push('speaker notes are visible on the slide'); });
  if (!/^s-/.test(s.id || '') || /^s-\d+$/.test(s.id)) warnings.push(`slide id "${s.id || ''}" is missing or not meaningful (use s-<topic>)`);

  return { id: s.id, label: deck.labels[i], errors, warnings, icons, demo: s.hasAttribute('data-demo'), hasNotes: !!(s.querySelector('.notes') && text(s.querySelector('.notes'))) };
}
"""

DECK_PROBE = r"""
() => {
  const errors = [];
  const lang = document.documentElement.getAttribute('lang');
  if (!lang) errors.push('<html> has no lang attribute');
  const ids = deck.slides.map((s) => s.id);
  const dup = ids.filter((id, k) => ids.indexOf(id) !== k);
  if (dup.length) errors.push('duplicate slide ids: ' + [...new Set(dup)].join(', '));
  const need = ['meta[name="description"]', 'meta[property="og:title"]', 'meta[property="og:description"]', 'meta[property="og:image"]', 'meta[name="theme-color"]', 'link[rel="icon"]'];
  const missing = need.filter((q) => !document.querySelector(q));
  if (missing.length) errors.push('missing head tags: ' + missing.join(', '));
  return { lang, total: deck.total, errors };
}
"""


def configure_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            if os.environ.get("PYTHONIOENCODING"):
                stream.reconfigure(errors="backslashreplace")
            else:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def find_repo_root() -> Path:
    for start in (Path.cwd(), SKILL_DIR):
        for candidate in (start, *start.parents):
            if (candidate / "tools" / "build_catalog.py").is_file() and (candidate / "decks").is_dir():
                return candidate
    raise SystemExit("error: cannot find the presentations repository (a folder with tools/build_catalog.py and decks/)")


def resolve_deck(repo: Path, target: str) -> Path:
    """Return the deck's HTML file: decks/<slug>/index.html, a deck folder's index.html or the given .html file."""
    path = Path(target)
    for c in (path, repo / path, repo / "decks" / target):
        c = c.resolve()
        if c.is_dir():
            c = c / "index.html"
        if c.is_file() and c.suffix == ".html":
            if repo.resolve() not in c.parents:
                raise SystemExit(f"error: {c} is outside the repository {repo}")
            return c
    raise SystemExit(f"error: no deck found for {target!r} (looked for decks/{target}/index.html)")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - base class signature
        pass


def start_server(root: Path) -> http.server.ThreadingHTTPServer:
    handler = functools.partial(QuietHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def launch_browser(playwright: Any) -> Any:
    failures = []
    for label, options in (("bundled Chromium", {}), ("Google Chrome", {"channel": "chrome"}), ("Microsoft Edge", {"channel": "msedge"})):
        try:
            browser = playwright.chromium.launch(headless=True, **options)
            print(f"Browser: {label} {browser.version}")
            return browser
        except Exception as exc:  # noqa: BLE001 - try the next browser, report all failures together
            failures.append(f"  - {label}: {(str(exc).strip().splitlines() or [type(exc).__name__])[0]}")
    raise SystemExit("error: no Chromium-based browser could be started.\n" + "\n".join(failures)
                     + "\nInstall one with: python -m playwright install chromium")


class Report:
    def __init__(self) -> None:
        self.deck_errors: list[str] = []
        self.deck_warnings: list[str] = []
        self.engine: list[tuple[str, bool, str]] = []
        self.slides: list[dict[str, Any]] = []

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.engine.append((name, ok, detail))

    @property
    def error_count(self) -> int:
        return (len(self.deck_errors) + sum(len(s["errors"]) for s in self.slides)
                + sum(1 for _, ok, _ in self.engine if not ok))

    @property
    def warning_count(self) -> int:
        return len(self.deck_warnings) + sum(len(s["warnings"]) for s in self.slides)


def wait_ready(page: Any) -> None:
    page.wait_for_function("() => window.deck && document.readyState === 'complete'", timeout=30_000)
    page.evaluate("() => document.fonts.ready.then(() => true)")


def run_engine_checks(context: Any, url: str, page: Any, total: int, report: Report) -> None:
    state = lambda p: p.evaluate("() => [deck.index, deck.step]")  # noqa: E731
    page.evaluate("() => deck.go(0)")

    # Keyboard: ArrowRight walks builds then slides; End/Home jump; hash follows.
    # A deck with a single slide (new_deck.py --blank) has nowhere to go: every key must keep it there.
    last = total - 1
    page.keyboard.press("ArrowRight")
    ok = state(page) == [min(1, last), 0]
    page.keyboard.press("PageDown")
    if total > 1:
        expect = [1, 1] if page.evaluate("() => deck.steps(1)") else [min(2, last), 0]
        ok = ok and state(page) == expect
    page.keyboard.press("PageUp")
    page.keyboard.press("ArrowLeft")
    ok = ok and state(page) == [0, 0]
    page.keyboard.press("End")
    at_end = state(page)
    ok = ok and at_end[0] == total - 1
    page.keyboard.press("Shift+Space")
    ok = ok and (total == 1 or state(page) < at_end)
    page.keyboard.press("Home")
    ok = ok and state(page) == [0, 0] and page.evaluate("() => location.hash") == "#/1"
    report.check("keyboard navigation (arrows, PgUp/PgDn, Space, Home/End, #/N hash)", ok)

    # Deep link survives reload.
    target = min(3, total)
    deep = context.new_page()
    deep.goto(f"{url}#/{target}", wait_until="load")
    wait_ready(deep)
    got = deep.evaluate("() => deck.index") + 1
    deep.reload(wait_until="load")
    wait_ready(deep)
    got_after = deep.evaluate("() => deck.index") + 1
    deep.close()
    report.check(f"deep link #/{target} (and after reload)", got == target == got_after, f"opened slide {got}, after reload {got_after}")

    # Overview.
    page.keyboard.press("o")
    tiles = page.evaluate("() => document.getElementById('overview').hidden ? -1 : document.querySelectorAll('#ov-grid .ov-tile').length")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("Enter")
    after = page.evaluate("() => [document.getElementById('overview').hidden, deck.index]")
    page.keyboard.press("o")
    page.keyboard.press("Escape")
    closed = page.evaluate("() => document.getElementById('overview').hidden")
    ok = tiles == total and after == [True, min(1, total - 1)] and closed
    report.check("overview (O, arrows, Enter, Esc)", ok, f"tiles={tiles}, after Enter={after}, closed={closed}")

    # Notes drawer.
    page.evaluate("() => deck.go(0)")
    page.keyboard.press("n")
    drawer = page.evaluate("() => { const d = document.getElementById('notes-drawer'); return [!d.hidden, d.textContent.trim().length]; }")
    page.keyboard.press("n")
    hidden = page.evaluate("() => document.getElementById('notes-drawer').hidden")
    report.check("notes drawer (N)", drawer[0] and drawer[1] > 0 and hidden, f"open={drawer[0]}, text={drawer[1]} chars")

    # Help overlay and blackout.
    page.keyboard.press("?")
    help_open = page.evaluate("() => !document.getElementById('help').hidden && !!document.querySelector('#help a[href=\"../../\"]')")
    page.keyboard.press("Escape")
    page.keyboard.press("b")
    black = page.evaluate("() => !document.getElementById('blackout').hidden")
    page.keyboard.press("b")
    report.check("help overlay (?) with link to all presentations, blackout (B)", help_open and black)

    # Presenter sync, both ways.
    presenter = context.new_page()
    presenter.goto(url.split("#")[0] + "?presenter", wait_until="load")
    wait_ready(presenter)
    page.evaluate("() => deck.go(Math.min(2, deck.total - 1))")
    want = min(2, total - 1)
    try:
        presenter.wait_for_function(f"() => deck.index === {want}", timeout=3000)
        forward = True
    except Exception:  # noqa: BLE001 - reported as a failed check
        forward = False
    presenter.evaluate("() => deck.go(0)")
    try:
        page.wait_for_function("() => deck.index === 0", timeout=3000)
        backward = True
    except Exception:  # noqa: BLE001
        backward = False
    frames = presenter.evaluate("() => document.querySelectorAll('.presenter iframe').length")
    presenter.close()
    report.check("presenter window sync (audience <-> ?presenter)", forward and backward and frames == 2,
                 f"audience->presenter={forward}, presenter->audience={backward}")

    # Print: every slide visible, one per page, chrome and notes hidden.
    page.emulate_media(media="print")
    printed = page.evaluate("""() => {
      const bad = [];
      deck.slides.forEach((s, i) => {
        const cs = getComputedStyle(s);
        if (cs.visibility !== 'visible' || cs.opacity !== '1' || Math.round(s.getBoundingClientRect().height) !== 1080) bad.push(i + 1);
        s.querySelectorAll('[data-step]').forEach((el) => { if (getComputedStyle(el).opacity !== '1') bad.push(i + 1); });
        s.querySelectorAll('.notes').forEach((n) => { if (getComputedStyle(n).display !== 'none') bad.push(i + 1); });
      });
      const chrome = ['.progress', '.counter', '.home-link', '.fs-btn'].filter((q) => { const e = document.querySelector(q); return e && getComputedStyle(e).display !== 'none'; });
      return { bad: [...new Set(bad)], chrome };
    }""")
    pages = None
    try:
        pdf = page.pdf(prefer_css_page_size=True, print_background=True)
        pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf))
    except Exception:  # noqa: BLE001 - PDF needs headless Chromium; the CSS check above still counts
        pass
    page.emulate_media(media="screen")
    ok = not printed["bad"] and not printed["chrome"] and (pages is None or pages == total)
    detail = f"slides not printable: {printed['bad']}; chrome shown: {printed['chrome']}; PDF pages: {pages}"
    report.check("print / PDF (one slide per page, builds shown, notes hidden)", ok, detail)


def main(argv: list[str] | None = None) -> int:
    configure_console()
    parser = argparse.ArgumentParser(prog="check_deck.py", description="Check a deck in a headless browser.")
    parser.add_argument("deck", help="deck slug (decks/<slug>/) or a path to the deck folder or its index.html")
    parser.add_argument("--screens", metavar="DIR", help="save a PNG per slide and a 1280x720 thumbnail of slide 1 into DIR")
    parser.add_argument("--width", type=int, default=1920, help="viewport width (default 1920)")
    parser.add_argument("--height", type=int, default=1080, help="viewport height (default 1080)")
    args = parser.parse_args(argv)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("error: needs the Playwright package: python -m pip install playwright && python -m playwright install chromium", file=sys.stderr)
        return 2

    repo = find_repo_root()
    rel = resolve_deck(repo, args.deck).relative_to(repo.resolve()).as_posix()
    screens = Path(args.screens).resolve() if args.screens else None
    if screens:
        screens.mkdir(parents=True, exist_ok=True)

    server = start_server(repo)
    url = f"http://127.0.0.1:{server.server_address[1]}/{rel}"
    report = Report()
    console_errors: list[str] = []
    failed_requests: list[str] = []
    print(f"Deck: {rel}  viewport {args.width}x{args.height}")

    try:
        with sync_playwright() as p:
            browser = launch_browser(p)
            context = browser.new_context(viewport={"width": args.width, "height": args.height},
                                          device_scale_factor=1, reduced_motion="reduce")
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: console_errors.append(f"uncaught: {e}"))
            page.on("requestfailed", lambda r: failed_requests.append(f"{r.url} ({r.failure})"))
            page.on("response", lambda r: failed_requests.append(f"{r.url} (HTTP {r.status})") if r.status >= 400 else None)
            page.goto(url, wait_until="networkidle", timeout=60_000)
            try:
                wait_ready(page)
            except Exception:  # noqa: BLE001
                print("error: window.deck not found: the page does not run the deck-build engine", file=sys.stderr)
                return 1

            info = page.evaluate(DECK_PROBE)
            total = info["total"]
            report.deck_errors.extend(info["errors"])

            for i in range(total):
                page.evaluate("(i) => deck.go(i, Infinity)", i)
                page.wait_for_timeout(30)
                result = page.evaluate(SLIDE_PROBE, i)
                report.slides.append(result)
                if screens:
                    page.screenshot(path=str(screens / f"slide-{i + 1:02d}.png"), animations="disabled")

            # Deck-wide icon reuse.
            where: dict[str, list[int]] = defaultdict(list)
            for k, s in enumerate(report.slides):
                for key in set(s["icons"]):
                    where[key].append(k + 1)
            reused = [v for v in where.values() if len(v) > 1]
            for slides_with_icon in reused:
                report.deck_warnings.append(f"the same icon appears on slides {', '.join(map(str, slides_with_icon))}")
            silent = [k + 1 for k, s in enumerate(report.slides) if not s["hasNotes"]]
            if silent and len(silent) < total:
                report.deck_warnings.append(f"slides without speaker notes: {', '.join(map(str, silent))}")
            demo = sum(1 for s in report.slides if s["demo"])
            if demo:
                report.deck_warnings.append(f"{demo} demo slide(s) from the template are left (data-demo): replace or delete them")

            run_engine_checks(context, url, page, total, report)

            if screens:
                thumb_ctx = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1, reduced_motion="reduce")
                thumb = thumb_ctx.new_page()
                thumb.goto(url, wait_until="networkidle")
                wait_ready(thumb)
                thumb.wait_for_timeout(200)
                thumb.screenshot(path=str(screens / "slide-01-1280x720.png"), animations="disabled")
                thumb_ctx.close()

            context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    report.deck_errors.extend(f"console: {m}" for m in console_errors)
    report.deck_errors.extend(f"failed request: {m}" for m in failed_requests if "favicon.ico" not in m)

    # ---- output
    print(f"\n{'#':>3}  {'id':<22} {'E':>2} {'W':>2}  first issue")
    for k, s in enumerate(report.slides):
        first = (s["errors"] or s["warnings"] or ["ok"])[0]
        print(f"{k + 1:>3}  {s['id'][:22]:<22} {len(s['errors']):>2} {len(s['warnings']):>2}  {first[:90]}")

    details = [(k + 1, s) for k, s in enumerate(report.slides) if s["errors"] or s["warnings"]]
    if details:
        print("\nDetails:")
        for n, s in details:
            for m in s["errors"]:
                print(f"  slide {n} ERROR  {m}")
            for m in s["warnings"]:
                print(f"  slide {n} warn   {m}")
    if report.deck_errors or report.deck_warnings:
        print("\nDeck:")
        for m in report.deck_errors:
            print(f"  ERROR  {m}")
        for m in report.deck_warnings:
            print(f"  warn   {m}")
    print("\nEngine:")
    for name, ok, detail in report.engine:
        print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  ({detail})"))
    if screens:
        print(f"\nScreenshots: {screens}")
    print(f"\n{report.error_count} error(s), {report.warning_count} warning(s) in {len(report.slides)} slide(s).")
    return 1 if report.error_count else 0


if __name__ == "__main__":
    sys.exit(main())
