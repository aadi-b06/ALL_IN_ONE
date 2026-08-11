"use client";

import { Opportunity } from "@/lib/supabase";

function deadlineStatus(deadline: string | null): "past" | "soon" | "ok" | "none" {
  if (!deadline) return "none";
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const d = new Date(deadline);
  const diff = Math.ceil((d.getTime() - today.getTime()) / (1000 * 60 * 60 * 24));
  if (diff < 0) return "past";
  if (diff <= 7) return "soon";
  return "ok";
}

function formatDeadline(deadline: string): string {
  const d = new Date(deadline);
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

const TYPE_COLORS: Record<string, string> = {
  internship: "bg-blue-500/20 text-blue-300 border-blue-500/30",
  hackathon: "bg-purple-500/20 text-purple-300 border-purple-500/30",
  competition: "bg-amber-500/20 text-amber-300 border-amber-500/30",
};

const SOURCE_COLORS: Record<string, string> = {
  internshala: "bg-emerald-500/15 text-emerald-300",
  unstop: "bg-orange-500/15 text-orange-300",
  devfolio: "bg-indigo-500/15 text-indigo-300",
};

export default function OpportunityCard({ opp }: { opp: Opportunity }) {
  const status = deadlineStatus(opp.deadline);
  const typeClass = TYPE_COLORS[opp.type] ?? "bg-slate-500/20 text-slate-300 border-slate-500/30";
  const sourceClass = SOURCE_COLORS[opp.source] ?? "bg-slate-500/15 text-slate-300";

  return (
    <article className="group relative flex flex-col gap-4 rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-sm transition-all duration-300 hover:border-white/20 hover:bg-white/8 hover:shadow-lg hover:shadow-black/30 hover:-translate-y-0.5">
      {/* Top row: type badge + source badge */}
      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ${typeClass}`}>
          {opp.type}
        </span>
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${sourceClass}`}>
          {opp.source}
        </span>
      </div>

      {/* Title */}
      <h2 className="line-clamp-2 text-base font-semibold leading-snug text-white group-hover:text-sky-300 transition-colors">
        {opp.title}
      </h2>

      {/* Company + Location */}
      <div className="flex flex-col gap-1 text-sm text-slate-400">
        {opp.company && (
          <span className="flex items-center gap-1.5">
            <svg className="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 21h16.5M4.5 3h15M5.25 3v18m13.5-18v18M9 6.75h1.5m-1.5 3h1.5m-1.5 3h1.5m3-6H15m-1.5 3H15m-1.5 3H15M9 21v-3.375c0-.621.504-1.125 1.125-1.125h3.75c.621 0 1.125.504 1.125 1.125V21" />
            </svg>
            {opp.company}
          </span>
        )}
        {opp.location && (
          <span className="flex items-center gap-1.5">
            <svg className="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 10.5a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 10.5c0 7.142-7.5 11.25-7.5 11.25S4.5 17.642 4.5 10.5a7.5 7.5 0 1 1 15 0Z" />
            </svg>
            {opp.location}
          </span>
        )}
      </div>

      {/* Stipend */}
      {opp.stipend && (
        <div className="text-sm font-medium text-emerald-400">
          {opp.stipend}
        </div>
      )}

      {/* Tags */}
      {opp.tags && opp.tags.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {opp.tags.slice(0, 4).map((tag) => (
            <span key={tag} className="rounded-md bg-white/5 px-2 py-0.5 text-xs text-slate-400 border border-white/8">
              {tag}
            </span>
          ))}
          {opp.tags.length > 4 && (
            <span className="rounded-md bg-white/5 px-2 py-0.5 text-xs text-slate-500 border border-white/8">
              +{opp.tags.length - 4}
            </span>
          )}
        </div>
      )}

      {/* Footer: deadline + apply button */}
      <div className="mt-auto flex items-center justify-between pt-2 border-t border-white/8">
        <DeadlineChip deadline={opp.deadline} status={status} />
        <a
          href={opp.link}
          target="_blank"
          rel="noopener noreferrer"
          id={`apply-${opp.id}`}
          className="flex items-center gap-1.5 rounded-lg bg-sky-500 px-3.5 py-1.5 text-xs font-semibold text-white transition-all hover:bg-sky-400 hover:shadow-md hover:shadow-sky-500/30 active:scale-95"
        >
          Apply
          <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="m4.5 19.5 15-15m0 0H8.25m11.25 0v11.25" />
          </svg>
        </a>
      </div>
    </article>
  );
}

function DeadlineChip({ deadline, status }: { deadline: string | null; status: string }) {
  if (!deadline || status === "none") {
    return <span className="text-xs text-slate-600">No deadline</span>;
  }

  const chipClass =
    status === "past"
      ? "text-red-400 bg-red-500/10 border-red-500/20"
      : status === "soon"
      ? "text-amber-400 bg-amber-500/10 border-amber-500/20 animate-pulse"
      : "text-slate-400 bg-white/5 border-white/10";

  const label = status === "past" ? "Expired" : status === "soon" ? "Closing soon" : "Deadline";

  return (
    <span className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium ${chipClass}`}>
      <svg className="w-3 h-3 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 0 1 2.25-2.25h13.5A2.25 2.25 0 0 1 21 7.5v11.25m-18 0A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75m-18 0v-7.5A2.25 2.25 0 0 1 5.25 9h13.5A2.25 2.25 0 0 1 21 11.25v7.5" />
      </svg>
      {label}: {formatDeadline(deadline)}
    </span>
  );
}
