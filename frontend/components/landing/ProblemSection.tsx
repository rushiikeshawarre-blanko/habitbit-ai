"use client";

import React from "react";
import { ArrowRight, Utensils, MailOpen, Activity, AlertCircle } from "lucide-react";

export default function ProblemSection() {
  const steps = [
    { label: "Food Delivery", icon: Utensils, desc: "Swiggy & Zomato orders" },
    { label: "Order History", icon: MailOpen, desc: "Invoices in Gmail inbox" },
    { label: "Hidden Patterns", icon: Activity, desc: "Ignored wellness habits" },
    { label: "Lifestyle Risks", icon: AlertCircle, desc: "Preventable health impact" }
  ];

  return (
    <section id="problem" className="py-28 bg-[#09090B] text-white border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6 text-center space-y-16">
        
        {/* Headline */}
        <div className="max-w-3xl mx-auto space-y-4">
          <span className="text-[10px] font-bold text-violet-400 uppercase tracking-widest block">
            THE DELIVERY GAP
          </span>
          <h2 className="text-4xl sm:text-5xl font-black tracking-tight leading-tight text-white">
            Millions of people order food every week. <br />
            <span className="text-zinc-500">Almost nobody understands what those meals reveal about their health.</span>
          </h2>
        </div>

        {/* Visual Pipeline Flow */}
        <div className="max-w-4xl mx-auto pt-8">
          <div className="grid grid-cols-1 md:grid-cols-7 items-center gap-6 md:gap-2">
            {steps.map((step, idx) => {
              const Icon = step.icon;
              return (
                <React.Fragment key={idx}>
                  {/* Step Card */}
                  <div className="md:col-span-1 flex flex-col items-center p-6 rounded-2xl border border-white/5 bg-[#111115] hover:border-white/10 hover:translate-y-[-2px] transition-all duration-300">
                    <div className="h-12 w-12 rounded-xl bg-zinc-900 border border-white/5 flex items-center justify-center mb-4">
                      <Icon className={`h-5 w-5 ${idx === 3 ? "text-rose-400" : "text-violet-400"}`} />
                    </div>
                    <span className="text-sm font-bold text-white text-center whitespace-nowrap">{step.label}</span>
                    <span className="text-[10px] text-zinc-500 mt-1 text-center leading-normal">{step.desc}</span>
                  </div>

                  {/* Connecting Arrow */}
                  {idx < steps.length - 1 && (
                    <div className="md:col-span-1 flex justify-center items-center text-zinc-600">
                      <ArrowRight className="h-5 w-5 transform rotate-90 md:rotate-0" />
                    </div>
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </div>

      </div>
    </section>
  );
}
