-- «از نو», step 5: payment (his wish, 28 Dec 2026). One row for every time somebody goes to a gateway: what they chose, in which region, how much, and
-- what the gateway calls it. No name, no card, no word of a story. Nothing is written here as long as the site has no prices (model/prices.mjs) or no gateway.
create table if not exists public.orders (
  id uuid primary key,
  device text not null,                         -- whose archive it belongs to; '' once that has been erased
  case_id text,                                 -- the story it was paid for; null once that has been erased
  parts text[] not null,                        -- analysis, consult, plan
  region text not null check (region in ('ir', 'world')),
  amount integer not null check (amount > 0),   -- ir: toman, world: euro cents
  gate text not null,                           -- which gateway
  ref text not null unique,                     -- what the gateway calls this payment
  status text not null default 'new' check (status in ('new', 'paid', 'dead')),
  receipt text not null default '',             -- the number a person can name when they ask about it
  created_at timestamptz not null default now(),
  paid_at timestamptz
);
create index if not exists orders_device_idx on public.orders (device, created_at desc);
create index if not exists orders_paid_idx on public.orders (created_at desc) where status = 'paid';
alter table public.orders enable row level security; -- no policies: only the function gets here, like everywhere else

-- The two functions of 003_mail.sql that take everything of one person along, now with their payments.
create or replace function public.archive_move(p_from text, p_to text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  update public.cases set device = p_to, updated_at = now(),
    data = case when jsonb_typeof(data -> 'voices') = 'array' and jsonb_array_length(data -> 'voices') > 0 then jsonb_set(data, '{voices}',
      (select jsonb_agg(case when starts_with(v, p_from || '/') then p_to || substr(v, length(p_from) + 1) else v end order by n) from jsonb_array_elements_text(data -> 'voices') with ordinality as x(v, n))) else data end
    where device = p_from;
  update public.requests set device = p_to,
    voices = coalesce((select array_agg(case when starts_with(v, p_from || '/') then p_to || substr(v, length(p_from) + 1) else v end order by n) from unnest(voices) with ordinality as x(v, n)), '{}')
    where device = p_from;
  update public.pairs set a_device = p_to where a_device = p_from;
  update public.pairs set b_device = p_to where b_device = p_from;
  update public.orders set device = p_to where device = p_from;
end $$;

-- Everything of one person goes. That a payment was made has to stay for the books, but nothing in it leads to a person or a story any more; so does one that is
-- still open, in case it is being paid at this very moment: then it can be seen, and the money can go back.
create or replace function public.archive_wipe(p_owner text, p_device text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.accounts where owner = p_owner;
  delete from public.codes where device = p_device;
  delete from public.cases where device = p_owner;
  delete from public.requests where device = p_owner;
  delete from public.pairs where a_device = p_owner;
  update public.pairs set b_side = null where b_device = p_owner;
  update public.orders set device = '', case_id = null where device = p_owner;
end $$;
revoke all on function public.archive_move(text, text) from public, anon, authenticated;
revoke all on function public.archive_wipe(text, text) from public, anon, authenticated;
grant execute on function public.archive_wipe(text, text) to service_role;
