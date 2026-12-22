-- Binesh, step 2: parts of a case are written side by side, so each one is merged into the case in a
-- single database step (no part can overwrite another), and a case's risk only ever goes up.
create or replace function public.case_patch(p_id text, p_device text, p_patch jsonb, p_risk text default 'none')
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  cur jsonb;
  r text;
  ord constant text[] := array['none', 'watch', 'high'];
begin
  select data into cur from public.cases where id = p_id and device = p_device for update;
  if cur is null then return null; end if;
  r := coalesce(cur->>'risk', 'none');
  if coalesce(array_position(ord, p_risk), 1) > coalesce(array_position(ord, r), 1) then r := p_risk; end if;
  cur := cur || p_patch || jsonb_build_object('risk', r);
  update public.cases set data = cur, updated_at = now() where id = p_id and device = p_device;
  return cur;
end $$;
revoke all on function public.case_patch(text, text, jsonb, text) from public, anon, authenticated;

-- a therapy form remembers whether the words it came with looked urgent
alter table public.requests add column if not exists risk text not null default 'none';
