"use client";

import React, { Suspense, useEffect } from "react";
import { 
  Sparkles, 
  PieChart, 
  Activity, 
  Shield,
  CheckCircle,
  AlertCircle,
  RefreshCw,
  Mail
} from "lucide-react";
import { useSession } from "next-auth/react";
import { useSearchParams, useRouter } from "next/navigation";
import SignInButton from "@/components/auth/sign-in-button";

function RedirectMessage() {
  const searchParams = useSearchParams();
  const message = searchParams.get("message");

  if (message !== "please_sign_in") return null;

  return (
    <div className="w-full max-w-xl mx-auto mb-8 p-4 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20 flex items-center gap-3 justify-center animate-in fade-in slide-in-from-top-2 duration-300">
      <AlertCircle className="h-5 w-5 shrink-0 text-rose-400" />
      <span className="text-sm font-medium">Please sign in with Google to access your dashboard.</span>
    </div>
  );
}

export default function Home() {
  const { data: session, status } = useSession();
  const router = useRouter();

  // Automatically redirect authenticated users to the protected dashboard
  useEffect(() => {
    if (status === "authenticated") {
      router.replace("/dashboard");
    }
  }, [status, router]);

  // Render a clean, premium loading/transition state while verifying session or redirecting
  if (status === "loading" || status === "authenticated") {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-screen text-slate-100 bg-[#060608]">
        <div className="flex flex-col items-center gap-4">
          <div className="h-12 w-12 rounded-xl bg-violet-600 flex items-center justify-center font-bold text-2xl text-white shadow-[0_0_25px_rgba(139,92,246,0.65)] animate-pulse">
            HB
          </div>
          <div className="flex items-center gap-2 text-slate-400 text-sm">
            <RefreshCw className="h-4 w-4 animate-spin text-violet-400" />
            <span>Verifying session...</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col min-h-screen text-slate-100 bg-[#060608]">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-white/5 bg-[#060608]/85 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-violet-600 flex items-center justify-center font-bold text-xl tracking-tight text-white shadow-[0_0_15px_rgba(139,92,246,0.5)]">
              HB
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-white">Habit<span className="text-violet-400">Bite</span></span>
              <span className="ml-2 px-1.5 py-0.5 rounded text-[10px] font-semibold bg-violet-500/10 text-violet-300 border border-violet-500/25">HEALTH INDEX</span>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <SignInButton />
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="flex-1 mx-auto max-w-7xl w-full px-4 sm:px-6 lg:px-8 py-16 flex flex-col items-center justify-center">
        
        {/* Middleware redirect warning message */}
        <Suspense fallback={null}>
          <RedirectMessage />
        </Suspense>

        {/* Hero & Onboarding Section */}
        <div className="text-center max-w-4xl mx-auto flex flex-col items-center">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-violet-500/10 text-violet-300 border border-violet-500/20 mb-6 animate-float">
            <Sparkles className="h-3.5 w-3.5 text-violet-400" />
            Google OAuth & Supabase Sync Enabled
          </div>

          <h1 className="text-5xl sm:text-7xl font-extrabold tracking-tight text-white leading-tight">
            Stop guessing calories. <br className="hidden sm:inline" />
            Track <span className="bg-gradient-to-r from-violet-400 via-purple-400 to-emerald-400 bg-clip-text text-transparent">real dietary choices.</span>
          </h1>
          
          <p className="mt-6 text-lg sm:text-xl text-slate-400 max-w-2xl leading-relaxed">
            HabitBite analyzes your Swiggy and Zomato delivery history using a nutritionist-designed rules engine. Clear tagging, binge tracking, and zero artificial metrics.
          </p>

          {/* Onboarding Panel */}
          <div className="w-full max-w-lg mt-10 p-6 rounded-2xl glass-panel border border-white/10 text-left space-y-5 shadow-[0_0_40px_rgba(139,92,246,0.1)]">
            <div className="space-y-1.5">
              <h3 className="text-lg font-bold text-white">Start Your Dietary Audit</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Connect your Google account to log in. This initiates a secure, read-only session to audit your order tags and delivery habits.
              </p>
            </div>

            {/* Email Account Requirement Warning */}
            <div className="p-4 rounded-xl bg-violet-500/5 border border-violet-500/15 space-y-2.5">
              <div className="flex items-center gap-2 text-violet-400 font-semibold text-xs">
                <Mail className="h-4 w-4" />
                <span>Google/Gmail Account Requirement</span>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                HabitBite resolves order receipts directly from delivery confirmations. <strong>You must sign in using the Gmail account connected to your Swiggy and/or Zomato profiles.</strong>
              </p>
            </div>

            {/* Privacy Guarantee Note */}
            <div className="flex items-start gap-2.5 text-[11px] text-slate-400 leading-relaxed">
              <Shield className="h-4.5 w-4.5 text-emerald-500 shrink-0 mt-0.5" />
              <span>
                <strong>Privacy First:</strong> We request standard profile permissions only. We strictly analyze food invoices—no personal emails are ever scanned or stored.
              </span>
            </div>

            <div className="pt-2 flex flex-col items-center gap-3">
              <SignInButton />
              <span className="text-[10px] text-slate-500 font-medium">By continuing, you agree to our read-only food data auditing.</span>
            </div>
          </div>
        </div>

        {/* Feature Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full max-w-5xl mt-24">
          <div className="glass-panel p-6 border border-white/5 bg-white/[0.02]">
            <div className="h-10 w-10 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center mb-4">
              <Activity className="h-5 w-5 text-emerald-400" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">No Calorie Hallucinations</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Emails and receipts don't contain serving sizes. Instead of fake calorie estimates, we tag and audit real meals (e.g. Junk, Fast Food, High Protein).
            </p>
          </div>

          <div className="glass-panel p-6 border border-white/5 bg-white/[0.02]">
            <div className="h-10 w-10 rounded-lg bg-violet-500/10 border border-violet-500/20 flex items-center justify-center mb-4">
              <PieChart className="h-5 w-5 text-violet-400" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">Nutritionist Rules Engine</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Your Health and Protein scores are calculated by rules defined by clinical dietitians. Every factor is explained clearly.
            </p>
          </div>

          <div className="glass-panel p-6 border border-white/5 bg-white/[0.02]">
            <div className="h-10 w-10 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center mb-4">
              <Shield className="h-5 w-5 text-blue-400" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">Secure Google Auth</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              We sync your profile using Google Identity. Basic profile permissions only—no Gmail access requested or required in this sprint.
            </p>
          </div>
        </div>

        {/* Dashboard Visual Preview Mock */}
        <div className="w-full max-w-4xl mt-16 p-2 rounded-2xl border border-white/5 bg-white/[0.01] backdrop-blur-3xl shadow-2xl relative overflow-hidden group">
          <div className="absolute inset-0 bg-gradient-to-tr from-violet-600/5 to-emerald-500/5 opacity-50 pointer-events-none" />
          <div className="rounded-xl border border-white/10 overflow-hidden bg-[#111118]/80 p-8 flex flex-col md:flex-row items-center gap-8">
            <div className="flex-1 space-y-4 text-left">
              <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest">Platform Preview</span>
              <h3 className="text-2xl font-bold text-white">Interactive Dietary Auditing</h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Unlock full access to your personalized food habit dashboard: monthly spending graphs, weekly binge indexes, most ordered restaurants, and a chat interface to consult your AI Coach.
              </p>
              <div className="pt-2">
                <SignInButton />
              </div>
            </div>
            <div className="w-full md:w-80 shrink-0 aspect-[4/3] rounded-lg bg-[#060608] border border-white/5 p-4 flex flex-col justify-between shadow-inner">
              <div className="flex justify-between items-center pb-2 border-b border-white/5">
                <span className="text-[10px] font-semibold text-slate-400 font-mono">DEMO PROFILE</span>
                <span className="px-1.5 py-0.5 rounded text-[8px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold">HEALTHY 65%</span>
              </div>
              <div className="flex items-center justify-center py-4 relative">
                <div className="text-center">
                  <span className="text-3xl font-black text-white">72</span>
                  <span className="text-[10px] text-slate-500 block uppercase tracking-wider font-bold">Health Score</span>
                </div>
              </div>
              <div className="space-y-1.5">
                <div className="flex items-center gap-2 text-[10px] text-slate-300">
                  <CheckCircle className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                  <span className="truncate">Low sugary beverage intake frequency</span>
                </div>
                <div className="flex items-center gap-2 text-[10px] text-slate-300">
                  <CheckCircle className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                  <span className="truncate">Strong protein inclusion (64/100)</span>
                </div>
              </div>
            </div>
          </div>
        </div>

      </main>
    </div>
  );
}
