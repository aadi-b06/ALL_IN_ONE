"use client";

import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { useCallback, useTransition } from "react";

const TYPES = [
  { value: "all", label: "All Types" },
  { value: "internship", label: "Internships" },
  { value: "hackathon", label: "Hackathons" },
  { value: "competition", label: "Competitions" },
];

export default function FilterBar({ sources }: { sources: string[] }) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const [isPending, startTransition] = useTransition();

  const currentType = searchParams.get("type") ?? "all";
  const currentSource = searchParams.get("source") ?? "all";

  const updateParam = useCallback(
    (key: string, value: string) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value === "all" || value === "") {
        params.delete(key);
      } else {
        params.set(key, value);
      }
      // Reset to page 1 on filter change
      startTransition(() => {
        router.push(`${pathname}?${params.toString()}`);
      });
    },
    [searchParams, router, pathname]
  );

  return (
    <div className={`flex flex-wrap gap-3 transition-opacity duration-200 ${isPending ? "opacity-60" : "opacity-100"}`}>
      {/* Type filter */}
      <div className="relative">
        <select
          id="filter-type"
          value={currentType}
          onChange={(e) => updateParam("type", e.target.value)}
          className="appearance-none rounded-xl border border-white/15 bg-white/8 px-4 py-2.5 pr-9 text-sm text-slate-200 backdrop-blur-sm transition-all focus:border-sky-500/60 focus:outline-none focus:ring-1 focus:ring-sky-500/30 hover:border-white/25 cursor-pointer"
        >
          {TYPES.map((t) => (
            <option key={t.value} value={t.value} className="bg-slate-900">
              {t.label}
            </option>
          ))}
        </select>
        <ChevronDown />
      </div>

      {/* Source filter */}
      <div className="relative">
        <select
          id="filter-source"
          value={currentSource}
          onChange={(e) => updateParam("source", e.target.value)}
          className="appearance-none rounded-xl border border-white/15 bg-white/8 px-4 py-2.5 pr-9 text-sm text-slate-200 backdrop-blur-sm transition-all focus:border-sky-500/60 focus:outline-none focus:ring-1 focus:ring-sky-500/30 hover:border-white/25 cursor-pointer"
        >
          <option value="all" className="bg-slate-900">
            All Sources
          </option>
          {sources.map((s) => (
            <option key={s} value={s} className="bg-slate-900 capitalize">
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </option>
          ))}
        </select>
        <ChevronDown />
      </div>

      {/* Clear filters */}
      {(currentType !== "all" || currentSource !== "all") && (
        <button
          id="clear-filters"
          onClick={() => {
            const params = new URLSearchParams(searchParams.toString());
            params.delete("type");
            params.delete("source");
            startTransition(() => router.push(`${pathname}?${params.toString()}`));
          }}
          className="flex items-center gap-1.5 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-2.5 text-sm text-red-400 transition-all hover:bg-red-500/20 hover:border-red-500/40"
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18 18 6M6 6l12 12" />
          </svg>
          Clear
        </button>
      )}
    </div>
  );
}

function ChevronDown() {
  return (
    <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="m19.5 8.25-7.5 7.5-7.5-7.5" />
      </svg>
    </span>
  );
}
