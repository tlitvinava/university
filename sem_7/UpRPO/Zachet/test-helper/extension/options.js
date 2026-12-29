"use strict";

const DEFAULT_MODEL = "openai/gpt-oss-120b";

const $ = (id) => document.getElementById(id);
const keyInput = $("key");
const modelSelect = $("model");
const autoSwitch = $("autoSwitch");
const debugEl = $("debug");
const statusEl = $("status");

function setStatus(text, kind) {
  statusEl.textContent = text || "";
  statusEl.className = "status" + (kind ? " " + kind : "");
}

function send(msg) {
  return new Promise((resolve) => {
    chrome.runtime.sendMessage(msg, (res) => {
      if (chrome.runtime.lastError) {
        resolve({ error: chrome.runtime.lastError.message });
        return;
      }
      resolve(res);
    });
  });
}

async function init() {
  const versionEl = $("version");
  if (versionEl) versionEl.textContent = "v" + chrome.runtime.getManifest().version;

  const cfg = await chrome.storage.local.get({ apiKey: "", model: DEFAULT_MODEL, autoSwitch: true, debug: false });
  keyInput.value = cfg.apiKey || "";
  autoSwitch.checked = cfg.autoSwitch !== false;
  debugEl.checked = cfg.debug === true;
  addModelOption(cfg.model || DEFAULT_MODEL, cfg.model || DEFAULT_MODEL);
  modelSelect.value = cfg.model || DEFAULT_MODEL;

  if (cfg.apiKey) setStatus("Ключ сохранён. Можно загрузить список моделей.");
}

function addModelOption(value, label) {
  if ([...modelSelect.options].some((o) => o.value === value)) return;
  const opt = document.createElement("option");
  opt.value = value;
  opt.textContent = label;
  modelSelect.appendChild(opt);
}

async function loadModels() {
  const apiKey = keyInput.value.trim();
  if (!apiKey) return setStatus("Введи API-ключ", "err");

  setStatus("Запрашиваю список моделей…");

  const res = await send({ action: "list-models", apiKey });
  if (!res || res.error) return setStatus("Ошибка: " + (res ? res.error : "нет ответа"), "err");
  if (!res.models || !res.models.length) return setStatus("Groq не вернул ни одной модели", "err");

  const current = modelSelect.value;
  modelSelect.innerHTML = "";
  for (const m of res.models) addModelOption(m.id, m.id);

  if ([...modelSelect.options].some((o) => o.value === current)) {
    modelSelect.value = current;
  } else if (res.models.some((m) => m.id === DEFAULT_MODEL)) {
    modelSelect.value = DEFAULT_MODEL;
  }

  setStatus("Моделей доступно: " + res.models.length + ". Выбери и нажми «Сохранить».", "ok");
}

async function save() {
  const apiKey = keyInput.value.trim();
  const model = modelSelect.value;

  if (!apiKey) return setStatus("Введи API-ключ", "err");
  if (!model) return setStatus("Выбери модель", "err");

  await chrome.storage.local.set({ apiKey, model, autoSwitch: autoSwitch.checked, debug: debugEl.checked });
  setStatus("Сохранено. Открой страницу с тестом и жми Alt+Click по вопросу.", "ok");
}

async function test() {
  const apiKey = keyInput.value.trim();
  const model = modelSelect.value;
  if (!apiKey) return setStatus("Введи API-ключ", "err");

  setStatus("Проверяю ключ и модель…");

  const res = await send({
    action: "solve",
    payload: {
      question: "Сколько будет 2 + 2? Выбери один вариант.",
      options: ["3", "4", "5"]
    }
  });

  if (!res || res.error) return setStatus("Ошибка: " + (res ? res.error : "нет ответа"), "err");

  const ok = String(res.answer).trim() === "4";
  setStatus(
    (ok ? "Работает. " : "Ответ получен, но неверный: ") + "«" + res.answer + "»" +
      (res.cached ? " (из кэша)" : ""),
    ok ? "ok" : "err"
  );
}

async function clearCache() {
  await chrome.storage.local.remove("cache");
  setStatus("Кэш ответов очищен", "ok");
}

$("load").addEventListener("click", loadModels);
$("save").addEventListener("click", save);
$("test").addEventListener("click", test);
$("clearcache").addEventListener("click", clearCache);

$("show").addEventListener("change", (e) => {
  keyInput.type = e.target.checked ? "text" : "password";
});

keyInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") loadModels();
});

init();
