import React from "react";
import { SiteNav } from "@/components/shared/SiteNav";
import { SiteFooter } from "@/components/shared/SiteFooter";
import { HeroOpticalInstrument } from "@/components/landing/HeroOpticalInstrument";
import { HiddenJourneySection } from "@/components/landing/HiddenJourneySection";
import { HowItWorksSection } from "@/components/landing/HowItWorksSection";
import { CapabilitiesAndTrustSection } from "@/components/landing/CapabilitiesAndTrustSection";

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-chalk text-obsidian">
      <SiteNav mode="light" />
      <main className="flex-1">
        <HeroOpticalInstrument />
        <HiddenJourneySection />
        <HowItWorksSection />
        <CapabilitiesAndTrustSection />
      </main>
      <SiteFooter />
    </div>
  );
}
