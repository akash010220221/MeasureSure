import { useEffect, useRef } from "react";
import { useT } from "../../i18n";

/**
 * Six (or `length`) one-digit boxes for an emailed code. Controlled: `value` is an
 * array of digits, `onChange(next)` gets the new array, `onComplete(code)` fires when
 * every box is filled. Handles typing, backspace, arrow keys, paste and the OS
 * "one-time-code" autofill. Changing `focusKey` moves focus back to the first box.
 */
export default function CodeInput({
  length = 6, value, onChange, onComplete, disabled = false, invalid = false, shake = 0, focusKey = 0,
}) {
  const { t } = useT();
  const refs = useRef([]);

  useEffect(() => {
    if (focusKey) refs.current[0]?.focus();
  }, [focusKey]);

  const focusBox = (i) => requestAnimationFrame(() => refs.current[i]?.focus());

  const commit = (next) => {
    onChange(next);
    if (onComplete && next.every(Boolean)) onComplete(next.join(""));
  };

  // Write `raw` digits from box `start` onward (typing, paste, or autofill)
  const fill = (start, raw) => {
    const next = [...value];
    for (let k = 0; k < raw.length && start + k < length; k++) next[start + k] = raw[k];
    focusBox(Math.min(start + raw.length, length - 1));
    commit(next);
  };

  const handleChange = (i, e) => {
    let raw = e.target.value.replace(/\D/g, "");
    if (!raw) {
      const next = [...value];
      next[i] = "";
      onChange(next);
      return;
    }
    if (raw.length === 2 && value[i]) raw = raw.replace(value[i], "") || raw.slice(-1); // typed over a digit
    fill(i, raw);
  };

  const handleKeyDown = (i, e) => {
    if (e.key === "Backspace" && !value[i] && i > 0) {
      e.preventDefault();
      const next = [...value];
      next[i - 1] = "";
      onChange(next);
      focusBox(i - 1);
    } else if (e.key === "ArrowLeft" && i > 0) {
      e.preventDefault();
      focusBox(i - 1);
    } else if (e.key === "ArrowRight" && i < length - 1) {
      e.preventDefault();
      focusBox(i + 1);
    }
  };

  const handlePaste = (i, e) => {
    const raw = e.clipboardData.getData("text").replace(/\D/g, "");
    if (!raw) return;
    e.preventDefault();
    fill(raw.length >= length ? 0 : i, raw);
  };

  return (
    <fieldset disabled={disabled}>
      <legend className="sr-only">{t("Verification code")}</legend>
      <div key={shake} className={`flex justify-between gap-2 sm:gap-3 ${shake ? "animate-shake" : ""}`}>
        {value.map((d, i) => (
          <input
            key={i}
            ref={(el) => { refs.current[i] = el; }}
            value={d}
            onChange={(e) => handleChange(i, e)}
            onKeyDown={(e) => handleKeyDown(i, e)}
            onPaste={(e) => handlePaste(i, e)}
            onFocus={(e) => e.target.select()}
            inputMode="numeric"
            pattern="[0-9]*"
            autoComplete={i === 0 ? "one-time-code" : "off"}
            autoFocus={i === 0}
            aria-label={t("Digit {i} of {n}", { i: i + 1, n: length })}
            aria-invalid={invalid || undefined}
            className={`h-14 w-full min-w-0 rounded-xl border bg-surface text-center font-mono text-2xl font-semibold
              text-ink shadow-xs transition-all duration-150 focus:outline-none focus:ring-4 sm:h-16
              ${invalid ? "border-red-300 focus:border-danger focus:ring-red-500/10"
                : d ? "border-primary/50 focus:border-primary focus:ring-primary/10"
                  : "border-line focus:border-primary focus:ring-primary/10"}`}
          />
        ))}
      </div>
    </fieldset>
  );
}
