"use client";

import React from "react";
import { Cpu, ShieldCheck, Activity, Brain, Mail } from "lucide-react";

export default function CapabilityStrip() {
  const capabilities = [
    { label: "AI Food Classification", icon: Cpu },
    { label: "Explainable Health Scores", icon: Brain },
    { label: "Behaviour Analytics", icon: Activity },
    { label: "Gmail Integration", icon: Mail },
    { label: "Privacy First", icon: ShieldCheck }
  ];

  return (
    <div className="border-y border-white/5 bg-[#0b0b0e] py-8 overflow-hidden select-none">
      <div className="max-w-[1280px] mx-auto px-6">
        <div className="flex flex-wrap justify-between items-center gap-6 md:gap-8">
          {capabilities.map((cap, idx) => {
            const Icon = cap.icon;
            return (
              <div 
                key={idx} 
                className="flex items-center gap-3 text-zinc-400 font-semibold text-xs md:text-sm transition-colors hover:text-white"
              >
                <Icon className="h-4.5 w-4.5 text-violet-400 shrink-0" />
                <span>{cap.label}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
