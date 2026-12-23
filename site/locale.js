"use strict";

// The English text is also the key. New findings stay visible in English until
// translated. Editing the original retires the old translation automatically.
const languages = ["en", "ru", "uk", "es"];
const preference = "khipu-research.language";
let language = "en", translations = {};

function t(source, values) {
  const pair = Object.hasOwn(translations, source) && translations[source];
  const text = language === "en" || !pair ? source : (pair[languages.indexOf(language) - 1] ?? source);
  return values ? text.replace(/\{(\w+)\}/g, (_, name) => values[name]) : text;
}

function initialLanguage() {
  const requested = new URL(location.href).searchParams.get("lang");
  if (languages.includes(requested)) return requested;
  try {
    const saved = localStorage.getItem(preference);
    if (languages.includes(saved)) return saved;
  } catch { /* Storage may be disabled. */ }
  const preferred = navigator.language.split("-")[0];
  return languages.includes(preferred) ? preferred : "en";
}

function rememberLanguage(value) {
  const url = new URL(location.href);
  url.searchParams.set("lang", value);
  history.replaceState(history.state, "", url);
  try {
    localStorage.setItem(preference, value);
  } catch { /* The URL still carries the selection. */ }
}

// These elements are present before the first render. Keep their original
// strings so switching directly between languages is lossless.
const staticText = Array.from(document.querySelectorAll(
  "[data-i18n], nav a:not([href='#about']), .skip, #rule option, .guide summary, #cord-title, #milestone-title, #clear, #more, #message"
), node => [node, node.textContent]);
const staticLabels = ["aria-label", "alt"].flatMap(attr =>
  Array.from(document.querySelectorAll(`[${attr}]`), node => [node, attr, node.getAttribute(attr)])
);
const description = document.querySelector('meta[name="description"]');
const originalDescription = description.content;

function localizePage(value) {
  language = value;
  document.documentElement.lang = value;
  document.querySelector("#language").value = value;
  description.content = t(originalDescription);
  for (const [node, text] of staticText) node.textContent = t(text);
  for (const [node, attr, label] of staticLabels) node.setAttribute(attr, t(label));
}
