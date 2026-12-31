-- «از نو», step 9: while the owner has switched it on, no answer goes out before he has read it (31 Dec 2026). An answer that waits for him leaves a number in its story,
-- under hold_analysis, hold_consult or hold_plan: since when. Nothing here is a new place for what somebody said; it all stays where it was.
create or replace function public.hold_of(p jsonb, p_part text) returns numeric
language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(p -> ('hold_' || p_part)) = 'number' and jsonb_typeof(p -> p_part) = 'object' then (p ->> ('hold_' || p_part))::numeric end
$$;
create or replace function public.hold_first(p jsonb) returns numeric
language sql immutable set search_path = '' as $$ select least(public.hold_of(p, 'analysis'), public.hold_of(p, 'consult'), public.hold_of(p, 'plan')) $$;
create index if not exists cases_hold_idx on public.cases (public.hold_first(data)) where public.hold_first(data) is not null;

-- the stories with an answer that waits for him, the oldest first
create or replace function public.held_cases() returns table (id text, device text, data jsonb)
language sql stable security definer set search_path = '' as $$
  select c.id, c.device, c.data from public.cases c where public.hold_first(c.data) is not null order by public.hold_first(c.data) limit 60
$$;

-- For the scheduled task on his Claude account that tells his phone: how many answers have come since it asked last, how many wait, and for how many hours the oldest one;
-- and whether the mailbox that sends the codes has stopped working (`boxWorks` in src/api.ts). Numbers and a yes or no, nothing of a person.
create or replace function public.fresh_answers() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare fresh int; waits int; since numeric;
begin
  with n as (
    update public.cases c set data = c.data || jsonb_build_object('hold_told', greatest(public.hold_of(c.data, 'analysis'), public.hold_of(c.data, 'consult'), public.hold_of(c.data, 'plan')))
    where public.hold_first(c.data) is not null
      and coalesce((c.data ->> 'hold_told')::numeric, 0) < greatest(public.hold_of(c.data, 'analysis'), public.hold_of(c.data, 'consult'), public.hold_of(c.data, 'plan'))
    returning 1
  )
  select count(*) into fresh from n;
  select count(*), min(public.hold_first(data)) into waits, since from public.cases where public.hold_first(data) is not null;
  return jsonb_build_object('new', fresh, 'waiting', waits, 'hours', coalesce(greatest(floor((extract(epoch from now()) * 1000 - since) / 3600000), 0), 0),
    'mail_broken', coalesce((select (data ->> 'bad')::numeric > 0 from public.settings where id = 'post'), false), 'morning', extract(hour from now() at time zone 'Europe/Berlin') = 10);
end $$;

revoke all on function public.hold_of(jsonb, text) from public, anon, authenticated;
revoke all on function public.hold_first(jsonb) from public, anon, authenticated;
revoke all on function public.held_cases() from public, anon, authenticated;
revoke all on function public.fresh_answers() from public, anon, authenticated;
grant execute on function public.hold_of(jsonb, text), public.hold_first(jsonb), public.held_cases() to service_role;
