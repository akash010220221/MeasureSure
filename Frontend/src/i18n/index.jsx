/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

/**
 * Minimal i18n: the English text is the key.
 *   const { t } = useT();  t("Sign In")  →  "साइन इन" in Hindi, "Sign In" in English
 *   t("Welcome, {name}", { name })        →  placeholders are filled in
 * A missing Hindi entry shows the English text, so nothing ever breaks;
 * `npm run i18n:check` lists untranslated keys.
 */

export const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
];
const STORAGE_KEY = "ms_lang";
// Dictionaries are separate chunks, downloaded only when that language is chosen
const LOADERS = { hi: () => import("./hi") };
const DICTS = {};

/** Marks a string defined outside a component so the checker finds it; translate it with t() when rendering. */
export const msg = (text) => text;

function format(template, vars) {
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (m, k) => (vars[k] ?? m));
}

export function translate(lang, text, vars) {
  if (text == null) return "";
  const dict = DICTS[lang];
  return format((dict && dict[text]) || text, vars);
}

function initialLang() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved && LANGUAGES.some((l) => l.code === saved)) return saved;
  } catch { /* storage unavailable */ }
  return (navigator.language || "").toLowerCase().startsWith("hi") ? "hi" : "en";
}

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(initialLang);
  // bumps when a dictionary finishes loading, so t() re-renders with it
  const [loadedVersion, setLoadedVersion] = useState(0);

  useEffect(() => {
    document.documentElement.lang = lang;
    if (LOADERS[lang] && !DICTS[lang]) {
      LOADERS[lang]().then((m) => {
        DICTS[lang] = m.default;
        setLoadedVersion((v) => v + 1);
      });
    }
  }, [lang]);

  const setLang = useCallback((code) => {
    if (!LANGUAGES.some((l) => l.code === code)) return;
    setLangState(code);
    try { localStorage.setItem(STORAGE_KEY, code); } catch { /* ignore */ }
  }, []);

  // eslint-disable-next-line react-hooks/exhaustive-deps -- loadedVersion makes t change when a dictionary arrives
  const t = useCallback((text, vars) => translate(lang, text, vars), [lang, loadedVersion]);
  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useT() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useT must be used inside <I18nProvider>");
  return ctx;
}
