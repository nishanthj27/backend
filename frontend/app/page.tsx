"use client";
import Link from "next/link";

const FEATURES = [
  { icon: "🧠", title: "AI Script Generation", desc: "Groq LLaMA 3.1 writes your full YouTube script in Tamil, English, or Tanglish." },
  { icon: "🎙️", title: "Neural TTS", desc: "Gemini TTS narrates your script with a natural, friendly educational voice." },
  { icon: "🎬", title: "Stock Video Assembly", desc: "Pexels API + semantic search auto-selects and assembles matching B-roll clips." },
  { icon: "📈", title: "SEO Optimization", desc: "AI-generated titles, descriptions, and 15 tags tuned for YouTube search." },
  { icon: "☁️", title: "Cloudinary Storage", desc: "All assets stored and served from global CDN — no S3 needed." },
  { icon: "⚡", title: "Async Queue System", desc: "Celery + Redis job queue with retry logic, progress tracking, and step logs." },
];

const STEPS = [
  { n: "01", title: "Enter subject & medium", desc: "e.g. Chemistry, English Medium" },
  { n: "02", title: "AI writes the script", desc: "Groq LLaMA generates a YouTube-ready script" },
  { n: "03", title: "Audio + Video assembled", desc: "TTS narration + Pexels B-roll + FFmpeg merge" },
  { n: "04", title: "SEO metadata ready", desc: "Title, description, tags — copy-paste to YouTube" },
];

export default function LandingPage() {
  return (
    <div style={{ minHeight: "100dvh", background: "var(--bg)", fontFamily: "var(--font-sans)" }}>

      {/* ── Nav ─────────────────────────────────────────────────────── */}
      <nav style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "1.25rem 2rem", borderBottom: "1px solid var(--border)",
        position: "sticky", top: 0, backdropFilter: "blur(20px)",
        background: "rgba(10,12,18,0.8)", zIndex: 50,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <span style={{ fontSize: "1.5rem" }}>🎬</span>
          <span style={{ fontWeight: 700, fontSize: "1.2rem", color: "var(--text)" }}>VideoForge</span>
          <span style={{
            fontSize: "0.65rem", fontWeight: 700, padding: "2px 6px",
            background: "var(--brand-glow)", color: "var(--brand)",
            border: "1px solid rgba(34,197,94,0.3)", borderRadius: "4px", letterSpacing: "0.05em",
          }}>BETA</span>
        </div>
        <div style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
          <Link href="/login" className="btn btn-ghost" style={{ fontSize: "0.9rem" }}>Sign in</Link>
          <Link href="/signup" className="btn btn-primary" style={{ fontSize: "0.9rem" }}>Get started free</Link>
        </div>
      </nav>

      {/* ── Hero ────────────────────────────────────────────────────── */}
      <section style={{
        textAlign: "center", padding: "6rem 1.5rem 4rem",
        position: "relative", overflow: "hidden",
      }}>
        {/* Glow orbs */}
        <div style={{
          position: "absolute", top: "10%", left: "50%", transform: "translate(-50%,-50%)",
          width: 600, height: 600, borderRadius: "50%",
          background: "radial-gradient(circle, rgba(34,197,94,0.08) 0%, transparent 70%)",
          pointerEvents: "none",
        }} />

        <div style={{ maxWidth: 780, margin: "0 auto", position: "relative" }}>
          <div style={{
            display: "inline-flex", alignItems: "center", gap: "0.5rem",
            padding: "0.35rem 0.875rem", borderRadius: "99px",
            background: "rgba(34,197,94,0.07)", border: "1px solid rgba(34,197,94,0.2)",
            fontSize: "0.8rem", color: "var(--brand)", fontWeight: 600,
            marginBottom: "2rem", letterSpacing: "0.04em",
          }}>
            <span style={{ width: 6, height: 6, borderRadius: "50%", background: "var(--brand)" }} />
            NOW WITH GROQ AI — 6× FASTER INFERENCE
          </div>

          <h1 style={{
            fontSize: "clamp(2.5rem, 6vw, 4rem)", fontWeight: 800, lineHeight: 1.1,
            letterSpacing: "-0.03em", marginBottom: "1.5rem",
          }}>
            <span style={{ color: "var(--text)" }}>Turn a subject name into a{" "}</span>
            <span className="gradient-text">YouTube-ready video</span>
          </h1>

          <p style={{
            fontSize: "1.15rem", color: "var(--text-muted)", maxWidth: 560, margin: "0 auto 2.5rem",
            lineHeight: 1.7,
          }}>
            AI writes the script, narrates in Tamil/English, finds matching B-roll from Pexels,
            assembles the video, and hands you SEO-optimized metadata. Zero manual editing.
          </p>

          <div style={{ display: "flex", gap: "1rem", justifyContent: "center", flexWrap: "wrap" }}>
            <Link href="/signup" className="btn btn-primary" style={{ fontSize: "1rem", padding: "0.75rem 2rem" }}>
              Create your first video →
            </Link>
            <Link href="/dashboard" className="btn btn-secondary" style={{ fontSize: "1rem", padding: "0.75rem 1.5rem" }}>
              View dashboard
            </Link>
          </div>

          <p style={{ marginTop: "1rem", fontSize: "0.8rem", color: "var(--text-dim)" }}>
            Free tier · No credit card · 5 jobs included
          </p>
        </div>
      </section>

      {/* ── How it works ─────────────────────────────────────────────── */}
      <section style={{ maxWidth: 960, margin: "0 auto", padding: "4rem 1.5rem" }}>
        <h2 style={{ textAlign: "center", fontSize: "1.8rem", fontWeight: 700, marginBottom: "3rem" }}>
          How it works
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "1.5rem" }}>
          {STEPS.map((s, i) => (
            <div key={i} className="card" style={{ padding: "1.5rem", position: "relative" }}>
              <div style={{
                fontSize: "0.7rem", fontWeight: 800, fontFamily: "var(--font-mono)",
                color: "var(--brand)", letterSpacing: "0.1em", marginBottom: "0.75rem",
              }}>{s.n}</div>
              <div style={{ fontWeight: 600, marginBottom: "0.4rem", fontSize: "0.95rem" }}>{s.title}</div>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", lineHeight: 1.6 }}>{s.desc}</div>
            </div>
          ))}
        </div>
      </section>

      {/* ── Features ─────────────────────────────────────────────────── */}
      <section style={{ maxWidth: 960, margin: "0 auto", padding: "2rem 1.5rem 6rem" }}>
        <h2 style={{ textAlign: "center", fontSize: "1.8rem", fontWeight: 700, marginBottom: "3rem" }}>
          Everything you need
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1.25rem" }}>
          {FEATURES.map((f, i) => (
            <div key={i} className="card card-hover" style={{ padding: "1.5rem", display: "flex", gap: "1rem" }}>
              <div style={{ fontSize: "1.75rem", flexShrink: 0 }}>{f.icon}</div>
              <div>
                <div style={{ fontWeight: 600, marginBottom: "0.35rem" }}>{f.title}</div>
                <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", lineHeight: 1.6 }}>{f.desc}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ── Tech stack badge row ──────────────────────────────────────── */}
      <section style={{
        borderTop: "1px solid var(--border)", borderBottom: "1px solid var(--border)",
        padding: "1.5rem 2rem",
        display: "flex", flexWrap: "wrap", gap: "0.75rem", justifyContent: "center",
        background: "rgba(255,255,255,0.01)",
      }}>
        {[
          "Next.js 14","FastAPI","Celery + Redis","Supabase (Auth + DB)",
          "Cloudinary","Groq LLaMA 3.1","Gemini TTS","Pexels API","FFmpeg","Whisper",
        ].map((t) => (
          <span key={t} style={{
            padding: "0.3rem 0.75rem", borderRadius: "6px", fontSize: "0.78rem",
            fontFamily: "var(--font-mono)", background: "rgba(255,255,255,0.04)",
            border: "1px solid var(--border)", color: "var(--text-muted)",
          }}>{t}</span>
        ))}
      </section>

      {/* ── Footer ───────────────────────────────────────────────────── */}
      <footer style={{
        padding: "2rem", textAlign: "center",
        fontSize: "0.8rem", color: "var(--text-dim)",
      }}>
        © 2025 VideoForge · Built with ❤️ for remote-job seekers
      </footer>
    </div>
  );
}
