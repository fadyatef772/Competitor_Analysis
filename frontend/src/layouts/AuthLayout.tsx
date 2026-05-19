import { Outlet } from "react-router-dom";
import { Sparkles } from "lucide-react";

export function AuthLayout() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <div className="w-full max-w-md">
        <div className="mb-6 flex items-center justify-center gap-2 text-primary">
          <Sparkles className="h-6 w-6" />
          <span className="text-lg font-semibold">Competitor Intel</span>
        </div>
        <Outlet />
      </div>
    </div>
  );
}
