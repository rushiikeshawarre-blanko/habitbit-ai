"use client";

import React from "react";
import { Mail, RefreshCw, Cpu, Award } from "lucide-react";

export default function HowItWorksSection() {
  const steps = [
    {
      title: "Connect Gmail",
      desc: "Securely connect your Gmail account via one-click read-only auth.",
      icon: Mail
    },
    {
      title: "Import Orders",
      desc: "Automatically scan and import Swiggy and Zomato receipt confirmations.",
      icon: RefreshCw
    },
    {
      title: "AI Classification",
      desc: "Classify items by food groups, processing levels, and nutrient profiles.",
      icon: Cpu
    },
    {
      title: "Health Intelligence",
      desc: "Receive explainable health scores, positive/negative indexes, and tips.",
      icon: Award
    }
  ];

  return (
    <section id="how-it-works" className="py-28 bg-[#09090B] text-white border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6 text-center space-y-16">
        
        {/* Title */}
        <div className="max-w-2xl mx-auto space-y-4">
          <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
            HOW IT WORKS
          </span>
          <h2 className="text-4xl sm:text-5xl font-black tracking-tight text-white">
            Zero effort dietary tracking.
          </h2>
          <p className="text-zinc-400 text-base max-w-lg mx-auto">
            Connect once and let HabitBite map your behavioral data in the background.
          </p>
        </div>

        {/* Grid cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 text-left">
          {steps.map((step, idx) => {
            const Icon = step.icon;
            return (
              <div 
                key={idx} 
                className="relative p-6 rounded-2xl border border-white/5 bg-[#111115] hover:border-white/10 transition-all duration-300 hover:translate-y-[-4px]"
              >
                {/* Step number badge */}
                <div className="absolute top-4 right-4 text-[9px] font-bold text-zinc-600 font-mono">
                  STEP 0{idx + 1}
                </div>
                <div className="h-10 w-10 rounded-lg bg-zinc-900 border border-white/5 flex items-center justify-center mb-6">
                  <Icon className="h-5 w-5 text-violet-400" />
                </div>
                <h3 className="text-base font-bold text-white mb-2">{step.title}</h3>
                <p className="text-xs text-zinc-400 leading-relaxed">{step.desc}</p>
              </div>
            );
          })}
        </div>

        {/* Supporting statement */}
        <div className="pt-6">
          <div className="inline-flex flex-wrap justify-center gap-x-8 gap-y-3 text-sm font-semibold text-zinc-500">
            <span className="flex items-center gap-2">✓ No calorie counting</span>
            <span className="flex items-center gap-2">✓ No food diary</span>
            <span className="flex items-center gap-2">✓ No manual tracking</span>
          </div>
        </div>

      </div>
    </section>
  );
}
