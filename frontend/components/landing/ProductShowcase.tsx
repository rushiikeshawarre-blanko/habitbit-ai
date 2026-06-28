"use client";

import React from "react";
import { CheckCircle, BarChart3, TrendingUp, DollarSign, Activity, Award } from "lucide-react";

export default function ProductShowcase() {
  const chips = [
    "Health Score",
    "Dietary Insights",
    "Behaviour Trends",
    "Explainable AI",
    "Spending Analytics"
  ];

  return (
    <section id="product" className="py-28 bg-[#0b0b0e] text-white border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6 text-center space-y-16">
        
        {/* Title */}
        <div className="max-w-2xl mx-auto space-y-4">
          <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
            PRODUCT SHOWCASE
          </span>
          <h2 className="text-4xl sm:text-5xl font-black tracking-tight text-white">
            The actual HabitBite experience.
          </h2>
          <p className="text-zinc-400 text-base max-w-lg mx-auto">
            Take a look at how HabitBite resolves and maps your dietary profiles inside the dashboard.
          </p>
        </div>

        {/* Dashboard Replica Mockup */}
        <div className="w-full max-w-5xl mx-auto p-1.5 rounded-2xl border border-white/5 bg-[#111115]/50 backdrop-blur-3xl shadow-2xl relative overflow-hidden group">
          <div className="absolute inset-0 bg-gradient-to-tr from-violet-600/5 to-emerald-500/5 opacity-50 pointer-events-none" />
          
          <div className="rounded-xl border border-white/10 overflow-hidden bg-[#111115] p-6 lg:p-8">
            
            {/* Dashboard Mock Header */}
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center pb-6 border-b border-white/5 mb-8 gap-4">
              <div className="text-left">
                <span className="text-[9px] font-bold text-zinc-500 uppercase tracking-widest">HABITBITE SYSTEM STATUS</span>
                <h3 className="text-xl font-bold text-white mt-0.5">Dietary Audit Dashboard</h3>
              </div>
              <div className="flex items-center gap-3">
                <span className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-violet-500/10 text-violet-300 border border-violet-500/15">
                  v2.0 Active
                </span>
              </div>
            </div>

            {/* Mock Dashboard Layout Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
              
              {/* Left Column: KPI Cards & Spending charts (5 cols) */}
              <div className="lg:col-span-5 space-y-6 text-left">
                
                {/* Score Indicators Row */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl border border-white/5 bg-zinc-950">
                    <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider">Health Score</span>
                    <div className="flex items-baseline gap-1 mt-1">
                      <span className="text-3xl font-black text-emerald-400">79</span>
                      <span className="text-xs text-zinc-500">/100</span>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl border border-white/5 bg-zinc-950">
                    <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider">Protein Index</span>
                    <div className="flex items-baseline gap-1 mt-1">
                      <span className="text-3xl font-black text-violet-400">64</span>
                      <span className="text-xs text-zinc-500">/100</span>
                    </div>
                  </div>
                </div>

                {/* Financial Summary */}
                <div className="p-5 rounded-xl border border-white/5 bg-zinc-950 space-y-4">
                  <div className="flex justify-between items-center">
                    <div>
                      <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider">Total Spending</span>
                      <h4 className="text-2xl font-black text-white mt-1">₹18,450.00</h4>
                    </div>
                    <div className="h-9 w-9 rounded-lg bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
                      <DollarSign className="h-4.5 w-4.5 text-violet-400" />
                    </div>
                  </div>

                  {/* Tiny monthly bar charts */}
                  <div className="space-y-2 pt-2 border-t border-white/5">
                    <div className="flex items-center justify-between text-[10px] font-semibold text-zinc-400">
                      <span>May 2026</span>
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-32 rounded bg-zinc-900 overflow-hidden">
                          <div className="h-full bg-violet-500 rounded" style={{ width: '85%' }} />
                        </div>
                        <span>₹4,450</span>
                      </div>
                    </div>
                    <div className="flex items-center justify-between text-[10px] font-semibold text-zinc-400">
                      <span>Apr 2026</span>
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-32 rounded bg-zinc-900 overflow-hidden">
                          <div className="h-full bg-violet-500 rounded" style={{ width: '65%' }} />
                        </div>
                        <span>₹2,900</span>
                      </div>
                    </div>
                  </div>
                </div>

              </div>

              {/* Right Column: Recent classified items table (7 cols) */}
              <div className="lg:col-span-7 space-y-4 text-left">
                <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider block mb-2">
                  RECENTLY CLASSIFIED ITEMS
                </span>

                <div className="rounded-xl border border-white/5 bg-zinc-950 overflow-hidden">
                  <div className="divide-y divide-white/5">
                    
                    <div className="p-4 flex items-center justify-between hover:bg-white/[0.01] transition-colors">
                      <div className="space-y-1">
                        <h4 className="text-sm font-bold text-white">Tandoori Chicken Biryani</h4>
                        <div className="flex items-center gap-2 text-[10px] text-zinc-500 font-semibold">
                          <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-white/5">Poultry</span>
                          <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-white/5">High Protein</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs font-bold text-zinc-400">Score</span>
                        <span className="h-8 w-8 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-bold text-xs flex items-center justify-center">
                          79
                        </span>
                      </div>
                    </div>

                    <div className="p-4 flex items-center justify-between hover:bg-white/[0.01] transition-colors">
                      <div className="space-y-1">
                        <h4 className="text-sm font-bold text-white">Alphonso Mango Ice Cream</h4>
                        <div className="flex items-center gap-2 text-[10px] text-zinc-500 font-semibold">
                          <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-white/5">Ice Cream</span>
                          <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-white/5">Dairy</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs font-bold text-zinc-400">Score</span>
                        <span className="h-8 w-8 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold text-xs flex items-center justify-center">
                          56
                        </span>
                      </div>
                    </div>

                    <div className="p-4 flex items-center justify-between hover:bg-white/[0.01] transition-colors">
                      <div className="space-y-1">
                        <h4 className="text-sm font-bold text-white">Veg Schezwan Fried Rice</h4>
                        <div className="flex items-center gap-2 text-[10px] text-zinc-500 font-semibold">
                          <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-white/5">Rice Dishes</span>
                          <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-white/5">Vegetarian</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs font-bold text-zinc-400">Score</span>
                        <span className="h-8 w-8 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold text-xs flex items-center justify-center">
                          54
                        </span>
                      </div>
                    </div>

                  </div>
                </div>
              </div>

            </div>

          </div>
        </div>

        {/* Dynamic Showcase Chips */}
        <div className="flex flex-wrap justify-center gap-3 pt-4">
          {chips.map((chip, idx) => (
            <span 
              key={idx} 
              className="px-3.5 py-1.5 rounded-full text-xs font-semibold bg-white/5 text-zinc-300 border border-white/10 hover:border-white/20 hover:text-white transition-colors"
            >
              {chip}
            </span>
          ))}
        </div>

      </div>
    </section>
  );
}
