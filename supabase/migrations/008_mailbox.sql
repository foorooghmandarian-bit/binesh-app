-- «از نو», step 8: the mailbox that sends the codes is connected on the owner's page (his wish of 31 Dec 2026, «ورود رو با ایمیل کن»). He types its address and its app
-- password there; the server tries them at once, and only what works is kept: here, in this project's Vault, encrypted. Only the server can read it, and it never goes back to a page.
-- Leaving the mailbox takes the row away. If the project is ever moved, the mailbox has to be connected again.
create or replace function public.mailbox_put(p_box text) returns void
language plpgsql security definer set search_path = '' as $$
declare i vault.secrets.id%type;
begin
  select id into i from vault.secrets where name = 'mailbox';
  if i is null then perform vault.create_secret(p_box, 'mailbox', 'the mailbox that sends the codes');
  else perform vault.update_secret(i, p_box); end if;
end $$;

create or replace function public.mailbox_get() returns text
language plpgsql stable security definer set search_path = '' as $$
begin
  return (select decrypted_secret from vault.decrypted_secrets where name = 'mailbox');
end $$;

create or replace function public.mailbox_drop() returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from vault.secrets where name = 'mailbox';
end $$;

revoke all on function public.mailbox_put(text) from public, anon, authenticated;
revoke all on function public.mailbox_get() from public, anon, authenticated;
revoke all on function public.mailbox_drop() from public, anon, authenticated;
grant execute on function public.mailbox_put(text), public.mailbox_get(), public.mailbox_drop() to service_role;
