"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import toast from "react-hot-toast";
import { jobsApi, videosApi, type CreateJobPayload } from "@/lib/api";

const SUBJECTS = ["Chemistry", "Physics", "Biology", "Maths", "Botany", "Zoology", "History", "Geography", "Economics", "Computer Science"];
const MEDIUMS  = ["English", "Tamil"];
const LANGS    = ["Tamil", "English", "Tanglish"] as const;
const MODES    = [
  { value: "cloud",        label: "☁️  Cloud mode",        desc: "Lightweight, no FFmpeg. Cloudinary transforms. Runs on Render." },
  { value: "local_worker", label: "💻 Local worker mode",   desc: "Full FFmpeg rendering on your machine. Best quality." },
] as const;

export default function NewJobPage() {
  const router = useRouter();

  const [form, setForm] = useState<CreateJobPayload>({
    subject: "",
    medium: "English",
    mode: "cloud",
    language: "Tamil",
    voice_name: "Puck",
    custom_script: "",
    topic_hints: "",
  });

  const [scriptPreview, setScriptPreview] = useState("");
  const [generatingScript, setGeneratingScript] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [tab, setTab] = useState<"auto" | "manual">("auto");

  const set = (key: keyof CreateJobPayload, val: string) =>
    setForm((f) => ({ ...f, [key]: val }));

  async function previewScript() {
    if (!form.subject) return toast.error("Enter a subject first");
    setGeneratingScript(true);
    try {
      const res = await videosApi.generateScript({
        subject: form.subject,
        medium: form.medium,
        language: form.language,
        topic_hints: form.topic_hints || undefined,
      });
      setScriptPreview(res.script);
      toast.success(`Script generated (${res.word_count} words)`);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setGeneratingScript(false);
    }
  }

  async function handleSubmit() {
    if (!form.subject.trim()) return toast.error("Subject is required");
    if (tab === "manual" && !form.custom_script?.trim()) {
      return toast.error("Paste your script or switch to Auto mode");
    }

    setSubmitting(true);
    try {
      const payload: CreateJobPayload = {
        ...form,
        custom_script: tab === "manual" ? form.custom_script : scriptPreview || undefined,
        topic_hints:   form.topic_hints || undefined,
      };
      const res = await jobsApi.create(payload);
      toast.success("Job queued successfully!");
      router.push(`/jobs/${res.job_id}`);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div style={{ padding: "2rem", maxWidth: 780, margin: "0 auto" }}>

      {/* ── Header ──────────────────────────────────────────────────── */}
      <div style={{ marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.25rem" }}>New video job</h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
          Fill in the details — AI handles the rest.
        </p>
      </div>

      {/* ── Basic info ─────────────────────────────────────────────── */}
      <section className="card" style={{ padding: "1.5rem", marginBottom: "1.25rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "1.25rem", color: "var(--text-muted)" }}>
          1. CONTENT DETAILS
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
          <div>
            <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
              Subject *
            </label>
            <input
              list="subjects-list"
              className="input"
              placeholder="e.g. Chemistry"
              value={form.subject}
              onChange={(e) => set("subject", e.target.value)}
            />
            <datalist id="subjects-list">
              {SUBJECTS.map((s) => <option key={s} value={s} />)}
            </datalist>
          </div>
          <div>
            <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
              Medium
            </label>
            <select className="input" value={form.medium} onChange={(e) => set("medium", e.target.value)}>
              {MEDIUMS.map((m) => <option key={m}>{m}</option>)}
            </select>
          </div>
          <div>
            <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
              Script language
            </label>
            <select className="input" value={form.language} onChange={(e) => set("language", e.target.value as any)}>
              {LANGS.map((l) => <option key={l}>{l}</option>)}
            </select>
          </div>
          <div>
            <label style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
              Topic hints <span style={{ opacity: 0.5 }}>(optional)</span>
            </label>
            <input className="input" placeholder="e.g. focus on organic chemistry" value={form.topic_hints || ""} onChange={(e) => set("topic_hints", e.target.value)} />
          </div>
        </div>
      </section>

      {/* ── Script ──────────────────────────────────────────────────── */}
      <section className="card" style={{ padding: "1.5rem", marginBottom: "1.25rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text-muted)" }}>
          2. SCRIPT
        </h2>

        {/* Tabs */}
        <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.25rem" }}>
          {(["auto", "manual"] as const).map((t) => (
            <button key={t} onClick={() => setTab(t)} className={tab === t ? "btn btn-primary" : "btn btn-secondary"}
              style={{ fontSize: "0.85rem", padding: "0.4rem 1rem" }}>
              {t === "auto" ? "🤖 AI generate" : "✍️ Paste my own"}
            </button>
          ))}
        </div>

        {tab === "auto" ? (
          <div>
            <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem", lineHeight: 1.6 }}>
              Groq LLaMA 3.1 will generate a YouTube-ready script from your subject and language choice. You can preview it before submitting.
            </div>
            <button onClick={previewScript} className="btn btn-secondary" disabled={generatingScript}
              style={{ fontSize: "0.85rem", marginBottom: scriptPreview ? "1rem" : 0 }}>
              {generatingScript ? "⏳ Generating…" : "✨ Preview AI script"}
            </button>
            {scriptPreview && (
              <textarea readOnly className="input" value={scriptPreview}
                style={{ marginTop: "0.75rem", minHeight: 180, fontSize: "0.85rem", resize: "vertical", fontFamily: "inherit" }} />
            )}
          </div>
        ) : (
          <textarea className="input" placeholder="Paste your script here…"
            value={form.custom_script || ""}
            onChange={(e) => set("custom_script", e.target.value)}
            style={{ minHeight: 200, fontSize: "0.85rem", resize: "vertical", fontFamily: "inherit" }}
          />
        )}
      </section>

      {/* ── Render mode ─────────────────────────────────────────────── */}
      <section className="card" style={{ padding: "1.5rem", marginBottom: "1.5rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text-muted)" }}>
          3. RENDERING MODE
        </h2>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          {MODES.map((m) => (
            <label key={m.value} style={{
              display: "flex", alignItems: "flex-start", gap: "0.75rem",
              padding: "1rem", borderRadius: "10px", cursor: "pointer",
              border: `1px solid ${form.mode === m.value ? "var(--brand)" : "var(--border)"}`,
              background: form.mode === m.value ? "var(--brand-glow)" : "rgba(255,255,255,0.02)",
              transition: "all 0.15s",
            }}>
              <input type="radio" name="mode" value={m.value} checked={form.mode === m.value}
                onChange={() => set("mode", m.value)} style={{ marginTop: 3 }} />
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.25rem" }}>{m.label}</div>
                <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>{m.desc}</div>
              </div>
            </label>
          ))}
        </div>
      </section>

      {/* ── Submit ──────────────────────────────────────────────────── */}
      <button onClick={handleSubmit} className="btn btn-primary" disabled={submitting}
        style={{ width: "100%", padding: "0.875rem", fontSize: "1rem" }}>
        {submitting ? "⏳ Queuing job…" : "🚀 Create & queue job"}
      </button>
    </div>
  );
}
