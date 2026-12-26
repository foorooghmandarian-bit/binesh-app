// The SQL in supabase/migrations on a real Postgres (PGlite, which runs in this process; nothing to install, nothing to connect to).
//   deno run -A tests/sql.mjs
import { PGlite } from 'npm:@electric-sql/pglite@0.3';
import { pgcrypto } from 'npm:@electric-sql/pglite@0.3/contrib/pgcrypto';
import fs from 'node:fs';
const M = new URL('../supabase/migrations/', import.meta.url);
const db = new PGlite({ extensions: { pgcrypto } });
let bad = 0; const ok = (c, l) => { console.log((c ? 'PASS ' : 'FAIL ') + l); if (!c) bad++; };
// what Supabase brings along: its roles, pgcrypto and a stand-in for the Vault
await db.exec(`create role anon; create role authenticated; create role service_role;
create schema extensions; create extension pgcrypto schema extensions;
create schema vault; create table vault.secrets (id serial, name text unique, secret text, description text);
create view vault.decrypted_secrets as select id, name, secret as decrypted_secret from vault.secrets;
create function vault.create_secret(s text, n text, d text) returns int language sql as $$ insert into vault.secrets(name, secret, description) values (n, s, d) returning id $$;
alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
alter default privileges in schema public grant all on tables to anon, authenticated, service_role;`);
for (const f of ['001_init.sql', '002_jobs.sql', '003_mail.sql', '003_mail.sql', '004_want.sql', '004_want.sql']) { await db.exec(fs.readFileSync(new URL(f, M), 'utf8')); console.log('applied', f); }
const q = async (s, p) => (await db.query(s, p)).rows, one = async (s, p) => Object.values((await q(s, p))[0])[0];
ok(await one('select count(*)::int from vault.secrets') === 1, 'running it twice makes one key only');
const a = await one('select mail_print($1)', ['x@example.com']);
ok(/^[0-9a-f]{64}$/.test(a) && a === await one('select mail_print($1)', ['x@example.com']) && a !== await one('select mail_print($1)', ['y@example.com']), 'fingerprint: stable, different for each address');
await q("insert into usage(k, day, n) values ('mail:old', current_date - 1, 3), ('mail:now', current_date, 2), ('ai:old', current_date - 1, 3)");
ok(await one('select code_put($1,$2,$3)', [a, 'dA', 'h1']) === 'ok' && await one('select code_put($1,$2,$3)', [a, 'dA', 'h2']) === 'soon' && await one('select code_put($1,$2,$3)', [a, 'dB', 'h3']) === 'ok', 'a second code at once is refused; another phone is not held up');
ok((await q("select k from usage order by k")).map(r => r.k).join() === 'ai:old,mail:now', "yesterday's counts of codes go, everything else stays");
ok(await one('select code_check($1,$2,$3)', [a, 'dB', 'h1']) === 'wrong' && await one('select code_check($1,$2,$3)', [a, 'dX', 'h1']) === 'old', 'a code works only on the phone that asked');
ok(await one('select code_check($1,$2,$3)', [a, 'dA', 'h1']) === 'ok' && await one('select code_check($1,$2,$3)', [a, 'dA', 'h1']) === 'old', 'a code works once');
for (let i = 0; i < 4; i++) await one('select code_check($1,$2,$3)', [a, 'dB', 'nope']);
ok(await one('select code_check($1,$2,$3)', [a, 'dB', 'h3']) === 'old', 'after five wrong tries even the right code is worth nothing');
await q("insert into codes values ($1,'dC','h',0, now() - interval '1 second')", [a]); ok(await one('select code_check($1,$2,$3)', [a, 'dC', 'h']) === 'old', 'an old code is refused');
await one('select code_put($1,$2,$3)', [a, 'dD', 'h']); ok(await one("select count(*)::int from codes where device = 'dC'") === 0, 'old codes are cleared away');
await q("update codes set expires_at = now() + interval '14 minutes' where device = 'dD'"); ok(await one('select code_put($1,$2,$3)', [a, 'dD', 'h9']) === 'ok' && await one('select code_check($1,$2,$3)', [a, 'dD', 'h']) === 'wrong' && await one('select code_check($1,$2,$3)', [a, 'dD', 'h9']) === 'ok', 'a minute later a new code takes the place of the old one');
// accounts
const from = 'f'.repeat(40), to = 'a'.repeat(40), third = 'c'.repeat(40);
ok(await one('select archive_of($1,$2)', [a, to]) === to && await one('select archive_of($1,$2)', [a, third]) === to && await one('select count(*)::int from accounts') === 1, 'an address has one archive; asking again finds the same one');
// joining
await q('insert into cases(id, device, data) values ($1,$2,$3),($4,$2,$5),($6,$7,$8),($9,$2,$10)', ['c1', from, { id: 'c1', voices: [from + '/1.webm', from + '/2.webm', 'other/3.webm'], story: 'الف', job: { k: 1 } }, 'c2', { id: 'c2', voices: [], story: 'ب' }, 'c3', to, { id: 'c3', voices: [to + '/9.webm'] }, 'c4', { id: 'c4', story: 'بدونِ صدا' }]);
await q("insert into requests(device, name, contact, voices, case_id) values ($1,'n','@n',$2,'c1'),($1,'n2','@n',$3,null)", [from, [from + '/1.webm'], []]);
await q("insert into pairs(code, a_device, a_case, a_side) values ('BN-1',$1,'c1','{}'),('BN-2','z','cz','{}')", [from]); await q("update pairs set b_device = $1, b_side = '{}' where code = 'BN-2'", [from]);
await q('select archive_join($1,$2)', [from, to]);
let cs = await q('select id, device, data from cases order by id'), rq = await q('select device, voices, hush from requests order by name'), ps = await q('select code, a_device, b_device from pairs order by code');
ok(cs.every(c => c.device === to) && JSON.stringify(cs[0].data.voices) === JSON.stringify([to + '/1.webm', to + '/2.webm', 'other/3.webm']) && cs[0].data.story === 'الف' && cs[0].data.job.k === 1 && cs[1].data.voices.length === 0 && !('voices' in cs[3].data) && cs[2].data.voices[0] === to + '/9.webm', 'stories move, with the paths of their recordings, in order, and nothing else changes');
ok(rq.every(r => r.device === to && r.hush === false) && rq[0].voices[0] === to + '/1.webm' && Array.isArray(rq[1].voices) && rq[1].voices.length === 0 && ps[0].a_device === to && ps[1].b_device === to && ps[1].a_device === 'z', 'forms and partner codes move too');
ok(await one('select owner from logins where device = $1', [from]) === to, 'the phone is in the archive');
await q('select archive_join($1,$2)', [from, to]); ok(await one('select count(*)::int from cases where device = $1', [to]) === 4 && await one('select count(*)::int from logins') === 1, 'joining twice does no harm');
let e = ''; await q("insert into cases(id, device, data) values ('c9',$1,'{}')", [third]); try { await q('select archive_join($1,$2)', [third, 'nobody']); } catch (x) { e = x.message; }
ok(/foreign key/.test(e) && await one("select device from cases where id = 'c9'") === third, 'joining an archive that is gone changes nothing at all');
await q('select archive_join($1,$2)', [third, to]); ok(await one("select device from cases where id = 'c9'") === to && await one('select count(*)::int from logins where owner = $1', [to]) === 2, 'a second phone joins');
// leaving the address
const lone = 'd'.repeat(40), box = 'e'.repeat(40), b = await one('select mail_print($1)', ['z@example.com']); await one('select archive_of($1,$2)', [b, box]);
await q('insert into cases(id, device, data) values ($1,$2,$3)', ['c20', lone, { id: 'c20', voices: [lone + '/7.webm'] }]); await q('select archive_join($1,$2)', [lone, box]); await q('select archive_join($1,$2)', ['other', box]);
await q('select archive_part($1,$2)', [box, lone]); const c20 = (await q("select device, data from cases where id = 'c20'"))[0];
ok(c20.device === lone && c20.data.voices[0] === lone + '/7.webm' && await one('select count(*)::int from accounts where owner = $1', [box]) === 0 && await one('select count(*)::int from logins where owner = $1', [box]) === 0, 'an archive leaves its address: it is back on the one phone, and every other phone is out');
ok(await one('select count(*)::int from accounts where owner = $1', [to]) === 1 && await one('select count(*)::int from logins where owner = $1', [to]) === 2, "and nobody else's archive notices"); await q("delete from cases where id = 'c20'");
// wiping
await q("insert into cases(id, device, data) values ('keep','someone','{}')"); await q("insert into requests(device, name, contact) values ('someone','n3','@n')"); await one('select code_put($1,$2,$3)', [a, from, 'h']);
await q('select archive_wipe($1,$2)', [to, from]);
cs = await q('select id from cases'); rq = await q('select name from requests'); ps = await q('select code, b_side from pairs');
ok(cs.length === 1 && cs[0].id === 'keep' && rq.length === 1 && rq[0].name === 'n3' && ps.length === 1 && ps[0].code === 'BN-2' && ps[0].b_side === null, "wiping takes this person's rows and nobody else's");
ok(await one('select count(*)::int from accounts') === 0 && await one('select count(*)::int from logins') === 0 && await one('select count(*)::int from codes where device = $1', [from]) === 0, 'and the account, and every phone in it');
await q("insert into cases(id, device, data) values ('solo',$1,'{}')", [third]); await q('select archive_wipe($1,$1)', [third]); ok(await one("select count(*)::int from cases where id = 'solo'") === 0, 'a phone without an e-mail address wipes the same way');
for (const f of ['mail_print(text)', 'code_put(text,text,text)', 'code_check(text,text,text)', 'archive_of(text,text)', 'archive_join(text,text)', 'archive_part(text,text)', 'archive_wipe(text,text)']) ok(!(await one(`select has_function_privilege('anon', 'public.${f}', 'execute')`)) && !(await one(`select has_function_privilege('authenticated', 'public.${f}', 'execute')`)) && await one(`select has_function_privilege('service_role', 'public.${f}', 'execute')`), 'only the server may call ' + f);
ok(!(await one("select has_function_privilege('anon', 'public.archive_move(text,text)', 'execute')")) && !(await one("select has_function_privilege('authenticated', 'public.archive_move(text,text)', 'execute')")), 'and nobody from outside may move rows');
ok((await q("select relname from pg_class where relname in ('accounts','logins','codes') and relrowsecurity")).length === 3, 'row level security is on');
console.log(bad ? 'FAILED ' + bad : 'ALL PASS');
Deno.exit(bad ? 1 : 0);
