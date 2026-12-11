"use client";

import React, { createContext, useContext, useState } from "react";

interface ScanDraftContextValue {
  draftUrl: string;
  setDraftUrl: (url: string) => void;
  consumeDraftUrl: () => string;
}

const ScanDraftContext = createContext<ScanDraftContextValue | null>(null);

export function ScanDraftProvider({ children }: { children: React.ReactNode }) {
  const [draftUrl, setDraftUrl] = useState("");

  const consumeDraftUrl = () => {
    const current = draftUrl;
    setDraftUrl("");
    return current;
  };

  return (
    <ScanDraftContext.Provider value={{ draftUrl, setDraftUrl, consumeDraftUrl }}>
      {children}
    </ScanDraftContext.Provider>
  );
}

export function useScanDraft() {
  const ctx = useContext(ScanDraftContext);
  if (!ctx) {
    throw new Error("useScanDraft must be used within ScanDraftProvider");
  }
  return ctx;
}
