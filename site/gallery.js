// Presentations gallery: loads decks/catalog.json and renders searchable, filterable deck cards.
// Catalog strings are always inserted with textContent, never as HTML.
(() => {
  "use strict";

  const CATALOG_URL = "decks/catalog.json";
  const SLUG_RE = /^[a-z0-9]+(-[a-z0-9]+)*$/;
  const MODES = ["discussion", "talk", "chill"];
  const MODE_LABELS = { discussion: "Discussion", talk: "Talk", chill: "Chill" };
  const SORTS = ["newest", "oldest", "title"];
  const GROUPS = ["mode", "lang", "tag"];

  const $ = (selector, root = document) => root.querySelector(selector);
  const els = {
    controls: $(".controls"),
    search: $("#search"),
    sort: $("#sort"),
    results: $("#results"),
    count: $("#result-count"),
    resetTop: $("#reset-top"),
    draftsNote: $(".drafts-note"),
    groups: Object.fromEntries(GROUPS.map((g) => [g, $(`.filter-group[data-group="${g}"]`)])),
  };

  const langNames = (() => {
    try { return new Intl.DisplayNames(["en"], { type: "language" }); } catch { return null; }
  })();
  const dateFormat = new Intl.DateTimeFormat("en", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
  const collator = new Intl.Collator("en", { sensitivity: "base", numeric: true });

  let decks = [];
  const state = { q: "", sort: "newest", drafts: false, mode: new Set(), lang: new Set(), tag: new Set() };

  // ------------------------------------------------------------------ helpers

  function el(tag, props = {}, children = []) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (value == null || value === false) continue;
      if (key === "text") node.textContent = value;
      else if (key === "className") node.className = value;
      else if (key === "dataset") Object.assign(node.dataset, value);
      else node.setAttribute(key, value === true ? "" : String(value));
    }
    for (const child of [].concat(children)) if (child) node.append(child);
    return node;
  }

  // Lowercase and drop diacritics so "ё" matches "е" and "é" matches "e"; "й" is a letter of its own and stays.
  function normalize(text) {
    return String(text)
      .toLocaleLowerCase()
      .normalize("NFD")
      .replace(/\u0438\u0306/g, "\u0439")
      .replace(/\p{M}/gu, "");
  }

  function langLabel(code) {
    try { return (langNames && langNames.of(code)) || code; } catch { return code; }
  }

  function formatDate(iso) {
    const [y, m, d] = iso.split("-").map(Number);
    return dateFormat.format(new Date(Date.UTC(y, m - 1, d)));
  }

  function plural(n, word) {
    return `${n} ${word}${n === 1 ? "" : "s"}`;
  }

  function toDeck(raw) {
    if (!raw || typeof raw !== "object" || typeof raw.slug !== "string" || !SLUG_RE.test(raw.slug)) return null;
    const str = (v) => (typeof v === "string" ? v : "");
    const deck = {
      slug: raw.slug,
      title: str(raw.title) || raw.slug,
      description: str(raw.description),
      lang: str(raw.lang) || "und",
      date: /^\d{4}-\d{2}-\d{2}$/.test(str(raw.date)) ? raw.date : "",
      mode: MODES.includes(raw.mode) ? raw.mode : "talk",
      status: raw.status === "draft" ? "draft" : "published",
      tags: Array.isArray(raw.tags) ? raw.tags.filter((t) => typeof t === "string") : [],
      audience: str(raw.audience),
      duration: Number.isInteger(raw.duration_min) ? raw.duration_min : null,
      slides: Number.isInteger(raw.slides) ? raw.slides : null,
      // Built from the slug so the links always stay relative to the site root.
      url: `decks/${raw.slug}/`,
      preview: raw.preview ? `decks/${raw.slug}/preview.png` : null,
    };
    deck.haystack = normalize([deck.title, deck.description, deck.slug, ...deck.tags].join("\n"));
    return deck;
  }

  // ------------------------------------------------------------------ URL state

  function readUrl() {
    const params = new URLSearchParams(location.search);
    state.q = params.get("q") || "";
    state.sort = SORTS.includes(params.get("sort")) ? params.get("sort") : "newest";
    state.drafts = params.get("drafts") === "1";
    for (const group of GROUPS) {
      state[group] = new Set((params.get(group) || "").split(",").map((v) => v.trim()).filter(Boolean));
    }
  }

  function writeUrl() {
    const params = new URLSearchParams();
    if (state.q) params.set("q", state.q);
    for (const group of GROUPS) if (state[group].size) params.set(group, [...state[group]].sort().join(","));
    if (state.sort !== "newest") params.set("sort", state.sort);
    if (state.drafts) params.set("drafts", "1");
    const query = params.toString().replace(/%2C/g, ",");
    history.replaceState(null, "", `${location.pathname}${query ? `?${query}` : ""}${location.hash}`);
  }

  // ------------------------------------------------------------------ filtering

  function pool() {
    return state.drafts ? decks : decks.filter((d) => d.status !== "draft");
  }

  function matches(deck) {
    if (state.mode.size && !state.mode.has(deck.mode)) return false;
    if (state.lang.size && !state.lang.has(deck.lang)) return false;
    if (state.tag.size && !deck.tags.some((t) => state.tag.has(t))) return false;
    const terms = normalize(state.q).split(/\s+/).filter(Boolean);
    return terms.every((term) => deck.haystack.includes(term));
  }

  function sortDecks(list) {
    const byNewest = (a, b) => b.date.localeCompare(a.date) || a.slug.localeCompare(b.slug);
    const sorters = {
      newest: byNewest,
      oldest: (a, b) => a.date.localeCompare(b.date) || a.slug.localeCompare(b.slug),
      title: (a, b) => collator.compare(a.title, b.title) || byNewest(a, b),
    };
    return [...list].sort(sorters[state.sort]);
  }

  function isFiltered() {
    return Boolean(state.q.trim()) || GROUPS.some((g) => state[g].size);
  }

  // ------------------------------------------------------------------ chips

  function buildChips() {
    const source = pool();
    const counts = { mode: new Map(), lang: new Map(), tag: new Map() };
    for (const deck of source) {
      counts.mode.set(deck.mode, (counts.mode.get(deck.mode) || 0) + 1);
      counts.lang.set(deck.lang, (counts.lang.get(deck.lang) || 0) + 1);
      for (const tag of deck.tags) counts.tag.set(tag, (counts.tag.get(tag) || 0) + 1);
    }
    // Drop selections that no longer exist in the data (e.g. a stale shared link).
    for (const group of GROUPS) for (const value of state[group]) if (!counts[group].has(value)) state[group].delete(value);

    const order = {
      mode: (a, b) => MODES.indexOf(a[0]) - MODES.indexOf(b[0]),
      lang: (a, b) => b[1] - a[1] || collator.compare(langLabel(a[0]), langLabel(b[0])),
      tag: (a, b) => b[1] - a[1] || a[0].localeCompare(b[0]),
    };
    const label = { mode: (v) => MODE_LABELS[v], lang: langLabel, tag: (v) => `#${v}` };

    for (const group of GROUPS) {
      const entries = [...counts[group]].sort(order[group]);
      const container = $(".chips", els.groups[group]);
      container.replaceChildren(
        ...entries.map(([value, count]) =>
          el("button", {
            type: "button",
            className: "chip",
            "aria-pressed": String(state[group].has(value)),
            dataset: group === "mode" ? { mode: value, group, value } : { group, value },
          }, [
            group === "mode" ? el("span", { className: "chip__dot", "aria-hidden": "true" }) : null,
            el("span", { text: label[group](value) }),
            el("span", { className: "chip__count", text: String(count), "aria-label": `, ${plural(count, "deck")}` }),
          ]),
        ),
      );
      // A group with a single option filters nothing, so hide it.
      els.groups[group].hidden = entries.length < 2;
    }
  }

  function syncChips() {
    for (const chip of els.controls.querySelectorAll(".chip")) {
      chip.setAttribute("aria-pressed", String(state[chip.dataset.group].has(chip.dataset.value)));
    }
  }

  // ------------------------------------------------------------------ cards

  function placeholder(deck) {
    return el("div", { className: "placeholder", "aria-hidden": "true" }, [
      el("span", { className: "placeholder__title", lang: deck.lang, text: deck.title }),
    ]);
  }

  function card(deck, index) {
    const titleId = `deck-${deck.slug}-title`;
    const descId = `deck-${deck.slug}-desc`;

    const preview = el("div", { className: "card__preview" });
    if (deck.preview) {
      const img = el("img", {
        className: "card__img",
        src: deck.preview,
        alt: "",
        width: 1280,
        height: 720,
        loading: index < 3 ? "eager" : "lazy",
        decoding: "async",
      });
      img.addEventListener("error", () => img.replaceWith(placeholder(deck)), { once: true });
      preview.append(img);
    } else {
      preview.append(placeholder(deck));
    }
    preview.append(
      el("div", { className: "card__badges", lang: "en" }, [
        el("span", { className: "badge badge--mode", text: MODE_LABELS[deck.mode] }),
        el("span", { className: "badge badge--lang", title: langLabel(deck.lang), "aria-label": langLabel(deck.lang), text: deck.lang }),
        deck.status === "draft" ? el("span", { className: "badge badge--draft", text: "Draft" }) : null,
      ]),
    );

    // The card carries the deck's language; interface words inside it stay English.
    const meta = el("p", { className: "card__meta", lang: "en" }, [
      deck.date ? el("time", { datetime: deck.date, text: formatDate(deck.date) }) : null,
      deck.duration ? el("span", { text: `${deck.duration} min` }) : null,
      deck.slides ? el("span", { text: plural(deck.slides, "slide") }) : null,
      deck.audience ? el("span", { lang: deck.lang, text: deck.audience }) : null,
    ]);

    const body = el("div", { className: "card__body" }, [
      el("h2", { className: "card__title", id: titleId, text: deck.title }),
      meta,
      deck.description ? el("p", { className: "card__desc", id: descId, text: deck.description }) : null,
      deck.tags.length
        ? el("ul", { className: "card__tags", "aria-label": "Tags", lang: "en" }, deck.tags.map((t) => el("li", { text: t })))
        : null,
    ]);

    const link = el("a", {
      className: "card__link",
      href: deck.url,
      "aria-labelledby": titleId,
      "aria-describedby": deck.description ? descId : null,
    }, [el("div", { className: "card__stack" }, preview), body]);

    const item = el("li", { className: "card", lang: deck.lang, dataset: { mode: deck.mode } }, link);
    item.style.setProperty("--i", String(index));
    return item;
  }

  // ------------------------------------------------------------------ states

  function stateArt() {
    return el("div", { className: "state__art", "aria-hidden": "true" }, [el("span"), el("span"), el("span")]);
  }

  function showEmptyCollection() {
    els.controls.hidden = true;
    els.results.replaceChildren(
      el("div", { className: "state state--empty" }, [
        stateArt(),
        el("h2", { className: "state__title", text: "No decks yet" }),
        el("p", { text: "Presentations will appear here once they are published." }),
      ]),
    );
  }

  function showNoMatches() {
    const reset = el("button", { type: "button", className: "button", text: "Reset filters" });
    reset.addEventListener("click", () => {
      resetFilters();
      els.search.focus();
    });
    return el("div", { className: "state state--nomatch" }, [
      stateArt(),
      el("h2", { className: "state__title", text: "Nothing matches" }),
      el("p", { text: "No deck fits this search and these filters. Try fewer words or remove a filter." }),
      reset,
    ]);
  }

  function showError(error) {
    els.controls.hidden = true;
    const children = [stateArt(), el("h2", { className: "state__title", text: "The deck list could not be loaded" })];
    if (location.protocol === "file:") {
      children.push(
        el("p", { text: "This page was opened as a local file, and browsers block it from reading the catalog. Serve the folder over HTTP instead:" }),
        el("pre", {}, el("code", { text: "python -m http.server 8000" })),
        el("p", { text: "Then open http://localhost:8000/ in the browser." }),
      );
    } else {
      children.push(
        el("p", {}, ["The gallery reads ", el("code", { text: CATALOG_URL }), ". Check that it exists and is valid JSON, then reload the page."]),
      );
    }
    children.push(el("p", { className: "state__detail", text: String(error && error.message ? error.message : error) }));
    els.results.replaceChildren(el("div", { className: "state state--error", role: "alert" }, children));
  }

  // ------------------------------------------------------------------ render

  function render() {
    const source = pool();
    if (!source.length) {
      showEmptyCollection();
      return;
    }
    els.controls.hidden = false;
    const visible = sortDecks(source.filter(matches));
    const filtered = isFiltered();

    els.count.textContent = filtered
      ? `${visible.length} of ${plural(source.length, "deck")}`
      : plural(source.length, "deck");
    els.resetTop.hidden = !filtered;
    els.draftsNote.hidden = !state.drafts;

    els.results.replaceChildren(
      visible.length ? el("ul", { className: "grid" }, visible.map(card)) : showNoMatches(),
    );
  }

  function update() {
    writeUrl();
    syncChips();
    render();
  }

  function resetFilters() {
    state.q = "";
    for (const group of GROUPS) state[group].clear();
    els.search.value = "";
    update();
  }

  // ------------------------------------------------------------------ events

  function bindEvents() {
    els.search.addEventListener("input", () => {
      state.q = els.search.value;
      update();
    });
    els.search.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && els.search.value) {
        event.preventDefault();
        els.search.value = "";
        state.q = "";
        update();
      }
    });
    els.sort.addEventListener("change", () => {
      state.sort = els.sort.value;
      update();
    });
    els.controls.addEventListener("click", (event) => {
      const chip = event.target.closest(".chip");
      if (!chip) return;
      const set = state[chip.dataset.group];
      if (set.has(chip.dataset.value)) set.delete(chip.dataset.value);
      else set.add(chip.dataset.value);
      update();
    });
    els.resetTop.addEventListener("click", () => {
      resetFilters();
      els.search.focus();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || els.controls.hidden) return;
      const target = event.target;
      if (target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))) return;
      event.preventDefault();
      els.search.focus();
    });
  }

  // ------------------------------------------------------------------ start

  async function start() {
    const year = $("#year");
    if (year) year.textContent = String(new Date().getFullYear());

    readUrl();
    els.search.value = state.q;
    els.sort.value = state.sort;
    bindEvents();

    try {
      const response = await fetch(CATALOG_URL, { cache: "no-cache" });
      if (!response.ok) throw new Error(`${CATALOG_URL}: HTTP ${response.status} ${response.statusText}`.trim());
      const catalog = await response.json();
      if (!catalog || !Array.isArray(catalog.decks)) throw new Error(`${CATALOG_URL}: missing "decks" array`);
      decks = catalog.decks.map(toDeck).filter(Boolean);
    } catch (error) {
      showError(error);
      return;
    }

    buildChips();
    writeUrl();
    render();
  }

  start();
})();
