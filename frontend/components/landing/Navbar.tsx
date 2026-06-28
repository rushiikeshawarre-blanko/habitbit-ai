"use client";

import React, { useState, useEffect } from "react";
import { useSession, signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import { Menu, X } from "lucide-react";

export default function Navbar() {
  const { data: session } = useSession();
  const router = useRouter();
  const [isScrolled, setIsScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeSection, setActiveSection] = useState("home");

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);

      // Section tracking for active highlighting
      const sections = ["home", "problem", "product", "vision"];
      const scrollPosition = window.scrollY + 100;

      for (const section of sections) {
        const el = document.getElementById(section);
        if (el) {
          const top = el.offsetTop;
          const height = el.offsetHeight;
          if (scrollPosition >= top && scrollPosition < top + height) {
            setActiveSection(section);
            break;
          }
        }
      }
    };

    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const handleCTA = () => {
    if (session) {
      router.push("/dashboard");
    } else {
      signIn("google", { callbackUrl: "/dashboard" });
    }
  };

  const scrollToSection = (id: string) => {
    setMobileMenuOpen(false);
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: "smooth" });
    }
  };

  const navItems = [
    { label: "Home", id: "home" },
    { label: "Problem", id: "problem" },
    { label: "Product", id: "product" },
    { label: "Vision", id: "vision" }
  ];

  return (
    <nav
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        isScrolled
          ? "bg-zinc-950/85 border-b border-white/5 backdrop-blur-md py-4"
          : "bg-transparent py-6"
      }`}
    >
      <div className="max-w-[1280px] mx-auto px-6 flex items-center justify-between">
        {/* Brand Logo */}
        <div 
          onClick={() => scrollToSection("home")}
          className="flex items-center gap-3 cursor-pointer select-none group"
        >
          <div className="h-9 w-9 rounded-lg bg-violet-600 flex items-center justify-center font-bold text-xl text-white shadow-[0_0_15px_rgba(139,92,246,0.3)] transition-transform duration-300 group-hover:scale-105">
            HB
          </div>
          <div>
            <span className="font-bold text-lg tracking-tight text-white">
              Habit<span className="text-violet-400">Bite</span>
            </span>
            <span className="ml-2 px-1.5 py-0.5 rounded text-[9px] font-bold bg-violet-500/10 text-violet-300 border border-violet-500/20 tracking-wider">
              PITCH
            </span>
          </div>
        </div>

        {/* Desktop Menu */}
        <div className="hidden md:flex items-center gap-8">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => scrollToSection(item.id)}
              className={`text-sm font-medium transition-colors hover:text-white cursor-pointer ${
                activeSection === item.id ? "text-violet-400" : "text-zinc-400"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {/* Desktop CTA */}
        <div className="hidden md:block">
          <button
            onClick={handleCTA}
            className="px-5 py-2.5 bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold rounded-xl shadow-md transition-all duration-300 hover:shadow-violet-500/10 cursor-pointer"
          >
            {session ? "Access Dashboard" : "Get Started"}
          </button>
        </div>

        {/* Mobile menu trigger */}
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="md:hidden text-zinc-400 hover:text-white p-1"
          aria-label="Toggle menu"
        >
          {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden absolute top-full left-0 right-0 bg-zinc-950 border-b border-white/5 py-6 px-6 flex flex-col gap-5 animate-in fade-in slide-in-from-top-4 duration-200">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => scrollToSection(item.id)}
              className={`text-left text-base font-semibold py-1 transition-colors ${
                activeSection === item.id ? "text-violet-400" : "text-zinc-400"
              }`}
            >
              {item.label}
            </button>
          ))}
          <button
            onClick={handleCTA}
            className="w-full mt-2 py-3 bg-violet-600 hover:bg-violet-500 text-white text-center font-bold rounded-xl shadow-md transition-colors"
          >
            {session ? "Access Dashboard" : "Get Started"}
          </button>
        </div>
      )}
    </nav>
  );
}
