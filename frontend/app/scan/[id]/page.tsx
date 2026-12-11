import React from "react";
import { SiteNav } from "@/components/shared/SiteNav";
import { SiteFooter } from "@/components/shared/SiteFooter";
import { WorkspaceScanner } from "@/components/scanner/WorkspaceScanner";

export default async function ScanDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  return (
    <div className="min-h-screen flex flex-col bg-obsidian text-cool-silver">
      <SiteNav mode="dark" />
      <main className="flex-1">
        <WorkspaceScanner initialScanId={id} />
      </main>
      <SiteFooter />
    </div>
  );
}
