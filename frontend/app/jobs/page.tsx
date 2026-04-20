"use client";
import useSWR from "swr";
import Link from "next/link";
import { useState } from "react";
import toast from "react-hot-toast";
import { jobsApi } from "@/lib/api";
import { formatDistanceToNow } from "date-fns";

function Badge({ status }: { status: string }) {
  const cls: Record<string, string> = {
    pending: "badge-pending", processing: "badge-processing",
    awaiting_local_worker: "badge-awaiting", completed: "badge-completed", failed: "badge-failed",
  };
  return (
    <span className={cls[status] || "badge-pending"} style={{
      padding: "2px 8px", borderRadius: "6px", fontSize: "0.73rem", fontWeight: 700, fontFamily: "var(--font-mono)",
    }}>
      {status === "awaiting_local_worker" ? "awaiting" : status}
    </span>
  );
}

export default function JobsListPage() {
  const { data, mutate } = useSWR("jobs-list", jobsApi.list);
  const [deleting, setDeleting] = useState<string | null>(null);
  const jobs = data?.jobs || [];

  async function handleDelete(e: React.MouseEvent, id: string) {
    e.preventDefault();
    if (!confirm("Delete this job?")) return;
    setDeleting(id);
    try {
      await jobsApi.delete(id);
      toast.success("Deleted");
      mutate();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setDeleting(null);
    }
  }

  return (
    <div style={{ padding: "2rem", maxWidth: 900, margin: "0 auto" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "1.75rem", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h1 style={{ fontSize: "1.6rem", fontWeight: 800 }}>All jobs</h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginTop: "0.2rem" }}>
            {jobs.length} job{jobs.length !== 1 ? "s" : ""}
          </p>
        </div>
        <Link href="/jobs/new" className="btn btn-primary" style={{ fontSize: "0.9rem" }}>
          + New job
        </Link>
      </div>

      {jobs.length === 0 ? (
        <div className="card" style={{ padding: "4rem", textAlign: "center" }}>
          <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>🎬</div>
          <div style={{ fontWeight: 700, marginBottom: "0.5rem" }}>No jobs yet</div>
          <div style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem" }}>
            Create your first automated video job
          </div>
          <Link href="/jobs/new" className="btn btn-primary">Get started →</Link>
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
                  width: 42, height: 42, borderRadius: "10px",
                  background: "rgba(255,255,255,0.05)",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  fontSize: "1.2rem", flexShrink: 0,
                }}>
                  {job.status === "completed" ? "✅" : job.status === "failed" ? "❌" : "⏳"}
                </div>

                <div style={{ flex: 1, overflow: "hidden" }}>
                  <div style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.2rem",
                    whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {job.seo_title || `${job.subject} — ${job.medium} Medium`}
                  </div>
                  <div style={{ fontSize: "0.78rem", color: "var(--text-dim)", display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                    <span>{formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}</span>
                    <span style={{ fontFamily: "var(--font-mono)" }}>{job.mode}</span>
                    <span>{job.language || "Tamil"}</span>
                  </div>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: "0.625rem", flexShrink: 0 }}>
                  <Badge status={job.status} />
                  <button
                    onClick={(e) => handleDelete(e, job.id)}
                    disabled={deleting === job.id}
                    style={{
                      background: "none", border: "none", cursor: "pointer",
                      color: "var(--text-dim)", padding: "4px", borderRadius: "4px",
                      fontSize: "0.875rem",
                    }}
                    title="Delete"
                  >🗑️</button>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
