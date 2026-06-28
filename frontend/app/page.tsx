"use client";

import React, { Suspense, useEffect } from "react";
import { useSession } from "next-auth/react";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, RefreshCw } from "lucide-react";

import Navbar from "@/components/landing/Navbar";
import HeroSection from "@/components/landing/HeroSection";
import CapabilityStrip from "@/components/landing/CapabilityStrip";
import ProblemSection from "@/components/landing/ProblemSection";
import WhyNowSection from "@/components/landing/WhyNowSection";
import HowItWorksSection from "@/components/landing/HowItWorksSection";
import ProductShowcase from "@/components/landing/ProductShowcase";
import ExplainabilitySection from "@/components/landing/ExplainabilitySection";
import BenefitsSection from "@/components/landing/BenefitsSection";
import VisionSection from "@/components/landing/VisionSection";
import CTASection from "@/components/landing/CTASection";
import Footer from "@/components/landing/Footer";

function RedirectMessage() {
  const searchParams = useSearchParams();
  const message = searchParams.get("message");

  if (message !== "please_sign_in") return null;

  return (
    <div className="fixed bottom-6 right-6 z-50 p-4 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20 flex items-center gap-3 shadow-lg animate-in fade-in slide-in-from-bottom-4 duration-300">
      <AlertCircle className="h-5 w-5 shrink-0 text-rose-400" />
      <span className="text-sm font-medium">Please sign in with Google to access your dashboard.</span>
    </div>
  );
}

export default function Home() {
  const { status } = useSession();
  const router = useRouter();

  // Automatically redirect authenticated users to the protected dashboard
  useEffect(() => {
    if (status === "authenticated") {
      router.replace("/dashboard");
    }
  }, [status, router]);

  // Render a loading state while redirecting or validating sessions
  if (status === "loading" || status === "authenticated") {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-screen text-slate-100 bg-[#09090B]">
        <div className="flex flex-col items-center gap-4 animate-in fade-in duration-300">
          <div className="h-12 w-12 rounded-xl bg-violet-600 flex items-center justify-center font-bold text-2xl text-white shadow-[0_0_25px_rgba(139,92,246,0.65)] animate-pulse">
            HB
          </div>
          <div className="flex items-center gap-2 text-zinc-500 text-sm font-semibold">
            <RefreshCw className="h-4 w-4 animate-spin text-violet-400" />
            <span>Connecting session...</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col min-h-screen bg-[#09090B] text-white selection:bg-violet-600/30">
      <Navbar />
      
      <main className="flex-1">
        <HeroSection />
        <CapabilityStrip />
        <ProblemSection />
        <WhyNowSection />
        <HowItWorksSection />
        <ProductShowcase />
        <ExplainabilitySection />
        <BenefitsSection />
        <VisionSection />
        <CTASection />
      </main>

      <Footer />

      <Suspense fallback={null}>
        <RedirectMessage />
      </Suspense>
    </div>
  );
}
