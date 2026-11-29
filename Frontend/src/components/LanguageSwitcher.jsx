import { useEffect, useRef } from "react";
import { LANGUAGES, useT } from "../i18n";
import { useAuth } from "../context/AuthContext";
import api from "../api";

/**
 * English / हिन्दी toggle. For a signed-in user the choice is also saved to the
 * profile, so emails and SMS use the same language; on sign-in the site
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

  return (
    <div role="group" aria-label="Language / भाषा" className={`flex items-center gap-1 ${className}`}>
      {LANGUAGES.map((l, i) => (
        <span key={l.code} className="flex items-center gap-1">
          {i > 0 && <span aria-hidden="true">|</span>}
          <button type="button" lang={l.code} onClick={() => choose(l.code)} aria-pressed={lang === l.code}
            className={lang === l.code ? "font-semibold text-white" : "hover:text-white hover:underline"}>
            {l.label}
          </button>
        </span>
      ))}
    </div>
  );
}
