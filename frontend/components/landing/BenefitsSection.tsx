"use client";

import React from "react";
import { User, Briefcase, HeartPulse, ShieldAlert } from "lucide-react";

export default function BenefitsSection() {
  const cards = [
    {
      title: "Individuals",
      desc: "Understand eating habits and improve long-term lifestyle choices without manual calorie logging.",
      icon: User
    },
    {
      title: "Employers",
      desc: "Support healthier employees, reduce absenteeism, and create evidence-backed wellness plans.",
      icon: Briefcase
    },
    {
      title: "Healthcare Providers",
      desc: "Enable proactive, preventive healthcare by analyzing patient eating behavior history.",
      icon: HeartPulse
    },
    {
      title: "Insurance Providers",
      desc: "Enable behavioral-based wellness pricing model engagement and lower claims risk profiling.",
      icon: ShieldAlert
    }
  ];

  return (
    <section className="py-28 bg-[#0b0b0e] text-white border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6 text-center space-y-16">
        
        {/* Title */}
        <div className="max-w-2xl mx-auto space-y-4">
          <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
            WHO BENEFITS
          </span>
          <h2 className="text-4xl sm:text-5xl font-black tracking-tight text-white">
            Health intelligence for everyone.
          </h2>
          <p className="text-zinc-400 text-base max-w-lg mx-auto">
            Translating transactional logs into wellness insights for consumers and stakeholders alike.
          </p>
        </div>

        {/* Quadrant grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-left">
          {cards.map((card, idx) => {
            const Icon = card.icon;
            return (
              <div 
                key={idx} 
                className="p-6 rounded-2xl border border-white/5 bg-[#111115] hover:border-white/10 transition-all duration-300 hover:translate-y-[-2px] flex items-start gap-4"
              >
                <div className="h-10 w-10 rounded-lg bg-zinc-900 border border-white/5 flex items-center justify-center shrink-0">
                  <Icon className="h-5 w-5 text-violet-400" />
                </div>
                <div className="space-y-1">
                  <h3 className="text-base font-bold text-white">{card.title}</h3>
                  <p className="text-xs text-zinc-400 leading-relaxed">{card.desc}</p>
                </div>
              </div>
            );
          })}
        </div>

      </div>
    </section>
  );
}
