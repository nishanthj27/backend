"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import toast from "react-hot-toast";
import { jobsApi, videosApi } from "@/lib/api";
import { createClient } from "@/lib/supabase";
import { formatDistanceToNow } from "date-fns";

const STEP_ICONS: Record<string, string> = {
  script_generation:     "📝",
  audio_generation:      "🎙️",
  audio_upload:          "☁️",
  keyword_extraction:    "🔑",
  video_fetch:           "🎬",
  video_upload:          "⬆️",
  local_worker_handoff:  "💻",
  seo_generation:        "📈",
  final_video_upload:    "✅",
  local_audio_download:  "⬇️",
  local_clip_rendering:  "🎞️",
  local_final_merge:     "🔗",
  pipeline:              "⚙️",
};

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, { bg: string; color: string }> = {
    pending:              { bg: "rgba(251,191,36,0.1)",  color: "#fbbf24" },
    processing:           { bg: "rgba(167,139,250,0.1)", color: "#a78bfa" },
    awaiting_local_worker:{ bg: "rgba(96,165,250,0.1)",  color: "#60a5fa" },
    completed:            { bg: "var(--brand-glow)",      color: "var(--brand)" },
    failed:               { bg: "rgba(248,113,113,0.1)",  color: "#f87171" },
  };
  const c = colors[status] || colors.pending;
  return (
    <span style={{
      padding: "4px 10px", borderRadius: "8px", fontSize: "0.8rem",
      fontWeight: 700, fontFamily: "var(--font-mono)",
      background: c.bg, color: c.color, textTransform: "uppercase",
    }}>
      {status === "awaiting_local_worker" ? "Awaiting Worker" : status}
    </span>
  );
}

function StepRow({ step }: { step: any }) {
  const icon = STEP_ICONS[step.step] || "▸";
  const colors = { done: "var(--brand)", failed: "var(--danger)", started: "var(--accent)" };
  const color = colors[step.status as keyof typeof colors] || "var(--text-dim)";

  return (
    <div style={{
      display: "flex", alignItems: "flex-start", gap: "0.75rem",
      padding: "0.625rem 0",
      borderBottom: "1px solid var(--border)",
    }}>
      <span style={{ fontSize: "1rem", marginTop: 1 }}>{icon}</span>
      <div style={{ flex: 1 }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <span style={{ fontWeight: 600, fontSize: "0.875rem", color }}>
            {step.step.replace(/_/g, " ")}
          </span>
          <span style={{ fontSize: "0.72rem", color: "var(--text-dim)", fontFamily: "var(--font-mono)" }}>
            {step.status}
          </span>
        </div>
        {step.detail && (
          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.15rem", wordBreak: "break-all" }}>
            {step.detail}
          </div>
        )}
        <div style={{ fontSize: "0.72rem", color: "var(--text-dim)", marginTop: "0.2rem" }}>
          {new Date(step.ts).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
}

export default function JobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [job, setJob] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [seo, setSeo] = useState<any>(null);
  const [loadingSeo, setLoadingSeo] = useState(false);

  useEffect(() => {
    // Initial load
    jobsApi.get(id).then((j) => { setJob(j); setLoading(false); }).catch(() => setLoading(false));

    // Realtime via Supabase
    const supabase = createClient();
    const channel = supabase
      .channel(`job-${id}`)
      .on(
        "postgres_changes",
        { event: "UPDATE", schema: "public", table: "jobs", filter: `id=eq.${id}` },
        (payload) => { setJob((prev: any) => ({ ...prev, ...payload.new })); }
      )
      .subscribe();

    return () => { supabase.removeChannel(channel); };
  }, [id]);

  async function handleRetry() {
    try {
      await jobsApi.retry(id);
      toast.success("Job re-queued!");
      const j = await jobsApi.get(id);
      setJob(j);
    } catch (e: any) {
      toast.error(e.message);
    }
  }

  async function handleDelete() {
    if (!confirm("Delete this job?")) return;
    try {
      await jobsApi.delete(id);
      router.push("/jobs");
    } catch (e: any) {
      toast.error(e.message);
    }
  }

  async function generateSEO() {
    if (!job?.generated_script) return toast.error("Script not available yet");
    setLoadingSeo(true);
    try {
      const res = await videosApi.generateSEO({
        script: job.generated_script,
        subject: job.subject,
      });
      setSeo(res);
      toast.success("SEO generated!");
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoadingSeo(false);
    }
  }

  if (loading) return (
    <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
      <div style={{ width: 32, height: 32, borderRadius: "50%", border: "3px solid var(--border-strong)", borderTopColor: "var(--brand)", animation: "spin 0.8s linear infinite" }} />
    </div>
  );

  if (!job) return (
    <div style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>
      Job not found. <Link href="/jobs" style={{ color: "var(--brand)" }}>Back to jobs</Link>
    </div>
  );

  const steps: any[] = job.processing_steps || [];
  const isProcessing = ["pending", "processing"].includes(job.status);

  return (
    <div style={{ padding: "2rem", maxWidth: 900, margin: "0 auto" }}>

      {/* ── Back + Header ────────────────────────────────────────────── */}
      <Link href="/jobs" style={{ fontSize: "0.85rem", color: "var(--text-muted)", textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.3rem", marginBottom: "1.25rem" }}>
        ← All jobs
      </Link>

      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "1rem", marginBottom: "1.5rem", flexWrap: "wrap" }}>
        <div>
          <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.4rem" }}>
            {job.seo_title || `${job.subject} — ${job.medium} Medium`}
          </h1>
          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
            <StatusBadge status={job.status} />
            <span style={{ fontSize: "0.8rem", color: "var(--text-dim)" }}>
              {formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}
            </span>
            <span style={{ fontSize: "0.8rem", color: "var(--text-dim)", fontFamily: "var(--font-mono)" }}>
              {job.mode}
            </span>
            {isProcessing && <div className="pulse-dot" />}
          </div>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          {job.status === "failed" && (
            <button onClick={handleRetry} className="btn btn-secondary" style={{ fontSize: "0.85rem" }}>
              🔄 Retry
            </button>
          )}
          <button onClick={handleDelete} className="btn btn-ghost" style={{ fontSize: "0.85rem", color: "var(--danger)" }}>
            🗑️ Delete
          </button>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 340px", gap: "1.5rem" }}>

        {/* ── Left: pipeline steps ─────────────────────────────────── */}
        <div>
          <div className="card" style={{ padding: "1.25rem" }}>
            <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "0.75rem", letterSpacing: "0.05em" }}>
              PIPELINE PROGRESS
            </h2>
            {steps.length === 0 ? (
              <div style={{ color: "var(--text-dim)", fontSize: "0.85rem", padding: "1rem 0" }}>
                {isProcessing ? "Waiting for worker to pick up job…" : "No steps yet."}
              </div>
            ) : (
              steps.map((s, i) => <StepRow key={i} step={s} />)
            )}
            {isProcessing && (
              <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginTop: "0.75rem", color: "var(--accent)", fontSize: "0.82rem" }}>
                <div style={{ width: 6, height: 6, borderRadius: "50%", background: "var(--accent)", animation: "pulseDot 2s ease-in-out infinite" }} />
                Processing…
              </div>
            )}
          </div>

          {/* Local worker note */}
          {job.status === "awaiting_local_worker" && (
            <div className="card" style={{ marginTop: "1rem", padding: "1.25rem", border: "1px solid rgba(96,165,250,0.25)", background: "rgba(96,165,250,0.05)" }}>
              <div style={{ fontWeight: 700, color: "#60a5fa", marginBottom: "0.5rem" }}>💻 Local worker required</div>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", lineHeight: 1.7 }}>
                This job is ready for FFmpeg rendering. Run the local worker on your machine:
              </div>
              <pre style={{
                marginTop: "0.75rem", padding: "0.75rem",
                background: "rgba(0,0,0,0.4)", borderRadius: "8px",
                fontSize: "0.82rem", fontFamily: "var(--font-mono)",
                color: "#86efac", overflow: "auto",
              }}>cd videoforge/worker{"\n"}python local_worker.py</pre>
            </div>
          )}

          {/* Generated script */}
          {job.generated_script && (
            <div className="card" style={{ marginTop: "1rem", padding: "1.25rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
                <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)" }}>GENERATED SCRIPT</h2>
                <button onClick={() => { navigator.clipboard.writeText(job.generated_script); toast.success("Copied!"); }}
                  className="btn btn-ghost" style={{ fontSize: "0.78rem" }}>Copy</button>
              </div>
              <pre style={{
                whiteSpace: "pre-wrap", wordBreak: "break-word",
                fontSize: "0.83rem", color: "var(--text-muted)", lineHeight: 1.7,
                maxHeight: 240, overflow: "auto",
              }}>{job.generated_script}</pre>
            </div>
          )}
        </div>

        {/* ── Right: outputs ───────────────────────────────────────── */}
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>

          {/* Video */}
          {job.video_url && (
            <div className="card" style={{ padding: "1.25rem" }}>
              <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "0.75rem" }}>🎬 VIDEO</h2>
              <video controls style={{ width: "100%", borderRadius: "8px", background: "#000" }} src={job.video_url} />
              <a href={job.video_url} target="_blank" rel="noopener noreferrer" className="btn btn-primary"
                style={{ width: "100%", marginTop: "0.75rem", fontSize: "0.85rem" }}>
                ⬇️ Download
              </a>
            </div>
          )}

          {/* Audio */}
          {job.audio_url && (
            <div className="card" style={{ padding: "1.25rem" }}>
              <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "0.75rem" }}>🎙️ AUDIO</h2>
              <audio controls style={{ width: "100%" }} src={job.audio_url} />
            </div>
          )}

          {/* SEO */}
          <div className="card" style={{ padding: "1.25rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
              <h2 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--text-muted)" }}>📈 SEO</h2>
              {!seo && job.generated_script && (
                <button onClick={generateSEO} className="btn btn-ghost" style={{ fontSize: "0.78rem" }} disabled={loadingSeo}>
                  {loadingSeo ? "⏳" : "Generate"}
                </button>
              )}
            </div>

            {(seo || job.seo_title) ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                <div>
                  <div style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--text-dim)", marginBottom: "0.25rem" }}>TITLE</div>
                  <div style={{ fontSize: "0.875rem", fontWeight: 600 }}>{seo?.title || job.seo_title}</div>
                </div>
                {(seo?.tags || job.seo_tags) && (
                  <div>
                    <div style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--text-dim)", marginBottom: "0.35rem" }}>TAGS</div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.3rem" }}>
                      {(seo?.tags || job.seo_tags || []).slice(0, 10).map((t: string, i: number) => (
                        <span key={i} style={{
                          fontSize: "0.72rem", padding: "2px 6px", borderRadius: "5px",
                          background: "rgba(255,255,255,0.06)", color: "var(--text-muted)",
                        }}>#{t}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div style={{ fontSize: "0.82rem", color: "var(--text-dim)" }}>
                {job.generated_script ? "Click Generate to get SEO metadata" : "Available after script generation"}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
