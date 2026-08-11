import type { Metadata } from "next";
import { Suspense } from "react";
import { getOpportunities, getSources } from "@/lib/supabase";
import OpportunityCard from "@/components/OpportunityCard";
import FilterBar from "@/components/FilterBar";
import SearchInput from "@/components/SearchInput";

export const metadata: Metadata = {
  title: "OpportUnit — Internships, Hackathons & Competitions",
  description:
    "Discover the latest internships, hackathons, and competitions aggregated from Internshala, Unstop, Devfolio and more — updated daily.",
  keywords: ["internships", "hackathons", "competitions", "Pune", "students", "opportunities"],
};

// Revalidate every hour so the page stays fresh without needing a redeploy
export const revalidate = 3600;

interface PageProps {
  searchParams: Promise<{ type?: string; source?: string; q?: string }>;
}

export default async function HomePage({ searchParams }: PageProps) {
  const params = await searchParams;
  const [opportunities, sources] = await Promise.all([
    getOpportunities(params),
    getSources(),
  ]);

  const total = opportunities.length;
  const activeFilters =
    (params.type && params.type !== "all" ? 1 : 0) +
    (params.source && params.source !== "all" ? 1 : 0) +
    (params.q ? 1 : 0);

  return (
    <main className="min-h-screen bg-[#080c14]">
      {/* Ambient background blobs */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden" aria-hidden="true">
        <div className="absolute -top-40 -left-40 h-[500px] w-[500px] rounded-full bg-sky-600/10 blur-[120px]" />
        <div className="absolute top-1/3 -right-40 h-[400px] w-[400px] rounded-full bg-purple-600/8 blur-[100px]" />
        <div className="absolute bottom-0 left-1/3 h-[350px] w-[350px] rounded-full bg-indigo-600/8 blur-[100px]" />
      </div>

      <div className="relative mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        {/* Header */}
        <header className="mb-12 text-center">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-sky-500/20 bg-sky-500/10 px-4 py-1.5 text-xs font-medium text-sky-400 backdrop-blur-sm">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-sky-400 opacity-75" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-sky-500" />
            </span>
            Updated daily via GitHub Actions
          </div>

          <h1 className="bg-gradient-to-br from-white via-slate-200 to-slate-400 bg-clip-text text-4xl font-extrabold tracking-tight text-transparent sm:text-5xl lg:text-6xl">
            OpportUnit
          </h1>
          <p className="mt-3 text-base text-slate-400 sm:text-lg">
            Internships · Hackathons · Competitions — all in one place
          </p>
        </header>

        {/* Search + Filters */}
        <div className="mb-8 flex flex-col gap-4 rounded-2xl border border-white/10 bg-white/4 p-4 backdrop-blur-md sm:flex-row sm:items-center sm:flex-wrap">
          <Suspense fallback={<div className="h-10 w-full max-w-md animate-pulse rounded-xl bg-white/5" />}>
            <SearchInput />
          </Suspense>
          <Suspense fallback={<div className="h-10 w-48 animate-pulse rounded-xl bg-white/5" />}>
            <FilterBar sources={sources} />
          </Suspense>
        </div>

        {/* Result count */}
        <div className="mb-6 flex items-center justify-between">
          <p className="text-sm text-slate-400">
            {total === 0 ? (
              "No opportunities found"
            ) : (
              <>
                <span className="font-semibold text-white">{total}</span>{" "}
                opportunit{total === 1 ? "y" : "ies"} found
                {activeFilters > 0 && (
                  <span className="ml-2 text-sky-400">
                    ({activeFilters} filter{activeFilters > 1 ? "s" : ""} active)
                  </span>
                )}
              </>
            )}
          </p>
        </div>

        {/* Opportunity Grid */}
        {total === 0 ? (
          <EmptyState hasFilters={activeFilters > 0} />
        ) : (
          <section
            aria-label="Opportunities list"
            className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"
          >
            {opportunities.map((opp) => (
              <OpportunityCard key={opp.id} opp={opp} />
            ))}
          </section>
        )}

        {/* Footer */}
        <footer className="mt-16 border-t border-white/8 pt-8 text-center text-xs text-slate-600">
          <p>
            OpportUnit · Open-source opportunity aggregator · Data scraped from public listings
          </p>
          <p className="mt-1">Not affiliated with Internshala, Unstop, or Devfolio</p>
        </footer>
      </div>
    </main>
  );
}

function EmptyState({ hasFilters }: { hasFilters: boolean }) {
  return (
    <div className="flex flex-col items-center justify-center gap-4 rounded-2xl border border-white/8 bg-white/3 py-20 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-white/5">
        <svg className="h-8 w-8 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="m21 21-5.197-5.197m0 0A7.5 7.5 0 1 0 5.196 5.196a7.5 7.5 0 0 0 10.607 10.607Z" />
        </svg>
      </div>
      <div>
        <p className="text-base font-semibold text-slate-300">
          {hasFilters ? "No matches found" : "No opportunities yet"}
        </p>
        <p className="mt-1 text-sm text-slate-500">
          {hasFilters
            ? "Try adjusting your filters or search query."
            : "Run the scraper to populate the database."}
        </p>
      </div>
    </div>
  );
}
