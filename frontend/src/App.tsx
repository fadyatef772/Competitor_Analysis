import { Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "./layouts/AppLayout";
import { AuthLayout } from "./layouts/AuthLayout";
import { useAuth } from "./hooks/useAuth";

import { DashboardPage } from "./pages/DashboardPage";
import { JobsPage } from "./pages/JobsPage";
import { BrandDetailPage } from "./pages/BrandDetailPage";
import { CompetitorPage } from "./pages/CompetitorPage";
import { CompetitorDetailPage } from "./pages/CompetitorDetailPage";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";

// v2 intelligence pages
import { ViralGalleryPage } from "./pages/ViralGalleryPage";
import { HookLibraryPage } from "./pages/HookLibraryPage";
import { TrendAlertsPage } from "./pages/TrendAlertsPage";
import { PersonasPage } from "./pages/PersonasPage";
import { CollectionsPage } from "./pages/CollectionsPage";
import { NicheScannerPage } from "./pages/NicheScannerPage";

// v3 connected ecosystem
import { InstagramIntelPage } from "./pages/InstagramIntelPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="text-muted-foreground text-sm">Loading…</div>
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function PublicOnly({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (user) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route
        element={
          <PublicOnly>
            <AuthLayout />
          </PublicOnly>
        }
      >
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
      </Route>

      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        {/* Command Center */}
        <Route path="/" element={<DashboardPage />} />
        <Route path="/jobs" element={<JobsPage />} />

        {/* Intelligence */}
        <Route path="/viral" element={<ViralGalleryPage />} />
        <Route path="/hooks" element={<HookLibraryPage />} />
        <Route path="/trends" element={<TrendAlertsPage />} />
        <Route path="/personas" element={<PersonasPage />} />

        {/* Discover */}
        <Route path="/competitor" element={<CompetitorPage />} />
        <Route path="/competitor/:username" element={<CompetitorDetailPage />} />
        <Route path="/niche" element={<NicheScannerPage />} />
        <Route path="/instagram" element={<InstagramIntelPage />} />
        <Route path="/collections" element={<CollectionsPage />} />

        {/* Detail pages */}
        <Route path="/brands/:username" element={<BrandDetailPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
