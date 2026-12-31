-- «از نو», step 10: a link to one's own archive (his yes, 31 Dec 2026; connecting a mailbox for the codes had turned out to be a lot of trouble). Whoever wants to keeps it, and it opens
-- their archive on any phone and in any browser, without an address and without a code. The key stands behind the # of the link; here is only its fingerprint.
-- Nothing moves for it: the archive stays under the id of the phone it began on, and a phone that comes in by the link is a row in `logins`, like one that came in by e-mail.
create table if not exists public.links (
  link text primary key,                        -- fingerprint of the key
  owner text not null,                          -- the archive it opens: the id that all of this person's rows carry
  created_at timestamptz not null default now()
);
create index if not exists links_owner_idx on public.links (owner);
alter table public.links enable row level security; -- no policies: only the function gets here, like everywhere else
revoke all on public.links from anon, authenticated;

-- Once a second phone is in, the archive has a row in `accounts` as well, with no address in it: mail = 'link:' and the id. home = the phone whose own id that is still has the archive open
-- (it is not in `logins`, because it needs no row to find its own things).
alter table public.accounts add column if not exists home boolean not null default false;

-- A new link. An archive has ten at the most, then the oldest one goes; yesterday's counts of who asked go on the way
create or replace function public.link_put(p_link text, p_owner text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.usage where k like 'link:%' and day < current_date;
  insert into public.links (link, owner, created_at) values (p_link, p_owner, clock_timestamp());
  delete from public.links where link in (select l.link from public.links l where l.owner = p_owner order by l.created_at desc offset 10);
end $$;

-- A phone comes in by a link, and what it had joins the archive. All of it or nothing.
create or replace function public.link_join(p_device text, p_owner text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.accounts (mail, owner, home) values ('link:' || p_owner, p_owner, true) on conflict do nothing; -- it has one already: an address, or somebody came in before
  perform public.archive_join(p_device, p_owner);
end $$;

-- What a phone has to know about the archive it is in: has it an address, how many phones have it open besides the one whose id it carries, is that one still there, and is there a link to it
create or replace function public.archive_state(p_owner text) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object(
    'named', coalesce((select a.mail not like 'link:%' from public.accounts a where a.owner = p_owner), false),
    'home', coalesce((select a.home from public.accounts a where a.owner = p_owner), false),
    'phones', (select count(*) from public.logins l where l.owner = p_owner),
    'link', exists (select 1 from public.links k where k.owner = p_owner))
$$;

-- The functions of 003, 005 and 006 that take everything of one person along, now with their links.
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
  update public.links set owner = p_to where owner = p_from;
end $$;

-- A phone opens an archive, and what the phone had joins it. If others had come into its own archive by a link, they come along: it is the same person. All of it or nothing.
create or replace function public.archive_join(p_device text, p_owner text) returns void
language plpgsql security definer set search_path = '' as $$
declare here boolean; -- null: p_device is only a phone; otherwise it is an archive too, and this says whether the phone of that id is still in it
begin
  select a.home into here from public.accounts a where a.owner = p_device;
  if here is not null then
    update public.logins set owner = p_owner where owner = p_device;
    delete from public.accounts where owner = p_device;
  end if;
  if here is distinct from false then
    insert into public.logins (device, owner) values (p_device, p_owner) on conflict (device) do update set owner = excluded.owner, created_at = now();
  end if;
  perform public.archive_move(p_device, p_owner);
end $$;

-- The archive belongs to this one phone alone again: it leaves its address, if it has one, every other phone is out of it, and no link opens it any more. All of it or nothing.
create or replace function public.archive_part(p_owner text, p_device text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.links where owner = p_owner;
  delete from public.accounts where owner = p_owner;
  perform public.archive_move(p_owner, p_device);
end $$;

-- Everything of one person goes, and every phone that had opened the archive is out of it. All of it or nothing.
create or replace function public.archive_wipe(p_owner text, p_device text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.links where owner = p_owner;
  delete from public.accounts where owner = p_owner;
  delete from public.codes where device = p_device;
  delete from public.cases where device = p_owner;
  delete from public.requests where device = p_owner;
  delete from public.pairs where a_device = p_owner;
  update public.pairs set b_side = null where b_device = p_owner;
  update public.orders set device = '', case_id = null, proof = '', note = '', contact = '', open_sum = '', open_at = null where device = p_owner;
end $$;

revoke all on function public.link_put(text, text) from public, anon, authenticated;
revoke all on function public.link_join(text, text) from public, anon, authenticated;
revoke all on function public.archive_state(text) from public, anon, authenticated;
revoke all on function public.archive_move(text, text) from public, anon, authenticated;
revoke all on function public.archive_join(text, text) from public, anon, authenticated;
revoke all on function public.archive_part(text, text) from public, anon, authenticated;
revoke all on function public.archive_wipe(text, text) from public, anon, authenticated;
grant execute on function public.link_put(text, text), public.link_join(text, text), public.archive_state(text), public.archive_join(text, text), public.archive_part(text, text), public.archive_wipe(text, text) to service_role;
