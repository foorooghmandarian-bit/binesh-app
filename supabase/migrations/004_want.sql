-- «از نو», step 4: people may choose their therapist themselves (27 Dec 2026). The name they chose goes along with their form.
-- The owner still reads every form first; whom it goes to in the end stands in `therapist`, as before.
alter table public.requests add column if not exists want text not null default '';
