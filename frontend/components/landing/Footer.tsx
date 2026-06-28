"use client";

import React from "react";

export default function Footer() {
  return (
    <footer className="bg-[#09090B] text-zinc-600 py-12 border-t border-white/5 select-none">
      <div className="max-w-[1280px] mx-auto px-6 flex flex-col md:flex-row justify-between items-center gap-6">
        
        {/* Brand */}
        <div className="text-center md:text-left space-y-1">
          <div className="flex items-center justify-center md:justify-start gap-2">
            <div className="h-5 w-5 rounded bg-zinc-800 flex items-center justify-center font-bold text-xs text-white">
              H
            </div>
            <span className="font-bold text-sm text-zinc-300">HabitBite</span>
          </div>
          <p className="text-xs text-zinc-500 max-w-sm mt-1 leading-normal">
            AI-powered preventive health intelligence from food ordering behaviour.
          </p>
        </div>

        {/* Links */}
        <div className="flex gap-6 text-xs text-zinc-400 font-semibold">
          <a href="#" className="hover:text-white transition-colors">Privacy Policy</a>
          <a href="#" className="hover:text-white transition-colors">Contact Support</a>
          <a href="https://github.com" target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">GitHub</a>
        </div>

      </div>
    </footer>
  );
}
