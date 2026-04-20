import axios from "axios";
import { createClient } from "./supabase";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "",
  timeout: 30_000,
});

// Inject Supabase access token on every request
api.interceptors.request.use(async (config) => {
  const supabase = createClient();
  const { data } = await supabase.auth.getSession();
  if (data.session?.access_token) {
    config.headers.Authorization = `Bearer ${data.session.access_token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg = err.response?.data?.detail || err.message || "Request failed";
    return Promise.reject(new Error(msg));
  }
);

// ── Job API ────────────────────────────────────────────────────────────────
export const jobsApi = {
  create: (payload: CreateJobPayload) =>
    api.post("/api/v1/jobs", payload).then((r) => r.data),

  list: (page = 1) =>
    api.get("/api/v1/jobs", { params: { page, limit: 20 } }).then((r) => r.data),

  get: (id: string) =>
    api.get(`/api/v1/jobs/${id}`).then((r) => r.data),

  retry: (id: string) =>
    api.post(`/api/v1/jobs/${id}/retry`).then((r) => r.data),

  delete: (id: string) =>
    api.delete(`/api/v1/jobs/${id}`).then((r) => r.data),
};

// ── Videos AI API ─────────────────────────────────────────────────────────
export const videosApi = {
  generateScript: (payload: ScriptPayload) =>
    api.post("/api/v1/videos/generate-script", payload).then((r) => r.data),

  generateSEO: (payload: SEOPayload) =>
    api.post("/api/v1/videos/generate-seo", payload).then((r) => r.data),

  generateThumbnail: (payload: ThumbnailPayload) =>
    api.post("/api/v1/videos/generate-thumbnail", payload).then((r) => r.data),

  generateVariations: (payload: VariationPayload) =>
    api.post("/api/v1/videos/generate-variations", payload).then((r) => r.data),
};

// ── Auth API ──────────────────────────────────────────────────────────────
export const authApi = {
  me: () => api.get("/api/v1/auth/me").then((r) => r.data),
  updateProfile: (data: Partial<ProfilePayload>) =>
    api.patch("/api/v1/auth/me", data).then((r) => r.data),
  usage: () => api.get("/api/v1/auth/usage").then((r) => r.data),
};

// ── Types ──────────────────────────────────────────────────────────────────
export interface CreateJobPayload {
  subject: string;
  medium: string;
  custom_script?: string;
  topic_hints?: string;
  mode: "cloud" | "local_worker";
  voice_name?: string;
  language?: "Tamil" | "English" | "Tanglish";
}

export interface ScriptPayload {
  subject: string;
  medium: string;
  language?: string;
  topic_hints?: string;
  target_duration_seconds?: number;
}

export interface SEOPayload {
  script: string;
  subject: string;
  channel_name?: string;
}

export interface ThumbnailPayload {
  subject: string;
  seo_title: string;
  style?: "bold" | "minimal" | "colorful";
}

export interface VariationPayload {
  original_script: string;
  num_variations?: number;
  tone?: "formal" | "casual" | "energetic";
}

export interface ProfilePayload {
  display_name: string;
  youtube_channel: string;
  default_language: string;
  default_medium: string;
}

export default api;
