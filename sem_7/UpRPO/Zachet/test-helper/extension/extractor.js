(() => {
  "use strict";

  if (globalThis.__THExtractor) return;

  const MAX_QUESTION = 2000;
  const MAX_OPTIONS = 12;
  const MAX_OPTION_LEN = 400;

  const BLOCK_TAGS = new Set([
    "ADDRESS", "ARTICLE", "ASIDE", "BLOCKQUOTE", "DD", "DETAILS", "DIALOG", "DIV",
    "DL", "DT", "FIELDSET", "FIGCAPTION", "FIGURE", "FOOTER", "FORM", "H1", "H2",
    "H3", "H4", "H5", "H6", "HEADER", "HR", "LI", "MAIN", "NAV", "OL", "P", "PRE",
    "SECTION", "SUMMARY", "TABLE", "TBODY", "TD", "TFOOT", "TH", "THEAD", "TR", "UL"
  ]);

  const SKIP_TAGS = new Set([
    "SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "SVG", "CANVAS", "IFRAME", "OBJECT",
    "EMBED", "VIDEO", "AUDIO", "SOURCE", "TRACK", "MAP", "AREA", "HEAD", "META", "LINK"
  ]);

  const SKIP_TEXT_SELECTOR = [
    ".katex-mathml", "mjx-assistive-mml", ".MathJax_MathML", "annotation", "annotation-xml",
    ".sr-only", ".visually-hidden", ".screen-reader-text", "[hidden]"
  ].join(",");

  const UI_ACTION_RE = /^[\s←→↑↓✓✔✗•·…<>«»"']*(?:далее|дальше|назад|next|previous|prev|back|forward|submit|finish|done|continue|start|begin|restart|send|check|verify|close|cancel|skip|reset|clear|help|settings|готово|завершить(?:\s+тест)?|закончить(?:\s+тест)?|отправить(?:\s+ответы)?|проверить(?:\s+ответы)?|начать(?:\s+тест)?|пройти(?:\s+тест)?|выйти|войти|регистрация|меню|настройки|пропустить|на\s+главную|к\s+вопросу|следующий(?:\s+вопрос)?|предыдущий(?:\s+вопрос)?|ок|ok)[\s.!?…→←✓✔✗•·<>«»"']*$/i;

  const CHROME_TAGS = new Set(["NAV", "HEADER", "FOOTER"]);
  const CHROME_ROLES = new Set(["navigation", "menu", "menubar", "tablist", "banner", "contentinfo"]);
  const CHROME_CLASS_RE = /^(?:hint|tips?|help|controls?|control-bar|meta|metadata|progress|progress-bar|counter|q-number|question-number|timer|toolbar|actions?|result-actions|nav|navigation|pagination|status|instruction|instructions|keyboard-hint)$/i;

  const CLASS_HINT_SELECTOR = [
    '[class*="option" i]', '[class*="answer" i]', '[class*="choice" i]',
    '[class*="variant" i]', '[class*="alternative" i]', "[data-option]", "[data-choice]"
  ].join(",");

  const CONTAINER_HINT_RE = /(^|[-_])(options|answers|choices|variants|alternatives|options?[-_](?:list|wrap|wrapper|container|group|block|area|box)|answers?[-_](?:list|wrap|wrapper|container|group|block|area|box)|choices?[-_](?:list|wrap|wrapper|container|group|block|area|box)|list|group|container)([-_]|$)/i;

  /* ----------------------------- базовые утилиты ----------------------------- */

  function cleanText(s) {
    return String(s || "")
      .replace(/[\u00a0\u2007\u202f]/g, " ")
      .replace(/[\u200b-\u200d\ufeff]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function parentAcross(node) {
    if (!node) return null;
    if (node.parentElement) return node.parentElement;
    const p = node.parentNode;
    if (p && p.host) return p.host;
    return null;
  }

  function containsDeep(ancestor, node) {
    let cur = node;
    while (cur) {
      if (cur === ancestor) return true;
      cur = parentAcross(cur);
    }
    return false;
  }

  function closestAcross(el, selector) {
    let cur = el;
    while (cur) {
      if (cur.nodeType === 1) {
        try {
          if (cur.matches(selector)) return cur;
        } catch (_) {}
      }
      cur = parentAcross(cur);
    }
    return null;
  }

  function walkDeep(root, fn) {
    const visit = (node) => {
      if (!node || node.nodeType !== 1) return;
      fn(node);
      const sr = node.shadowRoot;
      if (sr) {
        for (let i = 0; i < sr.children.length; i++) visit(sr.children[i]);
      }
      for (let i = 0; i < node.children.length; i++) visit(node.children[i]);
    };
    if (root && root.nodeType === 1) visit(root);
  }

  function deepQueryAll(root, selector) {
    const out = [];
    walkDeep(root, (el) => {
      try {
        if (el.matches(selector)) out.push(el);
      } catch (_) {}
    });
    return out;
  }

  function isChromeNode(el) {
    let cur = el;
    while (cur) {
      if (cur.nodeType === 1) {
        if (CHROME_TAGS.has(cur.tagName)) return true;
        const role = (cur.getAttribute("role") || "").toLowerCase();
        if (CHROME_ROLES.has(role)) return true;
      }
      cur = parentAcross(cur);
    }
    return false;
  }

  function isQuestionChrome(el) {
    if (isChromeNode(el)) return true;
    let cur = el;
    for (let i = 0; cur && i < 3; i++, cur = parentAcross(cur)) {
      if (cur.nodeType !== 1) continue;
      const cn = typeof cur.className === "string" ? cur.className : "";
      const id = cur.id || "";
      const tokens = (cn + " " + id).split(/\s+/).filter(Boolean);
      for (const t of tokens) {
        if (CHROME_CLASS_RE.test(t)) return true;
      }
    }
    return false;
  }

  /* ------------------------------- видимость и текст ------------------------------- */

  function isVisible(el) {
    if (!el || el.nodeType !== 1) return false;
    if (SKIP_TAGS.has(el.tagName)) return false;
    if (el.hidden) return false;
    try {
      if (el.matches(SKIP_TEXT_SELECTOR)) return false;
    } catch (_) {}
    let cs;
    try {
      cs = getComputedStyle(el);
    } catch (_) {
      return true;
    }
    if (cs.display === "none" || cs.visibility === "hidden" || cs.visibility === "collapse") return false;
    if (parseFloat(cs.opacity || "1") === 0) return false;
    if (cs.display !== "contents") {
      let rects;
      try {
        rects = el.getClientRects();
      } catch (_) {
        rects = null;
      }
      if (rects && rects.length === 0) return false;
    }
    return true;
  }

  function shouldSkipTextNode(el) {
    if (!el || el.nodeType !== 1) return true;
    if (SKIP_TAGS.has(el.tagName)) return true;
    if (el.hidden) return true;
    try {
      if (el.matches(SKIP_TEXT_SELECTOR)) return true;
    } catch (_) {}
    if (el.getAttribute("aria-hidden") === "true") {
      if (!(el.closest && el.closest(".katex, .katex-display, mjx-container, .MathJax"))) return true;
    }
    return false;
  }

  function rawVisibleText(root, skipSet) {
    const parts = [];
    let lastNl = false;

    const nl = () => {
      if (parts.length && !lastNl) {
        parts.push("\n");
        lastNl = true;
      }
    };
    const txt = (s) => {
      if (!s) return;
      parts.push(s);
      lastNl = /\n$/.test(s);
    };

    const walk = (node, isRoot) => {
      if (!node) return;
      if (node.nodeType === 3) {
        txt(node.nodeValue || "");
        return;
      }
      if (node.nodeType !== 1) return;
      const el = node;
      if (!isRoot) {
        if (skipSet && skipSet.has(el)) return;
        if (shouldSkipTextNode(el)) return;
      } else if (shouldSkipTextNode(el)) {
        return;
      }
      if (!isRoot && !isVisible(el)) {
        // display:contents не имеет своих rect, но дети видимы
        let cs;
        try {
          cs = getComputedStyle(el);
        } catch (_) {
          cs = null;
        }
        if (!cs || cs.display !== "contents") return;
      }
      const tag = el.tagName;
      if (tag === "BR") {
        nl();
        return;
      }
      if (tag === "IMG") {
        const alt = el.getAttribute("alt");
        if (alt) {
          txt(" " + alt + " ");
          lastNl = false;
        }
        return;
      }
      if (tag === "INPUT") {
        const type = (el.getAttribute("type") || "").toLowerCase();
        if (type === "button" || type === "submit" || type === "reset") {
          const v = el.value || el.getAttribute("aria-label") || "";
          if (v) txt(" " + v + " ");
        }
        return;
      }
      if (tag === "TEXTAREA") {
        if (isRoot) txt(el.value || el.textContent || "");
        return;
      }
      if (tag === "SELECT") {
        return;
      }
      const isBlock = BLOCK_TAGS.has(tag);
      if (isBlock && !isRoot) nl();

      let children;
      if (tag === "SLOT" && typeof el.assignedNodes === "function") {
        children = el.assignedNodes({ flatten: true });
      } else if (el.shadowRoot) {
        children = el.shadowRoot.childNodes;
      } else {
        children = el.childNodes;
      }
      for (let i = 0; i < children.length; i++) walk(children[i], false);

      if (tag === "SLOT" && el.shadowRoot) {
        // shadow root уже обойдён выше
      }
      if (isBlock && !isRoot) nl();
    };

    try {
      walk(root, true);
    } catch (_) {
      return "";
    }
    return parts.join("");
  }

  function visibleLines(el, skipSet) {
    const raw = rawVisibleText(el, skipSet);
    if (!raw) return [];
    const out = [];
    for (const line of raw.split(/\n+/)) {
      const s = cleanText(line);
      if (s) out.push(s);
    }
    return out;
  }

  function visiblePlain(el, skipSet) {
    return cleanText(visibleLines(el, skipSet).join(" "));
  }

  function closestLoadableAncestor(nodes) {
    const list = nodes.filter(Boolean);
    if (!list.length) return null;
    if (list.length === 1) return parentAcross(list[0]) || list[0];
    let first = list[0];
    const chain = new Set();
    let cur = first;
    while (cur) {
      chain.add(cur);
      cur = parentAcross(cur);
    }
    for (let i = 1; i < list.length; i++) {
      let found = null;
      cur = list[i];
      while (cur) {
        if (chain.has(cur)) {
          found = cur;
          break;
        }
        cur = parentAcross(cur);
      }
      if (!found) return null;
      chain.forEach((c) => {
        if (!containsDeep(found, c)) chain.delete(c);
      });
      chain.add(found);
    }
    // самый глубокий общий предок
    let best = list[0];
    let c = list[0];
    const common = new Set();
    c = list[0];
    while (c) {
      common.add(c);
      c = parentAcross(c);
    }
    let curCommon = list[0];
    let node = list[0];
    const firstChain = [];
    while (node) {
      firstChain.push(node);
      node = parentAcross(node);
    }
    for (const cand of firstChain) {
      let ok = true;
      for (let i = 1; i < list.length; i++) {
        if (!containsDeep(cand, list[i])) {
          ok = false;
          break;
        }
      }
      if (ok) {
        curCommon = cand;
        break;
      }
    }
    best = curCommon;
    return best;
  }

  /* ------------------------------ текст вариантов ------------------------------ */

  function isMarkerOnlyLine(s) {
    return /^(?:[A-DА-Га-г]|[0-9]{1,2})\s*[).:]?$/.test(s);
  }

  function stripMarkerText(s) {
    s = cleanText(s);
    s = s.replace(/^(?:[A-DА-Га-г]|[1-9]|[1-9]\d)\s*[).:]\s*/i, "");
    s = s.replace(/^(?:[A-DА-Г])\s+/i, "");
    return cleanText(s);
  }

  function optionTextFromLines(lines) {
    const arr = (lines || []).map(cleanText).filter(Boolean);
    if (arr.length > 1 && isMarkerOnlyLine(arr[0])) arr.shift();
    let s = stripMarkerText(arr.join(" "));
    if (s.length > MAX_OPTION_LEN) s = s.slice(0, MAX_OPTION_LEN);
    return s;
  }

  function getOptionText(el) {
    if (!el || el.nodeType !== 1) return "";
    if (el.tagName === "OPTION") {
      return optionTextFromLines([cleanText(el.textContent || el.label || "")]);
    }
    return optionTextFromLines(visibleLines(el));
  }

  function textFromAriaLabel(el) {
    const direct = cleanText(el.getAttribute("aria-label") || "");
    if (direct) return direct;
    const ids = cleanText(el.getAttribute("aria-labelledby") || "");
    if (!ids) return "";
    const root = el.getRootNode ? el.getRootNode() : document;
    const pieces = [];
    for (const id of ids.split(" ")) {
      let found = null;
      if (root && typeof root.getElementById === "function") found = root.getElementById(id);
      if (!found && document.getElementById) found = document.getElementById(id);
      if (found && isVisible(found)) {
        const t = visiblePlain(found);
        if (t) pieces.push(t);
      }
    }
    return cleanText(pieces.join(" "));
  }

  function getAriaOptionText(el) {
    const vis = optionTextFromLines(visibleLines(el));
    if (vis) return vis;
    const raw = textFromAriaLabel(el);
    return raw ? optionTextFromLines([raw]) : "";
  }

  function isUiControl(el) {
    if (!el || el.nodeType !== 1) return false;
    if (el.matches && el.matches("button, a, [role='button'], [role='link']")) return true;
    const role = (el.getAttribute("role") || "").toLowerCase();
    return role === "button" || role === "link";
  }

  function isUiActionItem(el, text) {
    if (!isUiControl(el)) return false;
    return UI_ACTION_RE.test(cleanText(text));
  }

  /* ------------------------------- построение групп ------------------------------- */

  function normalizeEntryText(entry) {
    if (entry && entry.text != null) {
      const lines = String(entry.text).replace(/\r/g, "").split(/\n+/).map(cleanText).filter(Boolean);
      return optionTextFromLines(lines);
    }
    return getOptionText(entry && entry.el);
  }

  function makeGroup(entries, method, weight, container, root) {
    const out = [];
    const seen = new Set();
    for (const entry of entries) {
      if (!entry || !entry.el) continue;
      const el = entry.el;
      if (seen.has(el)) continue;
      if (!isVisible(el)) continue;
      if (isChromeNode(el)) continue;
      const text = normalizeEntryText(entry);
      if (!text) continue;
      if (isUiActionItem(el, text)) continue;
      seen.add(el);
      out.push({ el, text });
    }
    if (out.length < 2) return null;

    const items = out.map((x) => x.el);
    const baseContainer = container || closestLoadableAncestor(items);
    return {
      entries: out,
      items,
      texts: out.map((x) => x.text),
      method,
      weight,
      container: baseContainer,
      root: root || baseContainer
    };
  }

  function directParentAcross(el) {
    const p = parentAcross(el);
    if (p) return p;
    const pn = el.parentNode;
    if (pn && pn.nodeType === 11) return pn.host || pn;
    return pn;
  }

  /* -------------------------------- детекторы -------------------------------- */

  function detectNativeInputs(scope) {
    const groups = [];
    const inputs = deepQueryAll(scope, 'input[type="radio" i], input[type="checkbox" i]');
    if (inputs.length < 2) return groups;

    const named = new Map();
    const unnamed = new Map();

    for (const inp of inputs) {
      let label = null;
      if (inp.labels && inp.labels.length) {
        for (const l of inp.labels) {
          if (l && l.nodeType === 1 && isVisible(l)) {
            label = l;
            break;
          }
        }
      }
      if (!label) {
        const wrap = closestAcross(inp, "label");
        if (wrap && isVisible(wrap)) label = wrap;
      }
      if (!label && inp.id) {
        const root = inp.getRootNode ? inp.getRootNode() : document;
        const labels = deepQueryAll(root === document ? (document.body || document.documentElement) : root, "label");
        for (const l of labels) {
          if (l.htmlFor === inp.id && isVisible(l)) {
            label = l;
            break;
          }
        }
      }

      let itemEl = label;
      let text = "";
      if (label) {
        text = getOptionText(label);
        if (!text) {
          const raw = textFromAriaLabel(inp);
          if (raw) text = raw;
        }
      } else {
        const raw = textFromAriaLabel(inp);
        const par = parentAcross(inp);
        if (raw && par && isVisible(par) && !isChromeNode(par)) {
          itemEl = par;
          text = raw;
        } else if (raw && isVisible(inp)) {
          itemEl = inp;
          text = raw;
        }
      }
      if (!itemEl || !text) continue;
      if (isChromeNode(itemEl)) continue;
      if (isUiActionItem(itemEl, text)) continue;

      const entry = { el: itemEl, text };
      const name = cleanText(inp.getAttribute("name") || "");
      let map = named;
      let key = name;
      if (!name) {
        map = unnamed;
        key = directParentAcross(itemEl) || scope;
      }
      let arr = map.get(key);
      if (!arr) {
        arr = [];
        map.set(key, arr);
      }
      arr.push({ inp, entry });
    }

    const emit = (arr) => {
      if (arr.length < 2) return;
      const entries = arr.map((x) => x.entry);
      const items = entries.map((x) => x.el);
      const container = closestLoadableAncestor(items);
      const g = makeGroup(entries, "input-label", 100, container, container);
      if (g) groups.push(g);
    };
    for (const arr of named.values()) emit(arr);
    for (const arr of unnamed.values()) emit(arr);
    return groups;
  }

  function detectAria(scope) {
    const groups = [];
    const radioGroupEls = deepQueryAll(scope, '[role="radiogroup"]');
    for (const rg of radioGroupEls) {
      if (!isVisible(rg) || isChromeNode(rg)) continue;
      const items = deepQueryAll(rg, '[role="radio"], [role="checkbox"]');
      const entries = [];
      for (const it of items) {
        if (!isVisible(it)) continue;
        const text = getAriaOptionText(it);
        if (text) entries.push({ el: it, text });
      }
      const g = makeGroup(entries, "aria", 96, rg, rg);
      if (g) groups.push(g);
    }

    const listboxEls = deepQueryAll(scope, '[role="listbox"]');
    for (const lb of listboxEls) {
      if (!isVisible(lb) || isChromeNode(lb)) continue;
      const items = deepQueryAll(lb, '[role="option"]');
      const entries = [];
      for (const it of items) {
        if (!isVisible(it)) continue;
        const text = getAriaOptionText(it);
        if (text) entries.push({ el: it, text });
      }
      const g = makeGroup(entries, "aria", 90, lb, lb);
      if (g) groups.push(g);
    }

    const loose = deepQueryAll(scope, '[role="radio"], [role="checkbox"], [role="option"]');
    const byParent = new Map();
    for (const it of loose) {
      if (!isVisible(it) || isChromeNode(it)) continue;
      // уже внутри radiogroup/listbox — не дублируем
      if (closestAcross(it, '[role="radiogroup"], [role="listbox"]')) continue;
      const par = directParentAcross(it);
      let arr = byParent.get(par);
      if (!arr) {
        arr = [];
        byParent.set(par, arr);
      }
      arr.push(it);
    }
    for (const [par, items] of byParent) {
      if (items.length < 2) continue;
      const entries = [];
      for (const it of items) {
        const text = getAriaOptionText(it);
        if (text) entries.push({ el: it, text });
      }
      const g = makeGroup(entries, "aria", 92, par, par);
      if (g) groups.push(g);
    }
    return groups;
  }

  function detectSelects(scope) {
    const groups = [];
    const selects = deepQueryAll(scope, "select");
    for (const sel of selects) {
      if (!isVisible(sel) || isChromeNode(sel)) continue;
      const entries = [];
      const opts = Array.from(sel.options || []);
      for (const o of opts) {
        if (o.disabled) continue;
        const text = optionTextFromLines([cleanText(o.textContent || o.label || "")]);
        if (!text) continue;
        const val = cleanText(o.value || "");
        if (val === "" && /^(?:выберите|выбор|select|choose|please\s+select)/i.test(text) && opts.length > 2) continue;
        entries.push({ el: o, text, isOption: true });
      }
      if (entries.length < 2) continue;
      const itemEls = entries.map((e) => e.el);
      groups.push({
        entries: entries.map((e) => ({ el: e.el, text: e.text })),
        items: itemEls,
        texts: entries.map((e) => e.text),
        method: "select",
        weight: 88,
        container: sel,
        root: sel
      });
    }
    return groups;
  }

  function classTokens(el) {
    const cn = typeof el.className === "string" ? el.className : "";
    const id = el.id || "";
    return (cn + " " + id).split(/\s+/).filter(Boolean);
  }

  function isContainerHint(el) {
    for (const t of classTokens(el)) {
      if (CONTAINER_HINT_RE.test(t)) return true;
    }
    return false;
  }

  function detectClassHints(scope) {
    const all = deepQueryAll(scope, CLASS_HINT_SELECTOR);
    const matches = all.filter((el) => isVisible(el) && !isChromeNode(el) && !isContainerHint(el));
    if (matches.length < 2) return [];

    // Если совпали и родитель-вариант, и вложенный к нему элемент — оставляем родителя.
    const kept = matches.filter((el) => {
      for (const other of matches) {
        if (other !== el && containsDeep(other, el)) return false;
      }
      return true;
    });
    if (kept.length < 2) return [];

    const clusters = new Map();
    for (const el of kept) {
      const par = directParentAcross(el);
      let arr = clusters.get(par);
      if (!arr) {
        arr = [];
        clusters.set(par, arr);
      }
      arr.push(el);
    }

    const groups = [];
    const make = (items) => {
      if (items.length < 2) return;
      const entries = items.map((el) => ({ el }));
      // makeGroup сам возьмёт текст; контейнер — общий предок
      const container = closestLoadableAncestor(items) || scope;
      const g = makeGroup(entries, "class-hint", 78, container, container);
      if (g) groups.push(g);
    };

    const multi = [];
    const singles = [];
    for (const arr of clusters.values()) {
      if (arr.length >= 2) multi.push(arr);
      else singles.push(arr[0]);
    }
    for (const arr of multi) make(arr);
    if (!multi.length && singles.length >= 2) make(singles);
    else if (singles.length >= 2 && !multi.length) make(singles);
    return groups;
  }

  function hasPointerCursor(el) {
    try {
      const cs = getComputedStyle(el);
      return !!cs && cs.cursor === "pointer";
    } catch (_) {
      return false;
    }
  }

  function hasClickableSignal(item) {
    if (!item || item.nodeType !== 1) return false;
    const tag = item.tagName;
    if (tag === "BUTTON" || tag === "A" || tag === "SUMMARY") return true;
    const role = (item.getAttribute("role") || "").toLowerCase();
    if (["radio", "checkbox", "option", "button", "link", "menuitemradio", "menuitemcheckbox"].includes(role)) return true;
    if (item.hasAttribute("onclick")) return true;
    if (item.hasAttribute("tabindex")) {
      const ti = parseInt(item.getAttribute("tabindex"), 10);
      if (isFinite(ti) && ti >= 0) return true;
    }
    if (hasPointerCursor(item)) return true;
    if (tag === "LABEL") {
      if (deepQueryAll(item, 'input[type="radio" i], input[type="checkbox" i]').length) return true;
    }
    const inner = deepQueryAll(item, 'button, a, [onclick], input[type="radio" i], input[type="checkbox" i], [role="radio"], [role="checkbox"], [role="button"], [role="option"]');
    for (const x of inner) {
      if (x === item) continue;
      if (hasPointerCursor(x)) return true;
    }
    return false;
  }

  function isMarkerCellText(t) {
    return /^(?:[A-ZА-ЯЁ]|[0-9]{1,2})\s*[).:]?$/i.test(cleanText(t));
  }

  function isTableOptionRow(row) {
    if (hasClickableSignal(row)) return true;
    const cells = Array.from(row.children || []).filter((c) => c.tagName === "TD" || c.tagName === "TH");
    if (cells.length >= 2) {
      const first = cleanText(cells[0].textContent || "");
      if (isMarkerCellText(first)) return true;
      if (deepQueryAll(row, 'input[type="radio" i], input[type="checkbox" i], [role="radio"], [role="checkbox"]').length) return true;
    }
    return false;
  }

  const EXCLUDED_ITEM_TAGS = new Set([
    "P", "H1", "H2", "H3", "H4", "H5", "H6", "ARTICLE", "SECTION", "FORM", "HEADER",
    "FOOTER", "NAV", "MAIN", "ASIDE", "UL", "OL", "DL", "TABLE", "TBODY", "THEAD",
    "TFOOT", "FIGURE", "FIGCAPTION", "BLOCKQUOTE", "PRE", "HR", "BR", "SCRIPT", "STYLE",
    "TEMPLATE", "SELECT", "OPTION", "INPUT", "TEXTAREA", "BUTTON_NOT", "CANVAS", "SVG",
    "IFRAME", "CAPTION", "COLGROUP"
  ]);

  function detectRepeatedSiblings(scope) {
    const groups = [];
    const containers = deepQueryAll(scope, "*");
    for (const container of containers) {
      if (!isVisible(container)) continue;
      if (isChromeNode(container)) continue;
      const tag = container.tagName;
      if (SKIP_TAGS.has(tag)) continue;
      if (["SELECT", "OPTION", "LABEL", "BUTTON", "A", "SUMMARY", "TR", "TD", "TH", "LI"].includes(tag)) continue;
      try {
        if (container.matches(CLASS_HINT_SELECTOR) && !isContainerHint(container)) continue;
      } catch (_) {}

      const children = Array.from(container.children).filter((ch) => {
        if (!isVisible(ch)) return false;
        if (EXCLUDED_ITEM_TAGS.has(ch.tagName)) return false;
        if (isChromeNode(ch)) return false;
        return true;
      });
      if (children.length < 2) continue;

      // Для списков/таблиц допускаем структурные варианты; для остальных — все дети кликабельны.
      let kind = "generic";
      if (tag === "UL" || tag === "OL") {
        if (children.every((c) => c.tagName === "LI")) kind = "list";
      }
      if (!kind || kind === "generic") {
        if (children.every((c) => c.tagName === "TR") && (tag === "TBODY" || tag === "TABLE" || tag === "THEAD")) {
          kind = "table";
        }
      }

      if (kind === "list") {
        // Список без кликабельных сигналов принимаем только вне статьи:
        // обычный маркированный список в статье не должен становиться вариантами.
        const inArticle = !!closestAcross(container, "article");
        if (inArticle && !children.some((c) => hasClickableSignal(c))) continue;
        const entries = children.map((el) => ({ el }));
        const g = makeGroup(entries, "list", 64, container, container);
        if (g) groups.push(g);
        continue;
      }

      if (kind === "table") {
        if (!children.every((row) => isTableOptionRow(row))) continue;
        const entries = children.map((el) => ({ el }));
        const g = makeGroup(entries, "table", 62, container, container);
        if (g) groups.push(g);
        continue;
      }

      // generic: каждый ребёнок должен иметь clickable-сигнал
      if (!children.every((c) => hasClickableSignal(c))) continue;
      const entries = children.map((el) => ({ el }));
      const method = children.every((c) => c.tagName === "BUTTON" || c.tagName === "A") ? "buttons" : "repeated";
      const weight = method === "buttons" ? 60 : 62;
      const g = makeGroup(entries, method, weight, container, container);
      if (g) groups.push(g);
    }
    return groups;
  }

  function collectGroups(scope, target) {
    const all = [];
    const pushAll = (arr) => {
      for (const g of arr) if (g) all.push(g);
    };
    pushAll(detectNativeInputs(scope));
    pushAll(detectAria(scope));
    pushAll(detectSelects(scope));
    pushAll(detectClassHints(scope));
    pushAll(detectRepeatedSiblings(scope));

    // Убираем полные дубли (тот же набор элементов, метод менее приоритетный оставляем)
    const bestByKey = new Map();
    for (const g of all) {
      const key = g.items.map((el, i) => (el.id || el.tagName) + ":" + i + ":" + (g.texts[i] || "")).join("|");
      // ключ по элементам + текстам; группы с одинаковым набором и текстами — дубли
      const prev = bestByKey.get(key);
      if (!prev || g.weight > prev.weight) bestByKey.set(key, g);
    }
    const dedup = Array.from(bestByKey.values());

    const scored = dedup.map((g) => {
      let score = g.weight;
      const n = g.items.length;
      score += Math.min(n, 6);
      if (n > MAX_OPTIONS) score -= Math.min(10, n - MAX_OPTIONS);
      const inGroup = g.items.some((it) => containsDeep(it, target));
      const inContainer = containsDeep(g.container, target);
      if (inGroup) score += 20;
      else if (inContainer) score += 12;
      // близость к target: если контейнер рядом в DOM
      let cur = target;
      let steps = 0;
      while (cur && steps < 6) {
        if (containsDeep(cur, g.container)) {
          score += Math.max(0, 6 - steps);
          break;
        }
        cur = parentAcross(cur);
        steps++;
      }
      return { g, score };
    });
    scored.sort((a, b) => b.score - a.score);
    return scored.length ? scored[0] : null;
  }

  /* ---------------------------- вопрос вокруг группы ---------------------------- */

  const META_LINE_RES = [
    /^(?:вопрос|question)\s*№?\s*\d+(?:\s*(?:из|\/|of)\s*\d+)?\s*[.:)]?$/i,
    /^(?:вопрос|question)\s*№?\s*\d+\s*(?:из|\/|of)\s*\d+\b.*$/i,
    /^отвечено\s*:\s*\d+.*$/i,
    /^(?:осталось|время|таймер|баллы?|score|progress|шаг|step)\b.*$/i,
    /^\d+\s*\/\s*\d+$/,
    /^\d+\s*%$/,
    /^[\s←→↑↓✓✔✗•·…<>«»"']*$/,
    /^можно\s+выбирать\b.*$/i,
    /^нажмите\b.*$/i,
    /^выберите\s+(?:один|правильный)\s+вариант\b.*$/i
  ];

  function isMetaLine(line) {
    const s = cleanText(line);
    if (!s) return true;
    if (UI_ACTION_RE.test(s)) return true;
    for (const re of META_LINE_RES) if (re.test(s)) return true;
    // строка вида "Вопрос 1 из 10 Отвечено: 0" (meta-спаны в одну строку)
    if (/^(?:вопрос|question)\s*№?\s*\d+\s*(?:из|\/|of)\s*\d+\b/i.test(s) && /отвечено/i.test(s)) return true;
    if (/^вопрос\s*№?\s*\d+\s+отвечено/i.test(s)) return true;
    return false;
  }

  function filterQuestionLines(lines) {
    const out = [];
    for (const l of lines || []) {
      const s = cleanText(l);
      if (!s) continue;
      if (isMetaLine(s)) continue;
      out.push(s);
    }
    return out;
  }

  function removeOptionTexts(text, options) {
    let s = cleanText(text);
    const uniq = Array.from(new Set((options || []).filter((o) => o && o.length >= 3)))
      .sort((a, b) => b.length - a.length);
    for (const o of uniq) {
      if (s.includes(o)) s = s.split(o).join(" ");
    }
    return cleanText(s);
  }

  function cleanQuestionText(s) {
    s = cleanText(s);
    s = s.replace(/^(?:книга\s*\d+.*?)?вопрос\s*№?\s*\d+(?:\s*(?:из|\/|of)\s*\d+)?\s*[.:)\-–—]?\s*/i, "");
    s = s.replace(/^(?:вопрос|question)\s*№?\s*\d+\s*[.:)\-–—]\s*/i, "");
    s = s.replace(/^\d+\s*[.)]\s+/, "");
    s = s.replace(/\b(?:вопрос|question)\s+\d+\s+(?:из|\/|of)\s+\d+\b/gi, " ");
    s = s.replace(/\bотвечено\s*:\s*\d+\b/gi, " ");
    s = cleanText(s);
    if (s.length > MAX_QUESTION) s = s.slice(0, MAX_QUESTION);
    return s;
  }

  function targetHintText(target, group) {
    if (!target || !group) return "";
    if (group.items.some((it) => containsDeep(it, target))) return "";
    if (group.root && containsDeep(group.root, target)) return "";

    let cur = target;
    let best = "";
    for (let i = 0; i < 8 && cur; i++, cur = parentAcross(cur)) {
      if (cur.nodeType !== 1) break;
      if (isQuestionChrome(cur)) break;
      if (group.items.some((it) => containsDeep(cur, it))) break;
      if (group.root && containsDeep(cur, group.root)) break;
      const lines = filterQuestionLines(visibleLines(cur));
      if (lines.length) {
        const text = cleanQuestionText(lines.join(" "));
        if (text) best = text;
      }
      if (cur === document.body || cur === document.documentElement) break;
    }
    return best;
  }

  function questionFromContainerChildren(group) {
    const container = group.container;
    if (!container || !container.tagName) return "";
    const firstItem = group.items[0];
    if (!firstItem || !containsDeep(container, firstItem)) return "";

    const content = [];
    const nonHeading = [];
    for (const child of Array.from(container.children || [])) {
      if (!child || child === firstItem || containsDeep(child, firstItem)) break;
      if (!isVisible(child) || isChromeNode(child) || isQuestionChrome(child)) continue;
      const lines = filterQuestionLines(visibleLines(child));
      if (!lines.length) continue;
      content.push(...lines);
      if (!/^H[1-6]$/.test(child.tagName)) nonHeading.push(...lines);
    }
    const use = nonHeading.length ? nonHeading : content;
    if (!use.length) return "";
    return cleanQuestionText(use.join(" "));
  }

  function collectPrecedingFromRoot(group, scope) {
    let root = group.root || group.container;
    if (!root) return "";
    if (!root.tagName) root = group.container;
    // для tbody/tr поднимаемся к table
    let cur = root;
    if (cur.tagName === "TBODY" || cur.tagName === "THEAD" || cur.tagName === "TFOOT") {
      const tbl = closestAcross(cur, "table");
      if (tbl) cur = tbl;
    } else if (cur.tagName === "TR") {
      const tbl = closestAcross(cur, "table");
      if (tbl) cur = tbl;
    }

    const collected = [];
    let level = 0;
    while (cur && level < 4) {
      if (cur === document.body || cur === document.documentElement || cur === document) break;
      if (isChromeNode(cur)) break;
      // На уровне root смотрим всегда (вопрос может быть соседом контейнера).
      // Выше — только пока не вышли за пределы выбранного scope.
      if (level > 0 && scope && cur !== scope && !containsDeep(scope, cur)) break;

      let sib = cur.previousElementSibling;
      let guard = 0;
      while (sib && guard < 6) {
        guard++;
        if (isChromeNode(sib) || isQuestionChrome(sib)) {
          sib = sib.previousElementSibling;
          continue;
        }
        // барьер: предыдущая группа вариантов/интерактивный блок
        const hasInteractive = deepQueryAll(sib, 'input, select, button, [role="radiogroup"], [role="radio"], [role="checkbox"], [role="listbox"]').length > 0;
        const kids = Array.from(sib.children || []).filter((c) => isVisible(c));
        const looksOptionBox = hasInteractive || (kids.length >= 2 && kids.every((c) => hasClickableSignal(c)));
        const lines = filterQuestionLines(visibleLines(sib));
        if (looksOptionBox && (sib.tagName === "UL" || sib.tagName === "OL" || sib.tagName === "TABLE" || hasInteractive)) {
          break;
        }
        if (lines.length) {
          collected.unshift(...lines);
          break;
        }
        sib = sib.previousElementSibling;
      }
      if (collected.length) break;
      cur = parentAcross(cur);
      level++;
    }
    if (!collected.length) return "";
    return cleanQuestionText(collected.join(" "));
  }

  function residualQuestion(group, scope) {
    const skip = new Set(group.items);
    let cur = group.container || (group.root && group.root.parentElement);
    if (!cur) return "";
    let region = cur;
    for (let level = 0; level < 4 && region; level++, region = parentAcross(region)) {
      if (region.nodeType !== 1) break;
      if (region === document.documentElement || region === document.body) break;
      if (level > 0 && scope && region !== scope && !containsDeep(scope, region) && !containsDeep(region, scope)) break;
      // visibleLines с skipSet: пропускаем сами варианты
      const lines = filterQuestionLines(visibleLines(region, skip));
      let text = cleanQuestionText(removeOptionTexts(lines.join(" "), group.texts));
      if (text && !isMetaLine(text)) {
        const low = text.toLowerCase();
        const allOptions = group.texts.map((t) => t.toLowerCase());
        if (!allOptions.some((o) => o && o.length >= 3 && low === o)) return text;
      }
    }
    return "";
  }

  function rawQuestionFromTarget(target) {
    let cur = target;
    let fallback = "";
    for (let i = 0; i < 8 && cur; i++, cur = parentAcross(cur)) {
      if (cur.nodeType !== 1) break;
      if (cur === document.documentElement) break;
      const lines = filterQuestionLines(visibleLines(cur));
      if (!lines.length) continue;
      let text = cleanQuestionText(lines.join(" "));
      if (!text) continue;
      if (!fallback) fallback = text;
      if (text.length >= 8) {
        if (text.length > MAX_QUESTION) text = text.slice(0, MAX_QUESTION);
        return text;
      }
      if (cur === document.body) break;
    }
    return fallback.slice(0, MAX_QUESTION);
  }

  function extractQuestion(target, group, scope) {
    let q = targetHintText(target, group);
    if (q) return q;
    q = questionFromContainerChildren(group);
    if (q) return q;
    q = collectPrecedingFromRoot(group, scope);
    if (q) return q;
    q = residualQuestion(group, scope);
    if (q) return q;
    return "";
  }

  /* ---------------------------------- API ---------------------------------- */

  function extract(target) {
    if (!target) return null;
    if (target.nodeType === 3) target = target.parentElement;
    if (!target || target.nodeType !== 1) return null;
    if (target === document.documentElement || target === document.body) {
      // клик по документу — fallback
    }

    const tried = new Set();
    let cur = target;
    let chosen = null;
    for (let depth = 0; depth < 12 && cur; depth++, cur = parentAcross(cur)) {
      if (cur.nodeType !== 1) continue;
      if (tried.has(cur)) continue;
      tried.add(cur);
      if (isChromeNode(cur) && cur.tagName !== "BODY") {
        // внутри nav/header/footer группы не ищем, но поднимемся к body для fallback
        continue;
      }
      const best = collectGroups(cur, target);
      if (best) {
        chosen = { group: best.g, score: best.score, scope: cur };
        break;
      }
      if (cur === document.body) break;
    }

    if (!chosen) {
      const rawQ = rawQuestionFromTarget(target);
      if (!rawQ) return null;
      return {
        question: rawQ,
        options: [],
        meta: { method: "raw", score: 0, inOption: false, optionCount: 0, scope: "raw" }
      };
    }

    const group = chosen.group;
    const inOption = group.items.some((it) => containsDeep(it, target));
    let question = extractQuestion(target, group, chosen.scope);
    if (!question) {
      // если вопрос не найден вокруг группы, берём ближайший осмысленный текст
      question = rawQuestionFromTarget(target);
    }
    if (!question) return null;

    const options = group.texts.slice(0, MAX_OPTIONS).map((t) => {
      let s = cleanText(t);
      if (s.length > MAX_OPTION_LEN) s = s.slice(0, MAX_OPTION_LEN);
      return s;
    }).filter(Boolean);

    if (options.length < 2) {
      // группа развалилась после обрезки — fallback
      return {
        question: rawQuestionFromTarget(target) || question,
        options: [],
        meta: { method: "raw", score: 0, inOption: false, optionCount: 0, scope: "raw" }
      };
    }

    return {
      question,
      options,
      meta: {
        method: group.method,
        score: Math.round(chosen.score * 10) / 10,
        inOption,
        optionCount: options.length,
        scope: chosen.scope && chosen.scope.tagName ? chosen.scope.tagName.toLowerCase() : ""
      }
    };
  }

  globalThis.__THExtractor = {
    extract,
    // для тестов/отладки
    _internals: {
      cleanText,
      visibleLines,
      getOptionText,
      stripMarkerText,
      isUiActionItem,
      isVisible,
      deepQueryAll,
      parentAcross
    }
  };
})();
