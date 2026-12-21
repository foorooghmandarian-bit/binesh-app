-- Binesh: storage for cases, therapy/counseling requests, partner pairs and simple daily limits.
-- Everything is reached only through the "api" edge function (service role); RLS is on with no
-- policies, so the public anon key cannot read or write any of these tables directly.

create table if not exists public.cases (
  id text primary key,
  device text not null,
  data jsonb not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists cases_device_idx on public.cases (device, created_at desc);

create table if not exists public.requests (
  id uuid primary key default gen_random_uuid(),
  device text not null,
  type text not null default 'درمان',
  name text not null,
  contact text not null,
  problem text not null default '',
  times text not null default '',
  voices text[] not null default '{}',
  case_id text,
  context text not null default '',
  status text not null default 'new',
  therapist text not null default '',
  created_at timestamptz not null default now()
);
create index if not exists requests_created_idx on public.requests (created_at desc);

create table if not exists public.pairs (
  code text primary key,
  a_device text not null,
  a_case text not null,
  a_side jsonb not null,
  b_device text,
  b_side jsonb,
  result jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.usage (
  k text primary key,
  day date not null default current_date,
  n integer not null default 0
);

alter table public.cases enable row level security;
alter table public.requests enable row level security;
alter table public.pairs enable row level security;
alter table public.usage enable row level security;

-- Counts one use of a key for today and returns today's count.
create or replace function public.bump(k text) returns integer
language sql security definer set search_path = public as $$
  insert into public.usage as u (k, day, n) values (k, current_date, 1)
  on conflict (k) do update
    set n = case when u.day = current_date then u.n + 1 else 1 end,
        day = current_date
  returning n;
$$;
revoke all on function public.bump(text) from public, anon, authenticated;
