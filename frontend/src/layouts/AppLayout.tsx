import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BookMarked,
  Brain,
  Briefcase,
  Flame,
  LayoutDashboard,
  LogOut,
  Radar,
  Sparkles,
  TrendingUp,
  Users,
  Zap,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import { cn } from "@/lib/utils";

const NAV_GROUPS = [
  {
    label: "Command Center",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
      { to: "/jobs", label: "Intel Center", icon: Briefcase, end: false },
    ],
  },
  {
    label: "Intelligence",
    items: [
      { to: "/viral", label: "Viral Gallery", icon: Flame, end: false },
      { to: "/hooks", label: "Hook Library", icon: Zap, end: false },
      { to: "/trends", label: "Trend Alerts", icon: Activity, end: false },
      { to: "/personas", label: "Audience Personas", icon: Users, end: false },
    ],
  },
  {
    label: "Discover",
    items: [
      { to: "/instagram", label: "Instagram Intel", icon: Brain, end: false },
      { to: "/competitor", label: "Competitor Intel", icon: TrendingUp, end: false },
      { to: "/niche", label: "Niche Scanner", icon: Radar, end: false },
      { to: "/collections", label: "Saved Collections", icon: BookMarked, end: false },
    ],
  },
];

export function AppLayout() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  const handleSignOut = async () => {
    await signOut();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-background">
      {/* ── Sidebar ─────────────────────────────────────────────────────── */}
      <aside className="hidden w-60 flex-col border-r border-border bg-card md:flex">
        {/* Logo */}
        <div className="flex h-14 items-center gap-2.5 border-b border-border px-5">
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/15">
            <Sparkles className="h-4 w-4 text-primary" />
          </div>
          <Link to="/" className="text-sm font-bold tracking-tight">
            VIRAL<span className="text-primary">OS</span>
          </Link>
          <span className="ml-auto rounded-full bg-primary/15 px-1.5 py-0.5 text-[10px] font-semibold text-primary">
            v2
          </span>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label} className="mb-4">
              <p className="mb-1.5 px-2 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
                {group.label}
              </p>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    cn(
                      "mb-0.5 flex items-center gap-2.5 rounded-md px-2.5 py-1.5 text-sm font-medium transition-all",
                      isActive
                        ? "bg-primary/15 text-primary"
                        : "text-muted-foreground hover:bg-accent hover:text-foreground"
                    )
                  }
                >
                  <item.icon className="h-4 w-4 shrink-0" />
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="border-t border-border p-3">
          <div className="mb-2 truncate px-1 text-[11px] text-muted-foreground">
            {user?.email}
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start gap-2 text-muted-foreground hover:text-foreground"
            onClick={handleSignOut}
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </Button>
        </div>
      </aside>

      {/* ── Main content ────────────────────────────────────────────────── */}
      <main className="flex-1 overflow-auto">
        <div className="container max-w-7xl px-6 py-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
