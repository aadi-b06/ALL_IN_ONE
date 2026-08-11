import { createClient } from "@supabase/supabase-js";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";

// Client is safe to create with empty strings for build-time module evaluation.
// Actual queries will fail gracefully and return [] if env vars are missing at runtime.
export const supabase = createClient(
  supabaseUrl || "https://placeholder.supabase.co",
  supabaseAnonKey || "placeholder-anon-key"
);

export type Opportunity = {
  id: string;
  source: string;
  type: "internship" | "hackathon" | "competition";
  title: string;
  company: string | null;
  link: string;
  location: string | null;
  stipend: string | null;
  deadline: string | null;
  posted_date: string | null;
  tags: string[] | null;
  scraped_at: string;
};

export async function getOpportunities(params: {
  type?: string;
  source?: string;
  q?: string;
}): Promise<Opportunity[]> {
  let query = supabase
    .from("opportunities")
    .select("*")
    .order("posted_date", { ascending: false, nullsFirst: false })
    .order("scraped_at", { ascending: false });

  if (params.type && params.type !== "all") {
    query = query.eq("type", params.type);
  }
  if (params.source && params.source !== "all") {
    query = query.eq("source", params.source);
  }
  if (params.q) {
    query = query.ilike("title", `%${params.q}%`);
  }

  const { data, error } = await query.limit(200);

  if (error) {
    console.error("Supabase error:", error.message);
    return [];
  }

  return (data as Opportunity[]) ?? [];
}

export async function getSources(): Promise<string[]> {
  const { data } = await supabase
    .from("opportunities")
    .select("source")
    .order("source");

  if (!data) return [];
  const unique = Array.from(new Set(data.map((r: { source: string }) => r.source)));
  return unique;
}
