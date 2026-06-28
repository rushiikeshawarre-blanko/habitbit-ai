"use client";

import React from "react";
import { ArrowRight, Inbox, Eye, HeartPulse, Sparkles } from "lucide-react";

export default function WhyNowSection() {
  const steps = [
    { label: "Millions of Food Orders", icon: Inbox, desc: "Delivered daily to urban hubs" },
    { label: "Millions of Hidden Signals", icon: Eye, desc: "Rich behavioural intake traces" },
    { label: "Zero Dietary Awareness", icon: HeartPulse, desc: "Ignored preventive insights" },
    { label: "HabitBite Changes That", icon: Sparkles, desc: "Actionable wellness mapping" }
  ];

  return (
    <section className="py-28 bg-[#0b0b0e] text-white border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-16 items-center">
          
          {/* Left Text Block */}
          <div className="lg:col-span-5 space-y-6 text-left">
            <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
              THE OPPORTUNITY
            </span>
            <h2 className="text-4xl sm:text-5xl font-black tracking-tight leading-tight text-white">
              Food delivery has <br />become a lifestyle.
            </h2>
            <div className="space-y-4 text-zinc-400 text-base leading-relaxed">
              <p>
                Young professionals increasingly rely on food delivery platforms as their primary source of daily meals.
              </p>
              <p>
                Every order creates valuable behavioral health data. Today, that information is ignored.
              </p>
              <p className="font-bold text-violet-400">
                HabitBite unlocks it.
              </p>
            </div>
          </div>

          {/* Right Visual Flow Column */}
          <div className="lg:col-span-7 space-y-4">
            <div className="flex flex-col gap-4">
              {steps.map((step, idx) => {
                const Icon = step.icon;
                return (
                  <div 
                    key={idx} 
                    className="flex items-center justify-between p-4 rounded-xl border border-white/5 bg-[#111115] transition-all duration-300 hover:border-white/10"
                  >
                    <div className="flex items-center gap-4">
                      <div className="h-10 w-10 rounded-lg bg-zinc-900 border border-white/5 flex items-center justify-center">
                        <Icon className="h-5 w-5 text-violet-400" />
                      </div>
                      <div className="text-left">
                        <h4 className="text-sm font-bold text-white">{step.label}</h4>
                        <p className="text-[11px] text-zinc-500 mt-0.5">{step.desc}</p>
                      </div>
                    </div>
                    {idx < steps.length - 1 && (
                      <ArrowRight className="h-4 w-4 text-zinc-700 hidden sm:block mr-2" />
                    )}
                  </div>
                );
              })}
            </div>
          </div>

        </div>
      </div>
    </section>
  );
}
