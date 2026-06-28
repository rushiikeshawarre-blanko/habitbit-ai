"use client";

import React from "react";
import { useSession, signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import { Play } from "lucide-react";

export default function CTASection() {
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
    <section className="py-32 bg-[#09090B] text-white relative border-b border-white/5">
      <div className="max-w-[1280px] mx-auto px-6 text-center relative z-10 space-y-8">
        
        <div className="max-w-2xl mx-auto space-y-4">
          <h2 className="text-4xl sm:text-5xl font-black tracking-tight text-white leading-tight">
            Ready to discover what your food <br className="hidden sm:inline" />
            history says about your health?
          </h2>
          <p className="text-zinc-500 text-sm max-w-sm mx-auto">
            Audit your order tags, prevent lifestyle risks, and access your dietitian AI dashboard in seconds.
          </p>
        </div>

        {/* Buttons */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
          <button
            onClick={handleCTA}
            className="w-full sm:w-auto px-8 py-4 bg-violet-600 hover:bg-violet-500 text-white font-bold rounded-xl shadow-lg hover:shadow-violet-500/20 transition-all duration-300 transform hover:-translate-y-0.5 cursor-pointer"
          >
            {session ? "Access Your Dashboard" : "Get Started Now"}
          </button>
          <button
            onClick={handleWatchDemo}
            className="w-full sm:w-auto flex items-center justify-center gap-2.5 px-8 py-4 bg-white/5 hover:bg-white/10 text-white font-bold rounded-xl border border-white/10 transition-all duration-300 transform hover:-translate-y-0.5 cursor-pointer"
          >
            <Play className="h-4 w-4 fill-current" />
            <span>Watch Demo</span>
          </button>
        </div>

      </div>
    </section>
  );
}
