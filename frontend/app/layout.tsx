import type { Metadata } from "next";
import { IBM_Plex_Mono, Inter, Space_Grotesk } from "next/font/google";
import "@/styles/globals.css";
import { ToastProvider } from "@/components/shared/ToastProvider";
import { ScanDraftProvider } from "@/components/shared/ScanDraftContext";

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-space-grotesk",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-inter",
});

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-ibm-plex-mono",
});

export const metadata: Metadata = {
  title: "URL X-RAY — See Beyond the Link",
  description:
    "Expose hidden redirects, inspect domain and TLS intelligence, and understand URL security risks before clicking.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${spaceGrotesk.variable} ${inter.variable} ${ibmPlexMono.variable}`}
    >
      <body className="min-h-screen flex flex-col antialiased">
        <ToastProvider>
          <ScanDraftProvider>{children}</ScanDraftProvider>
        </ToastProvider>
      </body>
    </html>
  );
}
