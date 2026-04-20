"use client";
import useSWR from "swr";
import Link from "next/link";
import { authApi, jobsApi } from "@/lib/api";
import { formatDistanceToNow } from "date-fns";

function StatusBadge({ status }: { status: string }) {
  const cls: Record<string, string> = {
    pending:              "badge-pending",
    processing:           "badge-processing",
    awaiting_local_worker:"badge-awaiting",
    completed:            "badge-completed",
    failed:               "badge-failed",
  };
  const label: Record<string, string> = {
    awaiting_local_worker: "awaiting worker",
  };
  return (
    <span style={{
      padding: "2px 8px", borderRadius: "6px", fontSize: "0.75rem",
      fontWeight: 600, fontFamily: "var(--font-mono)",
    }} className={cls[status] || "badge-pending"}>
      {label[status] || status}
    </span>
  );
}

function StatCard({ label, value, sub, color }: { label: string; value: number | string; sub?: string; color?: string }) {
  return (
    <div className="card" style={{ padding: "1.25rem 1.5rem" }}>
      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "0.5rem" }}>{label}</div>
      <div style={{ fontSize: "2rem", fontWeight: 800, color: color || "var(--text)", lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: "0.75rem", color: "var(--text-dim)", marginTop: "0.25rem" }}>{sub}</div>}
    </div>
  );
}

export default function DashboardPage() {
  const { data: profile } = useSWR("me", authApi.me);
  const { data: jobsData } = useSWR("jobs", jobsApi.list);
  const stats = profile?.stats || {};
  const jobs = jobsData?.jobs?.slice(0, 5) || [];

  return (
    <div style={{ padding: "2rem", maxWidth: 900, margin: "0 auto" }}>

      {/* ── Header ─────────────────────────────────────────────────── */}
      <div style={{ marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.25rem" }}>
          Welcome back 👋
        </h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
          Here's what's happening with your video pipeline.
        </p>
      </div>

      {/* ── Stats row ──────────────────────────────────────────────── */}
      <div style={{
        display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
        gap: "1rem", marginBottom: "2rem",
      }}>
        <StatCard label="Total jobs" value={stats.total ?? "—"} />
        <StatCard label="Completed" value={stats.completed ?? "—"} color="var(--brand)" />
        <StatCard label="Processing" value={stats.processing ?? "—"} color="var(--accent)" />
        <StatCard label="Failed" value={stats.failed ?? "—"} color="var(--danger)" />
      </div>

      {/* ── CTA ────────────────────────────────────────────────────── */}
      <Link href="/jobs/new" className="card card-hover" style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "1.25rem 1.5rem", marginBottom: "2rem", textDecoration: "none",
        background: "var(--brand-glow)", border: "1px solid rgba(34,197,94,0.2)",
        cursor: "pointer",
      }}>
        <div>
          <div style={{ fontWeight: 700, color: "var(--brand)", marginBottom: "0.25rem" }}>
            + Create new video job
          </div>
          <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            AI writes the script, TTS narrates, Pexels assembles B-roll
          </div>
        </div>
        <span style={{ fontSize: "1.5rem", color: "var(--brand)" }}>→</span>
      </Link>

      {/* ── Recent jobs ────────────────────────────────────────────── */}
      <div>
        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between",
          marginBottom: "1rem",
        }}>
          <h2 style={{ fontSize: "1.1rem", fontWeight: 700 }}>Recent jobs</h2>
          <Link href="/jobs" style={{ fontSize: "0.85rem", color: "var(--brand)", textDecoration: "none" }}>
            View all →
          </Link>
        </div>

        {jobs.length === 0 ? (
          <div className="card" style={{
            padding: "3rem", textAlign: "center",
            color: "var(--text-muted)", fontSize: "0.9rem",
          }}>
            <div style={{ fontSize: "2.5rem", marginBottom: "0.75rem" }}>🎬</div>
            No jobs yet. Create your first one above!
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
            {jobs.map((job: any) => (
              <Link key={job.id} href={`/jobs/${job.id}`} style={{ textDecoration: "none" }}>
                <div className="card card-hover" style={{
                  padding: "1rem 1.25rem",
                  display: "flex", alignItems: "center", gap: "1rem",
                }}>
                  <div style={{
                    width: 36, height: 36, borderRadius: "8px",
                    background: "rgba(255,255,255,0.05)",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: "1.1rem", flexShrink: 0,
                  }}>📹</div>
                  <div style={{ flex: 1, overflow: "hidden" }}>
                    <div style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.2rem" }}>
                      {job.seo_title || `${job.subject} — ${job.medium}`}
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-dim)" }}>
                      {formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}
                    </div>
                  </div>
                  <StatusBadge status={job.status} />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>

      {/* ── Deployment mode info ───────────────────────────────────── */}
      <div className="card" style={{
        padding: "1.25rem", marginTop: "2rem",
        display: "flex", gap: "1rem", alignItems: "flex-start",
      }}>
        <span style={{ fontSize: "1.5rem" }}>ℹ️</span>
        <div>
          <div style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.35rem" }}>
            Two rendering modes available
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", lineHeight: 1.7 }}>
            <b style={{ color: "var(--text)" }}>☁️ Cloud mode</b> — lightweight, no FFmpeg required. Cloudinary handles transforms. Run jobs from any browser.<br />
            <b style={{ color: "var(--text)" }}>💻 Local worker mode</b> — run <code style={{ fontSize: "0.8rem", background: "rgba(255,255,255,0.08)", padding: "1px 5px", borderRadius: 4 }}>python worker/local_worker.py</code> on your machine for full FFmpeg rendering.
          </div>
        </div>
      </div>
    </div>
  );
}
