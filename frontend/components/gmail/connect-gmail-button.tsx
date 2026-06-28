"use client";

import React, { useState } from "react";
import { Mail, CheckCircle, RefreshCw, LogOut } from "lucide-react";
import { useSession } from "next-auth/react";
import { API_BASE } from "@/app/config";

interface ConnectGmailButtonProps {
  isConnected: boolean;
  isChecking: boolean;
  onStatusChange: (status: boolean) => void;
}

export default function ConnectGmailButton({
  isConnected,
  isChecking,
  onStatusChange,
}: ConnectGmailButtonProps) {
  const { data: session } = useSession();
  const [actionLoading, setActionLoading] = useState(false);

  const handleConnect = async () => {
    if (!session?.user?.email) return;
    setActionLoading(true);
    try {
      const response = await fetch(`${API_BASE}/api/gmail/auth-url`, {
        headers: {
          "X-User-Email": session.user.email,
        },
      });
      if (!response.ok) throw new Error("Failed to generate Google auth URL");
      const data = await response.json();
      if (data.url) {
        window.location.href = data.url;
      }
    } catch (error) {
      console.error("Connect Gmail error:", error);
      setActionLoading(false);
    }
  };

  const handleDisconnect = async () => {
    if (!session?.user?.email) return;
    setActionLoading(true);
    try {
      const response = await fetch(`${API_BASE}/api/gmail/disconnect`, {
        method: "POST",
        headers: {
          "X-User-Email": session.user.email,
        },
      });
      if (response.ok) {
        onStatusChange(false);
      }
    } catch (error) {
      console.error("Disconnect Gmail error:", error);
    } finally {
      setActionLoading(false);
    }
  };

  if (isChecking || actionLoading) {
    return (
      <button
        disabled
        className="flex items-center gap-2 text-xs font-semibold py-2 px-4 rounded-xl bg-white/5 border border-white/10 text-slate-400 cursor-not-allowed"
      >
        <RefreshCw className="h-4 w-4 animate-spin text-violet-400" />
        <span>Syncing...</span>
      </button>
    );
  }

  if (isConnected) {
    return (
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-semibold shadow-[0_0_15px_rgba(16,185,129,0.1)]">
          <CheckCircle className="h-4 w-4 shrink-0 text-emerald-400" />
          <span>Gmail Connected</span>
        </div>
        <button
          onClick={handleDisconnect}
          className="flex items-center gap-1.5 text-xs font-semibold py-1.5 px-3 rounded-lg border border-rose-500/20 text-rose-400 hover:bg-rose-500/10 hover:border-rose-500/35 transition-all cursor-pointer focus:outline-none"
        >
          <LogOut className="h-3.5 w-3.5 shrink-0" />
          <span>Disconnect</span>
        </button>
      </div>
    );
  }

  return (
    <button
      onClick={handleConnect}
      className="flex items-center gap-2 text-xs font-semibold py-2 px-4 rounded-xl bg-violet-600 hover:bg-violet-700 text-white transition-all shadow-[0_0_15px_rgba(139,92,246,0.3)] hover:shadow-[0_0_20px_rgba(139,92,246,0.5)] cursor-pointer focus:outline-none"
    >
      <Mail className="h-4 w-4 shrink-0" />
      <span>Connect Gmail</span>
    </button>
  );
}
