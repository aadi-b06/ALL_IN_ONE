"""
Utility script: create the opportunities table in Supabase.
Uses the Supabase Management API (requires the anon key or service role key).
Run: python create_table.py
"""
import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

# Try using supabase-js style RPC to run raw SQL via pg_dump / schema migration
# The Supabase anon key can use the REST API; DDL must be done through the
# direct database connection. We'll use the Supabase DB REST API workaround.

SQL = """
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

create index if not exists idx_opportunities_type        on opportunities(type);
create index if not exists idx_opportunities_source      on opportunities(source);
create index if not exists idx_opportunities_posted_date on opportunities(posted_date desc);
create index if not exists idx_opportunities_deadline    on opportunities(deadline);
"""

# Extract project ref from URL
project_ref = SUPABASE_URL.replace("https://", "").split(".")[0]

# Try the Supabase management SQL endpoint
mgmt_url = f"https://api.supabase.com/v1/projects/{project_ref}/database/query"

headers = {
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}

resp = requests.post(mgmt_url, json={"query": SQL}, headers=headers, timeout=30)
print(f"Status: {resp.status_code}")
print(f"Response: {resp.text[:500]}")

if resp.status_code in (200, 201):
    print("\n[OK] Table created / already exists.")
elif resp.status_code == 401:
    print("\n[INFO] Anon key can't use management API (expected).")
    print("Please run supabase_schema.sql manually in the Supabase SQL editor:")
    print("  https://supabase.com/dashboard/project/{}/sql/new".format(project_ref))
    sys.exit(1)
else:
    print(f"\n[ERROR] Unexpected status {resp.status_code}")
    sys.exit(1)
