-- «از نو», step 6: no gateway any more (his wish, 28 Dec 2026). People send the money themselves, inside Iran to a card number and everywhere else through PayPal,
-- and upload the receipt. The owner looks at it on his page, and only his yes starts the work.
--   new   they have seen where the money has to go; there is no receipt yet
--   sent  the receipt is here and waits for him
--   back  he could not accept it and wrote why (note); they may send another one
--   paid  accepted; the work is on its way or done
--   dead  closed
alter table public.orders drop constraint if exists orders_status_check;
alter table public.orders add constraint orders_status_check check (status in ('new', 'sent', 'back', 'paid', 'dead'));
alter table public.orders add column if not exists proof text not null default '';      -- where the receipt lies in the bucket «proofs»; '' again once he has said yes or no, because then the file goes
alter table public.orders add column if not exists proof_sum text not null default '';  -- its fingerprint: the same file sent a second time is noticed
alter table public.orders add column if not exists proof_at timestamptz;
alter table public.orders add column if not exists note text not null default '';       -- what he wrote when he could not accept it
alter table public.orders add column if not exists contact text not null default '';    -- where they want the answer sent, if they do; '' again once it has been sent
alter table public.orders add column if not exists open_sum text not null default '';   -- fingerprint of the key in the link that goes out with the answer
alter table public.orders add column if not exists open_at timestamptz;                 -- since when that key opens it
create index if not exists orders_sent_idx on public.orders (proof_at) where status = 'sent';
create index if not exists orders_open_idx on public.orders (open_sum) where open_sum <> '';

-- What the owner fills in himself on his page: the card number and the name on it, his PayPal link and the prices. One row, id 'pay'. They stand in no file of the repo.
create table if not exists public.settings (
  id text primary key,
  data jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.settings enable row level security; -- no policies: only the function gets here, like everywhere else
revoke all on public.settings from anon, authenticated; -- and once more, because it says where money goes

-- The receipts: a bucket of their own, which nobody can look into from outside.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('proofs', 'proofs', false, 8388608, array['image/jpeg', 'image/png', 'image/webp', 'application/pdf'])
on conflict (id) do nothing;

-- Erasing takes everything of a person out of their payments, also what is new here. (The function removes the files themselves before it calls this.)
create or replace function public.archive_wipe(p_owner text, p_device text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.accounts where owner = p_owner;
  delete from public.codes where device = p_device;
  delete from public.cases where device = p_owner;
  delete from public.requests where device = p_owner;
  delete from public.pairs where a_device = p_owner;
  update public.pairs set b_side = null where b_device = p_owner;
  update public.orders set device = '', case_id = null, proof = '', note = '', contact = '', open_sum = '', open_at = null where device = p_owner;
end $$;
revoke all on function public.archive_wipe(text, text) from public, anon, authenticated;
grant execute on function public.archive_wipe(text, text) to service_role;
