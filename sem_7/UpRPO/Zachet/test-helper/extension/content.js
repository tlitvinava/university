(() => {
  "use strict";

  if (window.__testHelperLoaded) return;
  window.__testHelperLoaded = true;

  const HOST_ID = "test-helper-panel";
  const MAX_ANSWER = 500;
  const MAX_QUESTION = 2000;

  let host = null;
  let box = null;
  let requestId = 0;
  let basePromise = null;
  let debug = false;

  /* ----------------------------- панель ----------------------------- */

  function ensurePanel() {
    if (host && host.isConnected) return;

    host = document.createElement("div");
    host.id = HOST_ID;
    host.style.cssText =
      "position:fixed;right:12px;bottom:12px;z-index:2147483647;" +
      "pointer-events:none;display:none;margin:0;padding:0;border:0;background:transparent;";

    const shadow = host.attachShadow({ mode: "closed" });
    shadow.innerHTML = `
      <style>
        .box{
          font-family:"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;
          font-size:13px;font-weight:300;line-height:1.35;color:#000;
          background:#F0F4F8;border-radius:8px;padding:8px 12px;
          box-shadow:none;
          max-width:min(360px,72vw);max-height:35vh;overflow:hidden;
          pointer-events:none;box-sizing:border-box;
          white-space:pre-wrap;word-break:break-word;
        }
      </style>
      <div class="box"></div>`;

    document.documentElement.appendChild(host);
    box = shadow.querySelector(".box");
  }

  function showText(text) {
    ensurePanel();
    box.textContent = text ? short(text, MAX_ANSWER) : "";
    host.style.display = "block";
  }

  function showLoading() {
    showText("…");
  }

  function showError(text) {
    showText(text);
  }

  function hidePanel() {
    requestId++;
    if (host) host.style.display = "none";
  }

  function short(s, n) {
    s = String(s).replace(/\s+/g, " ").trim();
    return s.length > n ? s.slice(0, n - 1) + "…" : s;
  }

  /* --------------------------- текст утилиты ------------------------- */

  const STOP = new Set(
    (
      "что как для или при это все вас ваш вам кто чем они его она так был была были быть " +
      "может можно нужно если когда какой какие каких который которая которые этого этой " +
      "этом также только через после перед между более менее очень чтобы него нее них " +
      "себя свой своя свои есть нет где чего кому кем том тем той тот эти этих"
    ).split(" ")
  );

  function cleanText(s) {
    return String(s || "")
      .replace(/\u00a0/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function norm(s) {
    return cleanText(s)
      .toLowerCase()
      .replace(/ё/g, "е")
      .replace(/[^a-zа-я0-9]+/g, " ")
      .trim();
  }

  function tokens(s) {
    return norm(s)
      .split(" ")
      .filter((w) => w.length >= 3 && !STOP.has(w));
  }

  function stripPrefix(s) {
    return s
      .replace(/^\s*книга\s*\d+.*?вопрос\s*\d+\s*[:.)]\s*/i, "")
      .replace(/^\s*вопрос\s*№?\s*\d+\s*[.:)]?\s*/i, "")
      .replace(/^\s*\d+\s*[.)]\s*/, "");
  }

  /* ---------------------------- база -------------------------------- */

  const MARKER_RE = /^(Вопрос\s*№|Книга\s+\d+|Раздел\s+\d+)/i;

  function parseBase(txt) {
    const lines = String(txt).replace(/\u00a0/g, " ").replace(/\r/g, "").split("\n");
    const out = [];
    let cur = null;

    const flush = () => {
      if (cur && cur.question && cur.answer) {
        out.push({ question: cur.question, answer: cur.answer });
      }
      cur = null;
    };

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line) continue;

      const isQuestionA = /^Вопрос\s*№/i.test(line);
      const isBook = /^Книга\s+\d+/i.test(line);

      if (isQuestionA || isBook) {
        flush();

        if (isQuestionA) {
          const q = line.replace(/^Вопрос\s*№\s*\d+\s*[.:)]?\s*/i, "");
          cur = { question: cleanText(q), answer: "" };

          let j = i + 1;
          while (j < lines.length && !lines[j].trim()) j++;
          if (j < lines.length) {
            const next = lines[j].trim();
            if (!MARKER_RE.test(next) && !/^\+/.test(next)) {
              cur.answer = cleanText(next);
            }
          }
        } else {
          const m = line.match(/^.*?Вопрос\s*\d+\s*[:.)]\s*(.*)$/i);
          cur = { question: cleanText(m ? m[1] : line), answer: "" };
        }
        continue;
      }

      if (cur && /^\+/.test(line)) {
        const opt = line
          .replace(/^\+\s*\d+\s*[).:]\s*/, "")
          .replace(/^\+/, "")
          .trim();
        if (opt) cur.answer = cleanText(opt);
      }
    }

    flush();
    return out;
  }

  function loadBase() {
    if (basePromise) return basePromise;

    basePromise = (async () => {
      try {
        const res = await fetch(chrome.runtime.getURL("base.txt"));
        const txt = await res.text();
        const blocks = parseBase(txt)
          .map((b) => {
            const set = new Set(tokens(b.question));
            return { a: b.answer, set, n: set.size };
          })
          .filter((b) => b.n >= 3 && b.a.length >= 2);

        console.log("[test-helper] база загружена: " + blocks.length + " вопросов");
        return blocks;
      } catch (e) {
        console.warn("[test-helper] не удалось загрузить base.txt", e);
        return [];
      }
    })();

    return basePromise;
  }

  function searchBase(blocks, question) {
    const q = new Set(tokens(stripPrefix(question)));
    if (q.size < 3) return null;

    let best = null;
    let bestScore = 0;
    let bestInter = 0;

    for (const b of blocks) {
      const [small, big] = q.size <= b.n ? [q, b.set] : [b.set, q];
      let inter = 0;
      for (const t of small) if (big.has(t)) inter++;
      const score = (2 * inter) / (q.size + b.n);
      if (score > bestScore) {
        bestScore = score;
        best = b;
        bestInter = inter;
      }
    }

    if (!best) return null;

    const need = q.size >= 6 ? 0.72 : 0.85;
    if (bestScore >= need && bestInter >= 3) {
      return { answer: best.a, score: bestScore };
    }
    return null;
  }

  /* -------------------------- извлечение ----------------------------- */

  function extractBlock(target) {
    const api = globalThis.__THExtractor;
    if (!api || typeof api.extract !== "function") return null;
    try {
      return api.extract(target);
    } catch (e) {
      console.warn("[test-helper] extractor error", e);
      return null;
    }
  }

  function eventTarget(e) {
    const path = typeof e.composedPath === "function" ? e.composedPath() : [];
    for (const node of path) {
      if (node instanceof Element) return node;
    }
    return e.target instanceof Element ? e.target : null;
  }

  function pathHas(e, predicate) {
    const path = typeof e.composedPath === "function" ? e.composedPath() : [];
    if (!path.length) {
      let cur = e.target;
      while (cur) {
        if (predicate(cur)) return true;
        cur = cur.parentNode;
      }
      return false;
    }
    for (const node of path) {
      if (node instanceof Element && predicate(node)) return true;
    }
    return false;
  }

  function hardSkipTarget(e) {
    return pathHas(e, (el) => {
      const tag = el.tagName;
      if (["INPUT", "TEXTAREA", "SELECT", "SUMMARY", "VIDEO", "AUDIO"].includes(tag)) return true;
      if (el.isContentEditable) return true;
      const ce = el.getAttribute && el.getAttribute("contenteditable");
      return ce !== null && ce !== "false";
    });
  }

  function isControlPath(e) {
    return pathHas(e, (el) => {
      const tag = el.tagName;
      if (tag === "BUTTON" || tag === "A") return true;
      const role = (el.getAttribute && el.getAttribute("role") || "").toLowerCase();
      return role === "button" || role === "link";
    });
  }

  /* ---------------------------- запрос ------------------------------- */

  function withTimeout(promise, ms) {
    return Promise.race([
      promise,
      new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), ms))
    ]);
  }

  async function ask(block) {
    const id = ++requestId;
    showLoading();

    const base = await loadBase();
    if (id !== requestId) return;

    const hit = searchBase(base, block.question);
    if (hit) {
      showText(hit.answer);
      return;
    }

    let res;
    try {
      res = await withTimeout(
        chrome.runtime.sendMessage({
          action: "solve",
          payload: { question: block.question, options: block.options }
        }),
        95000
      );
    } catch (e) {
      if (id !== requestId) return;
      const timeout = e && e.message === "timeout";
      showError(
        timeout ? "Модели не ответили за 95 секунд" : "Ошибка связи с расширением. Обнови страницу (F5)."
      );
      return;
    }

    if (id !== requestId) return;
    if (!res) return showError("Пустой ответ от расширения");
    if (res.error) return showError(res.error);

    showText(res.answer);
  }

  /* --------------------------- слушатели ----------------------------- */

  function isEditable(e) {
    return pathHas(e, (el) => {
      if (["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName)) return true;
      if (el.isContentEditable) return true;
      const ce = el.getAttribute && el.getAttribute("contenteditable");
      return ce !== null && ce !== "false";
    });
  }

  document.addEventListener(
    "click",
    (e) => {
      if (!e.altKey || e.button !== 0) return;

      const target = eventTarget(e);
      if (!target) return;
      if (hardSkipTarget(e)) return;

      const block = extractBlock(target);
      if (!block || !block.question) return;

      if ((!block.meta || !block.meta.inOption) && isControlPath(e)) return;

      if (debug) {
        console.log("[test-helper] extract", {
          question: block.question,
          options: block.options,
          meta: block.meta
        });
      }

      e.preventDefault();
      e.stopPropagation();
      ask(block);
    },
    true
  );

  document.addEventListener(
    "keydown",
    (e) => {
      if (isEditable(e)) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === "KeyQ" || e.key === "q" || e.key === "й" || e.key === "Escape") {
        hidePanel();
      }
    },
    true
  );

  chrome.storage.local.get({ debug: false }).then((cfg) => {
    debug = cfg.debug === true;
  });

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "local" && changes.debug) debug = changes.debug.newValue === true;
  });

  console.log("[test-helper] готов: Alt+Click по вопросу");
})();
