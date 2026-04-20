"use client";
import { useState, useEffect } from "react";
import useSWR from "swr";
import toast from "react-hot-toast";
import { authApi } from "@/lib/api";

export default function SettingsPage() {
  const { data: profile, mutate } = useSWR("me-settings", authApi.me);
  const user = profile?.user;

  const [form, setForm] = useState({
    display_name: "", youtube_channel: "",
    default_language: "Tamil", default_medium: "English",
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setForm({
        display_name:     user.user_metadata?.display_name || "",
        youtube_channel:  user.user_metadata?.youtube_channel || "",
        default_language: user.user_metadata?.default_language || "Tamil",
        default_medium:   user.user_metadata?.default_medium || "English",
      });
    }
  }, [user]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await authApi.updateProfile(form);
      mutate();
      toast.success("Settings saved!");
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  }

  const stats = profile?.stats || {};

  return (
    <div style={{ padding: "2rem", maxWidth: 680, margin: "0 auto" }}>
      <div style={{ marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.6rem", fontWeight: 800 }}>Settings</h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginTop: "0.2rem" }}>
          Manage your profile and defaults
        </p>
      </div>

      {/* Profile */}
      <section className="card" style={{ padding: "1.5rem", marginBottom: "1.25rem" }}>
        <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "1.25rem", letterSpacing: "0.05em" }}>
          PROFILE
        </h2>
        <form onSubmit={handleSave}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1rem" }}>
            <div>
              <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
                Display name
              </label>
              <input className="input" value={form.display_name}
                onChange={(e) => setForm(f => ({ ...f, display_name: e.target.value }))} />
            </div>
            <div>
              <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
                Email
              </label>
              <input className="input" value={user?.email || ""} disabled
                style={{ opacity: 0.5, cursor: "not-allowed" }} />
            </div>
            <div>
              <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
                YouTube channel name
              </label>
              <input className="input" placeholder="e.g. TN Kalvi Hub" value={form.youtube_channel}
                onChange={(e) => setForm(f => ({ ...f, youtube_channel: e.target.value }))} />
            </div>
          </div>
          <h3 style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--text-muted)", margin: "1.25rem 0 0.75rem", letterSpacing: "0.05em" }}>
            DEFAULTS
          </h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1.25rem" }}>
            <div>
              <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
                Default language
              </label>
              <select className="input" value={form.default_language}
                onChange={(e) => setForm(f => ({ ...f, default_language: e.target.value }))}>
                <option>Tamil</option><option>English</option><option>Tanglish</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
                Default medium
              </label>
              <select className="input" value={form.default_medium}
                onChange={(e) => setForm(f => ({ ...f, default_medium: e.target.value }))}>
                <option>English</option><option>Tamil</option>
              </select>
            </div>
          </div>
          <button type="submit" className="btn btn-primary" disabled={saving} style={{ fontSize: "0.9rem" }}>
            {saving ? "Saving…" : "Save changes"}
          </button>
        </form>
      </section>

      {/* Usage stats */}
      <section className="card" style={{ padding: "1.5rem", marginBottom: "1.25rem" }}>
        <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "1.25rem", letterSpacing: "0.05em" }}>
          USAGE
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem" }}>
          {[
            { label: "Total jobs",  val: stats.total ?? 0 },
            { label: "Completed",   val: stats.completed ?? 0, color: "var(--brand)" },
            { label: "Active",      val: stats.processing ?? 0, color: "var(--accent)" },
            { label: "Failed",      val: stats.failed ?? 0, color: "var(--danger)" },
          ].map((s) => (
            <div key={s.label} style={{ textAlign: "center" }}>
              <div style={{ fontSize: "1.75rem", fontWeight: 800, color: s.color || "var(--text)" }}>{s.val}</div>
              <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>{s.label}</div>
            </div>
          ))}
        </div>
        <div style={{
          marginTop: "1.25rem", padding: "0.75rem 1rem",
          background: "var(--brand-glow)", borderRadius: "8px",
          border: "1px solid rgba(34,197,94,0.2)",
          fontSize: "0.82rem", color: "var(--text-muted)",
        }}>
          <b style={{ color: "var(--brand)" }}>Free tier:</b> {stats.total ?? 0}/5 jobs used.{" "}
          <span style={{ color: "var(--text-dim)" }}>Upgrade coming soon for unlimited jobs.</span>
        </div>
      </section>

      {/* API info */}
      <section className="card" style={{ padding: "1.5rem" }}>
        <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "1rem", letterSpacing: "0.05em" }}>
          STACK INFO
        </h2>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {[
            ["AI / LLM",   "Groq LLaMA 3.1 8B (free tier)"],
            ["TTS",        "Gemini 2.5 Flash Preview + edge-tts fallback"],
            ["Video",      "Pexels API (free)"],
            ["Storage",    "Cloudinary (25 GB free)"],
            ["Auth / DB",  "Supabase (free tier)"],
            ["Queue",      "Celery + Upstash Redis (free)"],
            ["Hosting",    "Render.com (API) + Vercel (frontend)"],
          ].map(([k, v]) => (
            <div key={k} style={{ display: "flex", gap: "0.75rem", fontSize: "0.85rem" }}>
              <span style={{ color: "var(--text-dim)", width: 90, flexShrink: 0 }}>{k}</span>
              <span style={{ color: "var(--text-muted)" }}>{v}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
