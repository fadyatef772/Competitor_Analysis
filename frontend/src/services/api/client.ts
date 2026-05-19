import axios, { AxiosError } from "axios";
import { toast } from "sonner";

import { supabase } from "../supabase";
import type { ApiError } from "@/types/api";

const baseURL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" },
  timeout: 30_000,
});

// ── Request interceptor: inject Supabase JWT ────────────────────────────────
apiClient.interceptors.request.use(async (config) => {
  const { data } = await supabase.auth.getSession();
  const token = data.session?.access_token;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor: surface API errors consistently ──────────────────
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiError>) => {
    if (error.response) {
      const payload = error.response.data?.error;
      const status = error.response.status;
      const message = payload?.message ?? `Request failed (${status})`;

      // 401 → session likely expired; sign the user out
      if (status === 401) {
        toast.error("Session expired. Please sign in again.");
        void supabase.auth.signOut();
      } else if (status === 429) {
        toast.error("Too many requests. Please slow down.");
      } else if (status >= 500) {
        toast.error("Server error. Please try again shortly.");
      } else {
        toast.error(message);
      }
    } else if (error.request) {
      toast.error("Network error — is the backend reachable?");
    }
    return Promise.reject(error);
  }
);
