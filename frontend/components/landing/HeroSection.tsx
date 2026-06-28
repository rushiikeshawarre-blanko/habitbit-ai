"use client";

import React from "react";
import { useSession, signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import { Sparkles, Play, Shield, Check, Heart, ShieldAlert, Cpu } from "lucide-react";

export default function HeroSection() {
  const { data: session } = useSession();
  const router = useRouter();

  const handleCTA = () => {
    if (session) {
      router.push("/dashboard");
    } else {
      signIn("google", { callbackUrl: "/dashboard" });
    }
  };

  const handleWatchDemo = () => {
    const el = document.getElementById("product");
    if (el) {
      el.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <section id="home" className="relative pt-32 pb-24 overflow-hidden bg-[#09090B] text-white">
      {/* Background radial glow */}
      <div className="absolute top-1/4 right-0 w-[500px] h-[500px] bg-violet-600/10 rounded-full blur-[120px] pointer-events-none -mr-48 z-0" />
      
      <div className="max-w-[1280px] mx-auto px-6 relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-16 items-center">
          
          {/* Left Text Column */}
          <div className="lg:col-span-7 space-y-8 text-left animate-in fade-in slide-in-from-left-8 duration-500">
            {/* Tagline Box */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-semibold bg-violet-500/10 text-violet-300 border border-violet-500/20">
              <Sparkles className="h-3.5 w-3.5 text-violet-400" />
              <span>“If you do not eat right, you cannot think right.”</span>
            </div>

            {/* Main Headline */}
            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-black tracking-tight leading-none text-white">
              Every Food Order <br />
              Is A <span className="bg-gradient-to-r from-violet-400 via-purple-400 to-emerald-400 bg-clip-text text-transparent">Health Signal.</span>
            </h1>

            {/* Supporting Copy */}
            <p className="text-zinc-400 text-lg sm:text-xl max-w-xl leading-relaxed">
              HabitBite transforms your Swiggy and Zomato order history into personalized health intelligence—without calorie counting, food journals, or manual tracking.
            </p>

            {/* CTAs */}
            <div className="flex flex-col sm:flex-row gap-4 pt-2">
              <button
                onClick={handleCTA}
                className="px-8 py-4 bg-violet-600 hover:bg-violet-500 text-white font-bold rounded-xl shadow-lg hover:shadow-violet-500/20 transition-all duration-300 transform hover:-translate-y-0.5 cursor-pointer text-center"
              >
                {session ? "Go to Dashboard" : "Get Started"}
              </button>
              <button
                onClick={handleWatchDemo}
                className="flex items-center justify-center gap-2.5 px-8 py-4 bg-white/5 hover:bg-white/10 text-white font-bold rounded-xl border border-white/10 transition-all duration-300 transform hover:-translate-y-0.5 cursor-pointer"
              >
                <Play className="h-4 w-4 fill-current" />
                <span>Watch Demo</span>
              </button>
            </div>

            {/* Trust Badges */}
            <div className="pt-6 border-t border-white/5">
              <span className="text-[10px] uppercase tracking-widest text-zinc-500 font-bold block mb-4">
                TRUSTED ATTRIBUTES
              </span>
              <div className="flex flex-wrap gap-x-6 gap-y-3 text-xs text-zinc-400 font-medium">
                <span className="flex items-center gap-1.5">
                  <Check className="h-4 w-4 text-emerald-400" /> AI Food Classification
                </span>
                <span className="flex items-center gap-1.5">
                  <Check className="h-4 w-4 text-emerald-400" /> Explainable Health Scores
                </span>
                <span className="flex items-center gap-1.5">
                  <Check className="h-4 w-4 text-emerald-400" /> Privacy First
                </span>
                <span className="flex items-center gap-1.5">
                  <Check className="h-4 w-4 text-emerald-400" /> Built for India
                </span>
                <span className="flex items-center gap-1.5">
                  <Check className="h-4 w-4 text-emerald-400" /> Gmail Integration
                </span>
              </div>
            </div>
          </div>

          {/* Right Dashboard Preview Column */}
          <div className="lg:col-span-5 flex justify-center relative animate-in fade-in slide-in-from-right-8 duration-500 delay-100">
            {/* Dashboard Mockup Card */}
            <div className="w-full max-w-sm rounded-2xl border border-white/10 bg-[#111115]/95 p-6 shadow-2xl relative z-10 transition-all duration-300 hover:translate-y-[-4px] hover:border-white/15 animate-float">
              {/* Card Header */}
              <div className="flex justify-between items-center pb-4 border-b border-white/5 mb-6">
                <div className="flex items-center gap-2">
                  <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                  <span className="text-[10px] font-bold text-zinc-400 font-mono tracking-wider">LIVE PRODUCT PREVIEW</span>
                </div>
                <span className="px-2 py-0.5 rounded text-[9px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  HEALTH INDEX 72%
                </span>
              </div>

              {/* Health Score Circular Indicator */}
              <div className="flex flex-col items-center justify-center mb-6 py-2">
                <div className="h-28 w-28 rounded-full border-4 border-dashed border-violet-500/30 flex items-center justify-center relative bg-gradient-to-b from-violet-500/5 to-transparent">
                  <div className="text-center">
                    <span className="text-4xl font-black text-white">79</span>
                    <span className="text-[9px] text-zinc-500 uppercase tracking-widest font-bold block">Score</span>
                  </div>
                </div>
                <span className="text-xs text-zinc-400 mt-3 font-semibold">Moderately Healthy Range</span>
              </div>

              {/* Factors */}
              <div className="space-y-3 pt-2">
                <div className="p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/15 flex items-start gap-3">
                  <Heart className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                  <div className="text-left">
                    <h4 className="text-xs font-bold text-white">Low Sugary Beverage Intake</h4>
                    <p className="text-[10px] text-zinc-400 leading-relaxed mt-0.5">Only 6.5% of total orders contain drinks.</p>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-amber-500/5 border border-amber-500/15 flex items-start gap-3">
                  <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
                  <div className="text-left">
                    <h4 className="text-xs font-bold text-white">Weekend Binge Detected</h4>
                    <p className="text-[10px] text-zinc-400 leading-relaxed mt-0.5">Score drops by 16 points compared to weekdays.</p>
                  </div>
                </div>
              </div>
            </div>
            
            {/* Soft Purple Glow Behind Mockup */}
            <div className="absolute inset-0 bg-violet-600/10 rounded-full blur-[80px] scale-75 -z-10 pointer-events-none" />
          </div>

        </div>
      </div>
    </section>
  );
}
