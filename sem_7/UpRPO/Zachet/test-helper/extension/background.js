"use strict";

const GROQ_BASE = "https://api.groq.com/openai/v1";
const GROQ_CHAT = GROQ_BASE + "/chat/completions";
const GROQ_MODELS = GROQ_BASE + "/models";
const DEFAULT_MODEL = "openai/gpt-oss-120b";
const REQUEST_TIMEOUT_MS = 30000;
const DEFAULT_LIMIT_MS = 60000;
const CACHE_TTL_MS = 7 * 24 * 60 * 60 * 1000;
const CACHE_MAX = 400;
const CACHE_VERSION = 2;

// Модели, которые точно не подходят для ответов на вопросы
const NON_CHAT_RE = /whisper|tts|orpheus|playai|guard|embed|moderation|speech|allam/i;

// Известные модели: мощность и скорость (по убыванию)
const KNOWN_RANK = [
  [/gpt-oss-120b/i, 100, 60],
  [/qwen.*27b/i, 92, 85],
  [/llama.*70b/i, 78, 45],
  [/gpt-oss-20b/i, 80, 95]
];

chrome.action.onClicked.addListener(() => {
  chrome.runtime.openOptionsPage();
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || typeof msg !== "object") return;

  if (msg.action === "solve") {
    enqueueSolve(msg.payload || {})
      .then(sendResponse)
      .catch((e) => sendResponse({ error: errText(e) }));
    return true;
  }

  if (msg.action === "list-models") {
    listModels(msg.apiKey)
      .then(sendResponse)
      .catch((e) => sendResponse({ error: errText(e) }));
    return true;
  }
});

/* ---------------------- очередь запросов ---------------------- */

let solveQueue = Promise.resolve();

function enqueueSolve(payload) {
  const run = solveQueue.then(() => solve(payload));
  solveQueue = run.catch(() => {});
  return run;
}

/* --------------------------- решение -------------------------- */

async function solve(payload) {
  const question = String(payload.question || "").trim();
  const options = Array.isArray(payload.options)
    ? payload.options.map((o) => String(o)).filter(Boolean).slice(0, 12)
    : [];

  if (!question) return { error: "Пустой вопрос" };

  const cfg = await chrome.storage.local.get({
    apiKey: "",
    model: DEFAULT_MODEL,
    autoSwitch: true,
    models: [],
    limits: {},
    cache: {}
  });

  if (!cfg.apiKey) {
    return { error: "Не задан API-ключ Groq. Кликни по иконке расширения → Настройки." };
  }

  const cacheKey = hash(question + "|" + options.join("|"));
  const cache = cfg.cache || {};
  const hit = cache[cacheKey];
  if (hit && hit.v === CACHE_VERSION && Date.now() - hit.ts < CACHE_TTL_MS) {
    return { ...hit.value, cached: true };
  }

  const now = Date.now();
  const limits = pruneLimits(cfg.limits, now);
  const primary = cfg.model || DEFAULT_MODEL;

  let candidates = [primary];

  if (cfg.autoSwitch) {
    let ids = Array.isArray(cfg.models) ? cfg.models.filter(Boolean) : [];
    if (!ids.length) ids = await fetchModelsQuiet(cfg.apiKey);

    const others = ids.filter((id) => id && id !== primary && isChatModel(id));
    candidates = candidates.concat(sortByPowerSpeed(others));
  }

  const ready = [];
  const limited = [];
  for (const m of candidates) {
    const until = limits[m];
    if (until && until > now) limited.push({ model: m, until });
    else ready.push(m);
  }

  if (!ready.length) {
    const nearest = limited.sort((a, b) => a.until - b.until)[0];
    return {
      error:
        "Все модели в лимите Groq. Ближайшая (" + nearest.model + ") освободится через " +
        fmtDuration(nearest.until - now) + "."
    };
  }

  let lastError = "";

  for (const model of ready) {
    const r = await tryModel(model, question, options, cfg.apiKey);

    if (r.ok) {
      delete limits[model];
      const value = {
        answer: r.answer,
        index: r.index,
        confidence: r.confidence,
        model,
        source: "groq"
      };
      cache[cacheKey] = { ts: Date.now(), v: CACHE_VERSION, value };
      await pruneCache(cache);
      await chrome.storage.local.set({ cache, limits });
      return value;
    }

    if (r.limit) {
      limits[model] = Date.now() + r.limit;
      lastError = "Лимит модели " + model;
      continue;
    }

    lastError = r.error || "Ошибка модели " + model;
    if (r.fatal) break;
  }

  await chrome.storage.local.set({ limits });

  const endNow = Date.now();
  const active = candidates
    .map((m) => ({ model: m, until: limits[m] }))
    .filter((x) => x.until && x.until > endNow)
    .sort((a, b) => a.until - b.until);

  if (active.length === candidates.length && active.length) {
    const n = active[0];
    return {
      error:
        "Все модели в лимите Groq. Ближайшая (" + n.model + ") освободится через " +
        fmtDuration(n.until - endNow) + "."
    };
  }

  return { error: lastError || "Не удалось получить ответ" };
}

async function tryModel(model, question, options, apiKey) {
  const isGptOss = /gpt-oss/i.test(model);

  const messages = [
    {
      role: "system",
      content: "Ты помогаешь решать тесты. Отвечай кратко и только в формате JSON."
    },
    { role: "user", content: buildPrompt(question, options) }
  ];

  const full = {
    model,
    temperature: 0,
    max_tokens: 1500,
    messages,
    response_format: { type: "json_object" }
  };
  if (isGptOss) {
    full.reasoning_effort = "low";
    full.reasoning_format = "hidden";
  }

  let res = await groqFetch(full, apiKey);
  if (res.status === 400) {
    // модель может не поддерживать JSON mode / reasoning-параметры / temperature
    res = await groqFetch({ model, messages, max_tokens: 1500 }, apiKey);
  }

  if (res.status === 401) return { fatal: true, error: "Неверный API-ключ Groq." };
  if (res.status === 429) return { limit: parseResetMs(res, res.text) || DEFAULT_LIMIT_MS };
  if (res.status === 403 || res.status === 404) {
    return { error: "Модель " + model + " недоступна (" + res.status + ")" };
  }
  if (!res.ok) {
    return { error: "Groq " + res.status + ": " + String(res.text || "").slice(0, 140) };
  }

  let data;
  try {
    data = JSON.parse(res.text);
  } catch {
    return { error: "Некорректный ответ Groq" };
  }

  const msg = data?.choices?.[0]?.message || {};
  const raw = msg.content || "";
  const parsed = parseJsonLoose(raw || msg.reasoning || "");

  let index = null;
  let answer = "";

  if (Number.isInteger(parsed.answer_index) && options[parsed.answer_index] !== undefined) {
    index = parsed.answer_index;
    answer = options[index];
  } else if (parsed.answer_text) {
    answer = String(parsed.answer_text);
  } else if (raw) {
    answer = raw.trim();
  }

  if (!answer) return { error: "Модель " + model + " не вернула ответ" };

  return {
    ok: true,
    answer,
    index,
    confidence: typeof parsed.confidence === "number" ? parsed.confidence : null
  };
}

function buildPrompt(question, options) {
  if (!options.length) {
    return [
      "Реши вопрос теста.",
      "Варианты ответа могут быть перечислены прямо в тексте вопроса.",
      "",
      "Вопрос:",
      question,
      "",
      "Если в тексте есть варианты — выбери правильный из них.",
      "Верни ТОЛЬКО JSON без пояснений:",
      '{"answer_index": null, "answer_text": "<текст правильного варианта или краткий ответ>", "confidence": <число от 0 до 1>}'
    ].join("\n");
  }

  const opts = options.map((o, i) => i + ". " + o).join("\n");

  return [
    "Реши вопрос теста.",
    "",
    "Вопрос:",
    question,
    "",
    "Варианты ответа:",
    opts,
    "",
    "Верни ТОЛЬКО JSON без пояснений:",
    '{"answer_index": <номер варианта или null>, "answer_text": "<текст правильного варианта или краткий ответ>", "confidence": <число от 0 до 1>}'
  ].join("\n");
}

/* ---------------------------- Groq API ---------------------------- */

async function groqFetch(body, apiKey) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);
  try {
    const res = await fetch(GROQ_CHAT, {
      method: "POST",
      signal: ctrl.signal,
      headers: {
        Authorization: "Bearer " + apiKey,
        "Content-Type": "application/json"
      },
      body: JSON.stringify(body)
    });
    const text = await res.text();
    const h = res.headers;
    return {
      status: res.status,
      ok: res.ok,
      text,
      retryAfter: h ? h.get("retry-after") : null,
      resetRequests: h ? h.get("x-ratelimit-reset-requests") : null,
      resetTokens: h ? h.get("x-ratelimit-reset-tokens") : null
    };
  } finally {
    clearTimeout(timer);
  }
}

async function listModels(apiKey) {
  apiKey = String(apiKey || "").trim();
  if (!apiKey) return { error: "Сначала введи API-ключ" };

  const res = await fetch(GROQ_MODELS, {
    headers: { Authorization: "Bearer " + apiKey }
  });

  if (res.status === 401) return { error: "Неверный API-ключ (401)" };
  if (!res.ok) return { error: "Groq " + res.status };

  const data = await res.json();
  const models = (data.data || [])
    .filter((m) => m && m.id && m.active !== false && isChatModel(m.id))
    .map((m) => ({ id: m.id, context: m.context_window || null }))
    .sort((a, b) => a.id.localeCompare(b.id));

  await chrome.storage.local.set({ models: models.map((m) => m.id) });

  return { models };
}

async function fetchModelsQuiet(apiKey) {
  try {
    const r = await listModels(apiKey);
    return r && r.models ? r.models.map((m) => m.id) : [];
  } catch {
    return [];
  }
}

/* --------------------- выбор и приоритет моделей --------------------- */

function isChatModel(id) {
  return !NON_CHAT_RE.test(String(id || ""));
}

function rankModel(id) {
  for (const [re, power, speed] of KNOWN_RANK) {
    if (re.test(id)) return { power, speed };
  }
  const m = String(id).match(/(\d+(?:\.\d+)?)b(?=$|[-_./])/i);
  const size = m ? parseFloat(m[1]) : 8;
  return {
    power: Math.min(75, size),
    speed: Math.max(10, Math.min(90, 110 - size))
  };
}

function sortByPowerSpeed(ids) {
  return ids.slice().sort((a, b) => {
    const x = rankModel(a);
    const y = rankModel(b);
    return y.power - x.power || y.speed - x.speed || a.localeCompare(b);
  });
}

/* ------------------------ лимиты и время ------------------------ */

function pruneLimits(limits, now) {
  const out = {};
  if (limits && typeof limits === "object") {
    for (const [k, v] of Object.entries(limits)) {
      if (typeof v === "number" && v > now) out[k] = v;
    }
  }
  return out;
}

function parseResetMs(res, text) {
  const ra = res.retryAfter;
  if (ra) {
    const n = Number(ra);
    if (isFinite(n) && n > 0) return Math.round(n * 1000);
    const d = Date.parse(ra);
    if (isFinite(d)) {
      const ms = d - Date.now();
      if (ms > 0) return ms;
    }
  }

  for (const v of [res.resetRequests, res.resetTokens]) {
    if (v) {
      const ms = parseDuration(v);
      if (ms) return ms;
    }
  }

  const m = String(text || "").match(/try again in\s+([0-9a-z.]+)/i);
  if (m) {
    const ms = parseDuration(m[1]);
    if (ms) return ms;
  }

  return null;
}

function parseDuration(s) {
  const re = /(\d+(?:\.\d+)?)\s*(ms|s|m|h|d)/gi;
  const mult = { ms: 1, s: 1000, m: 60000, h: 3600000, d: 86400000 };
  let total = 0;
  let found = false;
  let m;
  while ((m = re.exec(String(s)))) {
    found = true;
    total += parseFloat(m[1]) * mult[m[2].toLowerCase()];
  }
  return found ? Math.max(1000, Math.round(total)) : null;
}

function fmtDuration(ms) {
  const s = Math.max(1, Math.ceil(ms / 1000));
  if (s < 60) return s + " сек";
  const m = Math.floor(s / 60);
  const sec = s % 60;
  if (m < 60) return m + " мин" + (sec ? " " + sec + " сек" : "");
  const h = Math.floor(m / 60);
  const min = m % 60;
  return h + " ч" + (min ? " " + min + " мин" : "");
}

/* ------------------------------ утилиты ------------------------------ */

function parseJsonLoose(s) {
  if (!s) return {};
  const cleaned = String(s)
    .replace(/```json/gi, "")
    .replace(/```/g, "")
    .trim();
  const start = cleaned.indexOf("{");
  const end = cleaned.lastIndexOf("}");
  if (start === -1 || end === -1 || end <= start) return {};
  try {
    return JSON.parse(cleaned.slice(start, end + 1));
  } catch {
    return {};
  }
}

async function pruneCache(cache) {
  const keys = Object.keys(cache);
  if (keys.length <= CACHE_MAX) return;
  keys.sort((a, b) => (cache[a]?.ts || 0) - (cache[b]?.ts || 0));
  const drop = keys.length - CACHE_MAX;
  for (let i = 0; i < drop; i++) delete cache[keys[i]];
}

function hash(s) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(36);
}

function errText(e) {
  return (e && (e.message || e.toString())) || "Неизвестная ошибка";
}
