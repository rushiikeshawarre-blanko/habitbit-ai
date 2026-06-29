"use client";

import React, { useState } from "react";
import { useSession } from "next-auth/react";
import { MailCheck, RefreshCw, CheckCircle2, AlertCircle } from "lucide-react";
import { API_BASE } from "@/app/config";

interface OrderEmailImportCardProps {
  onImportComplete: () => void;
}

export default function OrderEmailImportCard({ onImportComplete }: OrderEmailImportCardProps) {
  const { data: session } = useSession();
  const [loading, setLoading] = useState(false);
  const [statusText, setStatusText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [started, setStarted] = useState(false);

  const handleImport = async () => {
    if (!session?.user?.email) return;
    setLoading(true);
    setError(null);
    setStarted(false);
    setStatusText("Initiating background ingestion...");

    try {
      // Discover and process emails in the background
      const response = await fetch(`${API_BASE}/api/gmail/import-orders`, {
        method: "POST",
        headers: {
          "X-User-Email": session.user.email,
        },
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Failed to start background ingestion");
      }

      const data = await response.json();
      
      if (data.status === "started") {
        setStarted(true);
      }
      
      // Let the parent component know that import was triggered, which triggers orders refresh
      onImportComplete();
    } catch (err: any) {
      console.error("Import error:", err);
      setError(err.message || "An unexpected error occurred during email import.");
    } finally {
      setLoading(false);
      setStatusText("");
    }
  };

  return (
    <div className="glass-panel p-6 border border-white/10 shadow-[0_0_20px_rgba(139,92,246,0.05)] flex flex-col justify-between gap-4 h-full">
      <div className="space-y-2 text-left">
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-lg bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
            <MailCheck className="h-4.5 w-4.5 text-violet-400" />
          </div>
          <h3 className="font-bold text-base text-white">Order Email Discovery</h3>
        </div>
        <p className="text-xs text-slate-300">
          Scan your Gmail inbox for delivery confirmations from Swiggy and Zomato. We only index order metadata.
        </p>
      </div>

      <div className="space-y-3">
        {error && (
          <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {started && (
          <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/15 text-xs text-left space-y-2">
            <div className="flex items-center gap-2 text-emerald-400 font-semibold">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              <span>Import Initiated Successfully!</span>
            </div>
            <p className="text-slate-400 pl-6 leading-relaxed">
              We've started scanning your inbox, parsing order details, and running AI food classifications in the background. Your dashboard will automatically update with metrics as analysis progresses.
            </p>
          </div>
        )}

        <button
          onClick={handleImport}
          disabled={loading || !session?.user?.email}
          className="w-full flex items-center justify-center gap-2 text-xs font-semibold py-2.5 px-4 rounded-xl bg-violet-600 hover:bg-violet-700 disabled:bg-white/5 disabled:text-slate-500 disabled:cursor-not-allowed text-white transition-all shadow-[0_0_15px_rgba(139,92,246,0.3)] hover:shadow-[0_0_20px_rgba(139,92,246,0.5)] focus:outline-none cursor-pointer"
        >
          {loading ? (
            <>
              <RefreshCw className="h-4 w-4 animate-spin text-white" />
              <span>{statusText || "Importing..."}</span>
            </>
          ) : (
            <>
              <span>Import Order Emails</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
}

