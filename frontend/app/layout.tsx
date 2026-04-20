import type { Metadata } from "next";
import { DM_Sans, Space_Mono } from "next/font/google";
import { Toaster } from "react-hot-toast";
import "./globals.css";

const dmSans = DM_Sans({
  subsets: ["latin"],
  variable: "--font-dm-sans",
  display: "swap",
});

const spaceMono = Space_Mono({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-space-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "VideoForge — AI YouTube Video Generator",
  description:
    "Generate fully automated, AI-narrated educational YouTube videos from a script. Tamil, English, Tanglish supported.",
  keywords: ["AI video generator", "Tamil YouTube", "automated video", "TTS", "educational content"],
  openGraph: {
    title: "VideoForge",
    description: "AI-powered YouTube video generation pipeline",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${dmSans.variable} ${spaceMono.variable}`}>
      <body>
        {children}
        <Toaster
          position="top-right"
          toastOptions={{
            style: {
              background: "#13172200",
              backdropFilter: "blur(12px)",
              border: "1px solid rgba(255,255,255,0.1)",
              color: "#f0f2f8",
              fontFamily: "DM Sans, sans-serif",
              fontSize: "14px",
            },
            success: { iconTheme: { primary: "#22c55e", secondary: "#022c11" } },
            error:   { iconTheme: { primary: "#f87171", secondary: "#1a0000" } },
          }}
        />
      </body>
    </html>
  );
}
