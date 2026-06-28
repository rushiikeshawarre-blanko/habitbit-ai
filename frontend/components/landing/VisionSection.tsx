"use client";

import React from "react";
import { Award } from "lucide-react";

export default function VisionSection() {
  return (
    <section id="vision" className="py-32 bg-[#09090B] text-white border-b border-white/5 relative overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[400px] h-[400px] bg-violet-600/5 rounded-full blur-[100px] pointer-events-none" />
      
      <div className="max-w-[1280px] mx-auto px-6 text-center relative z-10 space-y-8">
        <div className="flex justify-center">
          <div className="h-10 w-10 rounded-lg bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
            <Award className="h-5 w-5 text-violet-400" />
          </div>
        </div>
        
        <div className="max-w-3xl mx-auto space-y-4">
          <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
            THE PLATFORM VISION
          </span>
          <h2 className="text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight leading-tight text-white">
            Today we analyse food orders. <br />
            <span className="text-zinc-500">Tomorrow we enable preventive healthcare for millions.</span>
          </h2>
        </div>

        <p className="text-zinc-400 text-base sm:text-lg max-w-xl mx-auto leading-relaxed">
          HabitBite transforms everyday food-ordering behaviour into actionable health intelligence that empowers individuals, supports preventive healthcare, strengthens corporate wellness programmes, and enables smarter wellness decisions for employers and insurers.
        </p>
      </div>
    </section>
  );
}
