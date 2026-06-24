"use client";

import React, { useState } from "react";
import { Inbox, CheckCircle2, ChevronLeft, ChevronRight } from "lucide-react";

interface OrderEmail {
  id: string;
  source: string;
  subject: string;
  received_at: string;
  gmail_message_id: string;
  classification?: string;
}

interface OrderEmailTableProps {
  emails: OrderEmail[];
  loading: boolean;
}

export default function OrderEmailTable({ emails, loading }: OrderEmailTableProps) {
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 8;

  // Sorting: most recent first
  const sortedEmails = [...emails].sort(
    (a, b) => new Date(b.received_at).getTime() - new Date(a.received_at).getTime()
  );

  const totalPages = Math.ceil(sortedEmails.length / itemsPerPage);
  const paginatedEmails = sortedEmails.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  );

  const getSourceBadge = (source: string) => {
    const src = source.toLowerCase();
    if (src === "swiggy") {
      return (
        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-orange-500/10 text-orange-400 border border-orange-500/25 uppercase tracking-wider">
          Swiggy
        </span>
      );
    }
    if (src === "zomato") {
      return (
        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/10 text-red-400 border border-red-500/25 uppercase tracking-wider">
          Zomato
        </span>
      );
    }
    return (
      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-zinc-500/10 text-zinc-400 border border-zinc-500/25 uppercase tracking-wider">
        {source}
      </span>
    );
  };

  const formatDate = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return isoString;
    }
  };

  const getStatusBadge = (classification?: string) => {
    if (!classification) {
      return (
        <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
          <CheckCircle2 className="h-3 w-3 text-emerald-400" />
          <span>Imported</span>
        </span>
      );
    }
    
    switch (classification) {
      case "ORDER_RESTAURANT":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <CheckCircle2 className="h-3 w-3 text-emerald-400" />
            <span>Imported</span>
          </span>
        );
      case "ORDER_GROCERY":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <span>Grocery</span>
          </span>
        );
      case "ORDER_CANCELLED":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
            <span>Cancelled</span>
          </span>
        );
      case "ORDER_PAYMENT_ONLY":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-sky-500/10 text-sky-400 border border-sky-500/20">
            <span>Dining Pay</span>
          </span>
        );
      case "MEMBERSHIP":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-zinc-500/10 text-zinc-400 border border-zinc-500/20">
            <span>Membership</span>
          </span>
        );
      case "PROMOTIONAL":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-zinc-500/10 text-zinc-400 border border-zinc-500/20">
            <span>Promo</span>
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-zinc-500/10 text-zinc-400 border border-zinc-500/20">
            <span>{classification}</span>
          </span>
        );
    }
  };

  if (loading) {
    return (
      <div className="glass-panel p-8 flex flex-col items-center justify-center min-h-[300px] border border-white/10">
        <div className="h-8 w-8 rounded-full border-2 border-violet-500/20 border-t-violet-500 animate-spin" />
        <span className="mt-4 text-xs text-slate-400">Loading order emails...</span>
      </div>
    );
  }

  if (emails.length === 0) {
    return (
      <div className="glass-panel p-8 flex flex-col items-center justify-center text-center min-h-[300px] border border-white/10">
        <div className="h-12 w-12 rounded-full bg-white/5 flex items-center justify-center border border-white/10">
          <Inbox className="h-5 w-5 text-slate-500" />
        </div>
        <h3 className="mt-4 text-sm font-semibold text-white">No order emails discovered</h3>
        <p className="mt-1.5 text-xs text-slate-400 max-w-xs leading-relaxed">
          Use the import button to scan your connected Gmail account and retrieve candidate confirmation emails.
        </p>
      </div>
    );
  }

  return (
    <div className="glass-panel border border-white/10 flex flex-col h-full overflow-hidden">
      <div className="overflow-x-auto flex-1">
        <table className="w-full min-w-[600px] text-left border-collapse">
          <thead>
            <tr className="border-b border-white/5 bg-white/[0.02] text-[10px] uppercase font-bold tracking-wider text-slate-400">
              <th className="py-3 px-4">Source</th>
              <th className="py-3 px-4">Subject</th>
              <th className="py-3 px-4">Date</th>
              <th className="py-3 px-4 text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5 text-xs">
            {paginatedEmails.map((email) => (
              <tr key={email.id} className="hover:bg-white/[0.01] transition-colors">
                <td className="py-3 px-4">{getSourceBadge(email.source)}</td>
                <td className="py-3 px-4 text-slate-200 font-medium truncate max-w-[320px]">
                  {email.subject}
                </td>
                <td className="py-3 px-4 text-slate-400">{formatDate(email.received_at)}</td>
                <td className="py-3 px-4 text-right">
                  {getStatusBadge(email.classification)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between border-t border-white/5 bg-white/[0.01] py-3 px-4">
          <div className="text-[10px] font-bold text-slate-400">
            Showing <span className="text-white">{(currentPage - 1) * itemsPerPage + 1}</span> to{" "}
            <span className="text-white">
              {Math.min(currentPage * itemsPerPage, sortedEmails.length)}
            </span>{" "}
            of <span className="text-white">{sortedEmails.length}</span> emails
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="p-1.5 rounded-lg border border-white/10 hover:bg-white/5 text-slate-400 hover:text-slate-200 disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="p-1.5 rounded-lg border border-white/10 hover:bg-white/5 text-slate-400 hover:text-slate-200 disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
