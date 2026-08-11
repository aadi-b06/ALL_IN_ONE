-- Supabase SQL: run this in your project's SQL editor
-- (https://app.supabase.com → your project → SQL Editor)

create table if not exists opportunities (
  id            uuid        primary key default gen_random_uuid(),
  source        text        not null,
  type          text        not null,
  title         text        not null,
  company       text,
  link          text        unique,
  location      text,
  stipend       text,
  deadline      date,
  posted_date   date,
  tags          text[],
  dedup_hash    text        unique,
  scraped_at    timestamptz default now()
);

-- Optional: index for common filter columns
create index if not exists idx_opportunities_type       on opportunities(type);
create index if not exists idx_opportunities_source     on opportunities(source);
create index if not exists idx_opportunities_posted_date on opportunities(posted_date desc);
create index if not exists idx_opportunities_deadline   on opportunities(deadline);

-- Row Level Security: leave disabled for v1 (public read-only feed).
-- When you add user-specific data, run:
--   alter table opportunities enable row level security;
--   create policy "public read" on opportunities for select using (true);
