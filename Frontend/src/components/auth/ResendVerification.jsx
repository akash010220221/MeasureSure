import { useState } from "react";
import { Loader2, MailCheck } from "lucide-react";
import api, { parseApiError } from "../../api";
import { useT } from "../../i18n";

/** "Didn't get the email?" button — asks the server to send a fresh verification link. */
export default function ResendVerification({ email }) {
  const { t } = useT();
  const [state, setState] = useState({ busy: false, message: "", error: "" });

  const resend = async () => {
    setState({ busy: true, message: "", error: "" });
    try {
      const { data } = await api.post("auth/verify-email/resend/", { email });
      setState({ busy: false, message: data.message, error: "" });
    } catch (err) {
      setState({
        busy: false, message: "",
        error: err.response?.status === 429
          ? "Too many requests. Please wait a while before trying again."
          : parseApiError(err).message,
      });
    }
  };

  return (
    <div className="space-y-2">
      <button type="button" onClick={resend} disabled={state.busy || !email}
        className="inline-flex items-center gap-2 rounded-lg border border-[#1a3a6b] px-4 py-2 text-sm
                   font-medium text-[#1a3a6b] hover:bg-[#1a3a6b]/5 disabled:opacity-50">
        {state.busy ? <Loader2 size={15} className="animate-spin" /> : <MailCheck size={15} />}{t("Resend verification email")}</button>
      {state.message && <p role="status" className="text-sm text-green-700">{state.message}</p>}
      {state.error && <p role="alert" className="text-sm text-red-600">{state.error}</p>}
    </div>
  );
}
