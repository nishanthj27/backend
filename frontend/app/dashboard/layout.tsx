"use client";
import { useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuthStore } from "@/lib/store";

const NAV = [
  { href: "/dashboard",      icon: "⊞",  label: "Overview" },
  { href: "/jobs",           icon: "🎬",  label: "Jobs" },
  { href: "/jobs/new",       icon: "+",   label: "New Job", primary: true },
  { href: "/settings",       icon: "⚙",  label: "Settings" },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, init, signOut } = useAuthStore();

  useEffect(() => {
    const unsub = init();
    return unsub;
  }, [init]);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  if (loading || !user) return (
    <div style={{
      minHeight: "100dvh", display: "flex", alignItems: "center", justifyContent: "center",
      background: "var(--bg)",
    }}>
      <div style={{
        display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem",
      }}>
        <div style={{
          width: 40, height: 40, borderRadius: "50%",
          border: "3px solid var(--border-strong)", borderTopColor: "var(--brand)",
          animation: "spin 0.8s linear infinite",
        }} />
        <span style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>Loading…</span>
      </div>
    </div>
  );

  return (
    <div style={{ display: "flex", minHeight: "100dvh", background: "var(--bg)" }}>

      {/* ── Sidebar ───────────────────────────────────────────────────── */}
      <aside style={{
        width: 220, flexShrink: 0, borderRight: "1px solid var(--border)",
        display: "flex", flexDirection: "column",
        background: "rgba(255,255,255,0.01)",
        position: "sticky", top: 0, height: "100dvh", overflowY: "auto",
      }}>
        {/* Logo */}
        <div style={{
          padding: "1.5rem 1.25rem 1rem",
          borderBottom: "1px solid var(--border)",
          display: "flex", alignItems: "center", gap: "0.5rem",
        }}>
          <span style={{ fontSize: "1.3rem" }}>🎬</span>
          <span style={{ fontWeight: 700, fontSize: "1.05rem" }}>VideoForge</span>
        </div>

        {/* Nav */}
        <nav style={{ padding: "0.75rem 0.75rem", flex: 1 }}>
          {NAV.map((item) => {
            const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
            return (
              <Link key={item.href} href={item.href} style={{
                display: "flex", alignItems: "center", gap: "0.625rem",
                padding: "0.5rem 0.75rem", borderRadius: "8px",
                marginBottom: "0.25rem", textDecoration: "none", fontSize: "0.9rem",
                fontWeight: item.primary ? 600 : 500,
                background: item.primary
                  ? "var(--brand-glow)"
                  : active
                  ? "rgba(255,255,255,0.06)"
                  : "transparent",
                color: item.primary
                  ? "var(--brand)"
                  : active
                  ? "var(--text)"
                  : "var(--text-muted)",
                border: item.primary ? "1px solid rgba(34,197,94,0.2)" : "1px solid transparent",
                transition: "all 0.15s",
              }}>
                <span style={{ fontSize: item.primary ? "1rem" : "0.85rem", fontWeight: 700 }}>
                  {item.icon}
                </span>
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* User */}
        <div style={{
          padding: "1rem 1.25rem",
          borderTop: "1px solid var(--border)",
          display: "flex", alignItems: "center", gap: "0.625rem",
        }}>
          <div style={{
            width: 30, height: 30, borderRadius: "50%",
            background: "linear-gradient(135deg, var(--brand), var(--accent))",
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: "0.7rem", fontWeight: 700, color: "#fff", flexShrink: 0,
          }}>
            {(user.email?.[0] ?? "U").toUpperCase()}
          </div>
          <div style={{ overflow: "hidden", flex: 1 }}>
            <div style={{ fontSize: "0.8rem", fontWeight: 600, color: "var(--text)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              {user.user_metadata?.display_name || user.email?.split("@")[0]}
            </div>
            <div style={{ fontSize: "0.7rem", color: "var(--text-dim)" }}>Free tier</div>
          </div>
          <button onClick={signOut} style={{
            background: "none", border: "none", cursor: "pointer",
            color: "var(--text-dim)", fontSize: "0.9rem", padding: "4px",
            borderRadius: "4px", transition: "color 0.15s",
          }} title="Sign out">↪</button>
        </div>
      </aside>

      {/* ── Main content ──────────────────────────────────────────────── */}
      <main style={{ flex: 1, overflow: "auto" }}>
        {children}
      </main>
    </div>
  );
}
