"use client";

import { useSession } from "next-auth/react";
import { useState, useRef, useEffect } from "react";
import SignOutButton from "./sign-out-button";

export default function UserProfile() {
  const { data: session } = useSession();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const user = session?.user;
  const fallbackUrl = user 
    ? `https://api.dicebear.com/7.x/initials/svg?seed=${encodeURIComponent(user.name || "User")}` 
    : "";
  const [imgSrc, setImgSrc] = useState(user?.image || fallbackUrl || "");

  // Sync image source unconditionally
  useEffect(() => {
    if (user) {
      setImgSrc(user.image || fallbackUrl);
    }
  }, [user, fallbackUrl]);

  // Close dropdown on clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  if (!session?.user || !user) return null;

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 p-1.5 rounded-xl border border-white/5 bg-white/5 hover:bg-white/10 transition-all cursor-pointer focus:outline-none"
      >
        <img
          src={imgSrc}
          onError={() => setImgSrc(fallbackUrl)}
          alt={user.name || "User profile"}
          className="w-8 h-8 rounded-lg object-cover border border-white/10"
        />
        <span className="hidden sm:inline text-sm font-medium text-slate-300 pr-1">
          {user.name?.split(" ")[0]}
        </span>
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-56 rounded-xl border border-white/10 bg-[#111118]/95 backdrop-blur-xl shadow-2xl p-2 z-50 animate-in fade-in slide-in-from-top-2 duration-200">
          <div className="px-3 py-2 border-b border-white/5 mb-1.5">
            <p className="text-sm font-semibold text-white truncate">{user.name}</p>
            <p className="text-xs text-slate-400 truncate">{user.email}</p>
          </div>
          <SignOutButton />
        </div>
      )}
    </div>
  );
}
