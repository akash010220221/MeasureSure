import { Link } from "react-router-dom";
import { Compass } from "lucide-react";

export default function NotFoundPage() {
  return (
    <div className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center
                    gap-4 px-6 text-center">
      <Compass size={48} className="text-[#f4a700]" />
      <h2 className="text-2xl font-bold text-[#1a3a6b]">Page not found</h2>
      <p className="text-sm text-gray-500">
        The page you are looking for doesn't exist or is not available yet.
      </p>
      <Link to="/"
        className="rounded-lg bg-[#1a3a6b] px-6 py-2.5 text-sm font-semibold text-white
                   hover:bg-[#152f58]">
        Back to Home
      </Link>
    </div>
  );
}
