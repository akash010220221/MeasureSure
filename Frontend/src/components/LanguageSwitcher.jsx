import { useEffect, useRef } from "react";
import { LANGUAGES, useT } from "../i18n";
import { useAuth } from "../context/AuthContext";
import api from "../api";

/**
 * English / हिन्दी toggle. For a signed-in user the choice is also saved to the
 * profile, so emails use the same language; on sign-in the site
 * switches to the language saved in the profile.
 */
export default function LanguageSwitcher({ className = "" }) {
  const { lang, setLang } = useT();
  const { user, setUser } = useAuth();
  const syncedFor = useRef(null);

  // Adopt the profile's language once per signed-in user
  useEffect(() => {
    if (user && syncedFor.current !== user.id) {
      syncedFor.current = user.id;
      if (user.preferred_language && user.preferred_language !== lang) setLang(user.preferred_language);
    }
    if (!user) syncedFor.current = null;
  }, [user, lang, setLang]);

  const choose = (code) => {
    if (code === lang) return;
    setLang(code);
    if (user && user.preferred_language !== code) {
      api.patch("auth/profile/", { preferred_language: code })
        .then(({ data }) => setUser(data))
        .catch(() => { /* the site still switches; the profile keeps its old value */ });
    }
  };

  // Compact segmented control: "EN | हि"
  return (
    <div role="group" aria-label="Language / भाषा"
      className={`inline-flex items-center rounded-lg border border-line bg-canvas p-0.5 ${className}`}>
      {LANGUAGES.map((l) => {
        const active = lang === l.code;
        return (
          <button key={l.code} type="button" lang={l.code} onClick={() => choose(l.code)} aria-pressed={active}
            title={l.label}
            className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-all ${
              active ? "bg-surface text-ink shadow-xs" : "text-muted hover:text-ink"}`}>
            {l.code === "en" ? "EN" : "हि"}
            <span className="sr-only"> {l.label}</span>
          </button>
        );
      })}
    </div>
  );
}
