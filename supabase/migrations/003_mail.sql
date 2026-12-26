-- «از نو», step 3: an archive that opens on every phone. Whoever wants to may tie their archive to an e-mail address and open it
-- anywhere with a six-digit code. The address itself is not kept in this database: mail_print() turns it into a fingerprint with a key
-- that was made inside the database (Vault) and has never been outside it, so nobody can read from these tables whose archive is whose.
-- (The mailbox the codes are sent from keeps its sent messages, as any mailbox does.) Losing that key locks everyone out of their archive.

create table if not exists public.accounts (
  mail text primary key,                        -- fingerprint of the address
  owner text not null unique,                   -- the id that all of this person's rows and recordings carry; made at random
  created_at timestamptz not null default now()
);
create table if not exists public.logins (
  device text primary key,                      -- a phone or browser that has opened the archive with a code
  owner text not null references public.accounts (owner) on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists logins_owner_idx on public.logins (owner);
create table if not exists public.codes (
  mail text not null,
  device text not null,                         -- only the phone that asked for a code can use it
  code text not null,                           -- hash of the six digits
  tries integer not null default 0,
  expires_at timestamptz not null,
  primary key (mail, device)
);
alter table public.accounts enable row level security;
alter table public.logins enable row level security;
alter table public.codes enable row level security;

-- a form whose words should not come back to a phone that someone at home may look at
alter table public.requests add column if not exists hush boolean not null default false;
create index if not exists requests_device_idx on public.requests (device, created_at desc);

do $$ begin
  if not exists (select 1 from vault.secrets where name = 'mail_key') then
    perform vault.create_secret(encode(extensions.gen_random_bytes(32), 'hex'), 'mail_key', 'key for the fingerprints of e-mail addresses');
  end if;
end $$;
create or replace function public.mail_print(p_mail text) returns text
language plpgsql stable security definer set search_path = '' as $$
declare k text;
begin
  select decrypted_secret into k from vault.decrypted_secrets where name = 'mail_key';
  if coalesce(k, '') = '' then raise exception 'mail_key is missing'; end if;
  return encode(extensions.hmac(convert_to(p_mail, 'UTF8'), convert_to(k, 'UTF8'), 'sha256'), 'hex');
end $$;

-- A new code for one address on one phone, good for a quarter of an hour; not twice within 45 seconds. Old codes, and yesterday's counts
-- of who asked for one, are cleared away on the way.
create or replace function public.code_put(p_mail text, p_device text, p_code text) returns text
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.codes where expires_at < now();
  delete from public.usage where k like 'mail:%' and day < current_date;
  if exists (select 1 from public.codes where mail = p_mail and device = p_device and expires_at > now() + interval '14 minutes 15 seconds') then return 'soon'; end if;
  insert into public.codes as c (mail, device, code, tries, expires_at) values (p_mail, p_device, p_code, 0, now() + interval '15 minutes')
  on conflict (mail, device) do update set code = excluded.code, tries = 0, expires_at = excluded.expires_at;
  return 'ok';
end $$;

-- 'ok' uses the code up; after five wrong tries it is worth nothing. In one step, so that tries made at the same time all count.
create or replace function public.code_check(p_mail text, p_device text, p_code text) returns text
language plpgsql security definer set search_path = '' as $$
declare r public.codes;
begin
  select * into r from public.codes where mail = p_mail and device = p_device for update;
  if r.mail is null or r.expires_at < now() or r.tries >= 5 then return 'old'; end if;
  if r.code <> p_code then
    update public.codes set tries = tries + 1 where mail = p_mail and device = p_device;
    return 'wrong';
  end if;
  delete from public.codes where mail = p_mail and device = p_device;
  return 'ok';
end $$;

-- The archive of an address; if it has none yet, p_new becomes its id.
create or replace function public.archive_of(p_mail text, p_new text) returns text
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.accounts (mail, owner) values (p_mail, p_new) on conflict (mail) do nothing;
  return (select owner from public.accounts where mail = p_mail);
end $$;

-- Everything under one id goes under another: every row, and the paths of the recordings in them. Only the two functions below use this.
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
end $$;

-- A phone opens an archive, and what the phone had joins it. All of it or nothing.
create or replace function public.archive_join(p_device text, p_owner text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.logins (device, owner) values (p_device, p_owner) on conflict (device) do update set owner = excluded.owner, created_at = now();
  perform public.archive_move(p_device, p_owner);
end $$;

-- The archive leaves its address and belongs to this one phone again; every other phone is out of it. All of it or nothing.
create or replace function public.archive_part(p_owner text, p_device text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.accounts where owner = p_owner;
  perform public.archive_move(p_owner, p_device);
end $$;

-- Everything of one person goes, and every phone that had opened the archive is out of it. All of it or nothing.
create or replace function public.archive_wipe(p_owner text, p_device text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.accounts where owner = p_owner;
  delete from public.codes where device = p_device;
  delete from public.cases where device = p_owner;
  delete from public.requests where device = p_owner;
  delete from public.pairs where a_device = p_owner;
  update public.pairs set b_side = null where b_device = p_owner;
end $$;

revoke all on function public.mail_print(text) from public, anon, authenticated;
revoke all on function public.code_put(text, text, text) from public, anon, authenticated;
revoke all on function public.code_check(text, text, text) from public, anon, authenticated;
revoke all on function public.archive_of(text, text) from public, anon, authenticated;
revoke all on function public.archive_move(text, text) from public, anon, authenticated;
revoke all on function public.archive_join(text, text) from public, anon, authenticated;
revoke all on function public.archive_part(text, text) from public, anon, authenticated;
revoke all on function public.archive_wipe(text, text) from public, anon, authenticated;
grant execute on function public.mail_print(text), public.code_put(text, text, text), public.code_check(text, text, text), public.archive_of(text, text), public.archive_join(text, text), public.archive_part(text, text), public.archive_wipe(text, text) to service_role;
