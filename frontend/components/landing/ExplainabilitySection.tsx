"use client";

import React from "react";
import { CheckCircle2, ShieldCheck, HelpCircle, Activity } from "lucide-react";

export default function ExplainabilitySection() {
  const metadata = [
    { label: "Health Score", value: "66", isScore: true },
    { label: "Food Group", value: "Poultry" },
    { label: "Protein Level", value: "High" },
    { label: "Processing Level", value: "Minimal" },
    { label: "Dietary Tags", value: "['High Protein', 'Low Carb']" },
    { label: "Knowledge Source", value: "Keyword" },
    { label: "Confidence Level", value: "0.75" }
  ];

  return (
    <section className="py-28 bg-[#09090B] text-white border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-16 items-center">
          
          {/* Left Text Block */}
          <div className="lg:col-span-6 space-y-6 text-left">
            <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
              AI EXPLAINABILITY
            </span>
            <h2 className="text-4xl sm:text-5xl font-black tracking-tight leading-none text-white">
              No black-box AI. <br />
              <span className="text-zinc-500">Every score is explainable.</span>
            </h2>
            <p className="text-zinc-400 text-base leading-relaxed">
              HabitBite operates under dietitian-defined rule constraints. We resolve exactly which rules were matched, which ingredients were detected, and how the final category score was calculated.
            </p>
            <div className="space-y-3 pt-2">
              <div className="flex items-start gap-3 text-sm text-zinc-300">
                <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
                <span>Deterministic rules score attributes.</span>
              </div>
              <div className="flex items-start gap-3 text-sm text-zinc-300">
                <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
                <span>Full traceability for matching patterns and aliases.</span>
              </div>
            </div>
          </div>

          {/* Right Example Card Column */}
          <div className="lg:col-span-6 flex justify-center">
            {/* Example Card */}
            <div className="w-full max-w-md rounded-2xl border border-white/5 bg-[#111115] p-6 shadow-2xl hover:border-white/10 transition-all duration-300">
              <div className="flex justify-between items-center pb-4 border-b border-white/5 mb-6">
                <div>
                  <span className="text-[9px] font-bold text-zinc-500 uppercase tracking-wider block">TEST RESOLUTION DATA</span>
                  <h4 className="text-base font-bold text-white mt-0.5">Chicken Shawarma</h4>
                </div>
                <span className="h-8 w-8 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold text-xs flex items-center justify-center">
                  66
                </span>
              </div>

              {/* Attributes Checklist */}
              <div className="space-y-3">
                {metadata.map((item, idx) => (
                  <div 
                    key={idx} 
                    className="flex justify-between items-center py-2 border-b border-white/[0.02]"
                  >
                    <span className="text-xs font-semibold text-zinc-400">{item.label}</span>
                    <span className={`text-xs font-bold ${item.isScore ? "text-amber-400" : "text-white"}`}>
                      {item.value}
                    </span>
                  </div>
                ))}
              </div>

              <div className="mt-6 p-3 rounded-xl bg-violet-500/5 border border-violet-500/15 flex items-start gap-3">
                <ShieldCheck className="h-4.5 w-4.5 text-violet-400 shrink-0 mt-0.5" />
                <p className="text-[10px] text-left text-zinc-400 leading-relaxed">
                  Verified by the HabitBite Knowledge Resolver. Source rules are loaded dynamically from strict configuration maps.
                </p>
              </div>

            </div>
          </div>

        </div>
      </div>
    </section>
  );
}
