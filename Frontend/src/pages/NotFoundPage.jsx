import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { useT } from "../i18n";

export default function NotFoundPage() {
  const { t } = useT();
  return (
    <div className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center
                    gap-4 px-6 text-center">
      <Compass size={48} className="text-accent" />
      <h2 className="page-title">{t("Page not found")}</h2>
      <p className="text-sm text-slate-500">{t("The page you are looking for doesn't exist or is not available yet.")}</p>
      <Link to="/"
        className="rounded-lg bg-primary px-6 py-2.5 text-sm font-semibold text-white
                   hover:bg-primary-hover">{t("Back to Home")}</Link>
    </div>
  );
}
