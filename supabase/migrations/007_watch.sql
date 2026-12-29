-- «از نو», step 7: he hears of a new receipt (he said yes to it on 29 Dec 2026). A scheduled task on his Claude account calls this function once an hour. It names
-- every receipt once, however late the task comes, and a receipt that was sent in the place of a refused one once more; and it counts how many are still waiting.
-- What it gives out are sums and order numbers, nothing of a person.
alter table public.orders add column if not exists known_at timestamptz; -- since when he knows of the receipt that is here
create or replace function public.fresh_receipts() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare news jsonb; waits int;
begin
  with n as (
    update public.orders set known_at = now()
    where status = 'sent' and device <> '' and (known_at is null or known_at < proof_at)
    returning id, amount, region, proof_at
  )
  select coalesce(jsonb_agg(jsonb_build_object(
    'order', upper(left(replace(id::text, '-', ''), 8)),
    'sum', case region when 'ir' then translate(to_char(amount, 'FM999,999,999,999'), '0123456789,', '۰۱۲۳۴۵۶۷۸۹٬') || ' تومان'
      else translate(regexp_replace(to_char(amount / 100.0, 'FM999999990.00'), '\.00$', ''), '0123456789.', '۰۱۲۳۴۵۶۷۸۹٫') || ' یورو' end
  ) order by proof_at), '[]'::jsonb) into news from n;
  select count(*) into waits from public.orders where status = 'sent' and device <> '';
  return jsonb_build_object('new', news, 'waiting', waits, 'morning', extract(hour from now() at time zone 'Europe/Berlin') = 10);
end $$;
revoke all on function public.fresh_receipts() from public, anon, authenticated;
