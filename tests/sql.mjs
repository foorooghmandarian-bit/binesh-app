// The SQL in supabase/migrations on a real Postgres (PGlite, which runs in this process; nothing to install, nothing to connect to).
//   deno run -A tests/sql.mjs
import { PGlite } from 'npm:@electric-sql/pglite@0.3';
import { pgcrypto } from 'npm:@electric-sql/pglite@0.3/contrib/pgcrypto';
import fs from 'node:fs';
const M = new URL('../supabase/migrations/', import.meta.url);
const db = new PGlite({ extensions: { pgcrypto } });
let bad = 0; const ok = (c, l) => { console.log((c ? 'PASS ' : 'FAIL ') + l); if (!c) bad++; };
// what Supabase brings along: its roles, pgcrypto, the list of its buckets and a stand-in for the Vault
await db.exec(`create role anon; create role authenticated; create role service_role bypassrls;
create schema extensions; create extension pgcrypto schema extensions;
create schema vault; create table vault.secrets (id serial, name text unique, secret text, description text);
create view vault.decrypted_secrets as select id, name, secret as decrypted_secret from vault.secrets;
create function vault.create_secret(s text, n text, d text) returns int language sql as $$ insert into vault.secrets(name, secret, description) values (n, s, d) returning id $$;
create function vault.update_secret(i int, s text) returns void language sql as $$ update vault.secrets set secret = s where id = i $$;
create schema storage; create table storage.buckets (id text primary key, name text, public boolean default false, file_size_limit bigint, allowed_mime_types text[]);
alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
alter default privileges in schema public grant all on tables to anon, authenticated, service_role;`);
for (const f of ['001_init.sql', '002_jobs.sql', '003_mail.sql', '003_mail.sql', '004_want.sql', '004_want.sql', '005_orders.sql', '005_orders.sql', '006_transfer.sql', '006_transfer.sql', '007_watch.sql', '007_watch.sql', '008_mailbox.sql', '008_mailbox.sql', '009_gate.sql', '009_gate.sql']) { await db.exec(fs.readFileSync(new URL(f, M), 'utf8')); console.log('applied', f); }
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
const oid = n => '00000000-0000-4000-8000-00000000000' + n, order = (n, dev, cid, st) => q("insert into orders(id, device, case_id, parts, region, amount, gate, ref, status, receipt) values ($1,$2,$3,'{analysis,plan}','ir',250000,'zarinpal',$4,$5,'r')", [oid(n), dev, cid, 'ref' + n, st]);
await order(1, from, 'c1', 'paid'); await order(2, from, 'c2', 'new'); await order(3, 'someone', 'keep', 'paid');
await q('select archive_join($1,$2)', [from, to]);
let cs = await q('select id, device, data from cases order by id'), rq = await q('select device, voices, hush from requests order by name'), ps = await q('select code, a_device, b_device from pairs order by code');
ok(cs.every(c => c.device === to) && JSON.stringify(cs[0].data.voices) === JSON.stringify([to + '/1.webm', to + '/2.webm', 'other/3.webm']) && cs[0].data.story === 'الف' && cs[0].data.job.k === 1 && cs[1].data.voices.length === 0 && !('voices' in cs[3].data) && cs[2].data.voices[0] === to + '/9.webm', 'stories move, with the paths of their recordings, in order, and nothing else changes');
ok(rq.every(r => r.device === to && r.hush === false) && rq[0].voices[0] === to + '/1.webm' && Array.isArray(rq[1].voices) && rq[1].voices.length === 0 && ps[0].a_device === to && ps[1].b_device === to && ps[1].a_device === 'z', 'forms and partner codes move too');
ok((await q('select device, case_id, amount from orders order by id')).map(o => [o.device === to, o.case_id, o.amount].join()).join(' ') === 'true,c1,250000 true,c2,250000 false,keep,250000', 'payments move along, nobody else\'s do');
let no = []; for (const [n, r, a, f, st] of [[4, 'xx', 5, 'ref4', 'new'], [5, 'ir', 0, 'ref5', 'new'], [6, 'ir', 5, 'ref1', 'new'], [7, 'ir', 5, 'ref7', 'free']]) try { await q("insert into orders(id, device, parts, region, amount, gate, ref, status) values ($1,'d','{plan}',$2,$3,'g',$4,$5)", [oid(n), r, a, f, st]); no.push('in'); } catch { no.push('no'); }
ok(no.join() === 'no,no,no,no', 'no payment without a region, an amount, a number of its own or a real state');
ok((await q("select public, file_size_limit::int as max, allowed_mime_types as kinds from storage.buckets where id = 'proofs'")).map(b => [b.public, b.max, b.kinds.join()].join()).join() === 'false,8388608,image/jpeg,image/png,image/webp,application/pdf', 'the receipts have a bucket of their own, closed to everybody, for pictures and PDFs only');
for (const st of ['sent', 'back', 'dead', 'new']) await q('update orders set status = $1 where id = $2', [st, oid(2)]); await q("update orders set proof = 'x/y.jpg', contact = '0912', note = 'n', open_sum = 'k', open_at = now() where id = $1", [oid(2)]); await q("insert into settings(id, data) values ('pay', '{\"on\": true}')");
ok((await q("select bool_and(relrowsecurity) as on from pg_class where relname in ('orders', 'settings')"))[0].on && await one("select count(*)::int from pg_policies where tablename in ('orders', 'settings')") === 0, 'payments and settings can only be reached through the function');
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
ok((await q('select device, case_id, amount, status, receipt from orders order by id')).map(o => [o.device, o.case_id, o.amount, o.status, o.receipt].join('/')).join(' ') === '//250000/paid/r //250000/new/r someone/keep/250000/paid/r', 'a payment stays for the books, without a person and without a story');
ok(JSON.stringify(await q('select proof, contact, note, open_sum, open_at from orders where id = $1', [oid(2)])) === JSON.stringify([{ proof: '', contact: '', note: '', open_sum: '', open_at: null }]) && await one('select count(*)::int from settings') === 1, 'nor with a receipt, a number to write to or a link that opens it; what the owner has filled in stays');
ok(await one('select count(*)::int from accounts') === 0 && await one('select count(*)::int from logins') === 0 && await one('select count(*)::int from codes where device = $1', [from]) === 0, 'and the account, and every phone in it');
await q("insert into cases(id, device, data) values ('solo',$1,'{}')", [third]); await q('select archive_wipe($1,$1)', [third]); ok(await one("select count(*)::int from cases where id = 'solo'") === 0, 'a phone without an e-mail address wipes the same way');
for (const f of ['mail_print(text)', 'code_put(text,text,text)', 'code_check(text,text,text)', 'archive_of(text,text)', 'archive_join(text,text)', 'archive_part(text,text)', 'archive_wipe(text,text)']) ok(!(await one(`select has_function_privilege('anon', 'public.${f}', 'execute')`)) && !(await one(`select has_function_privilege('authenticated', 'public.${f}', 'execute')`)) && await one(`select has_function_privilege('service_role', 'public.${f}', 'execute')`), 'only the server may call ' + f);
ok(!(await one("select has_function_privilege('anon', 'public.archive_move(text,text)', 'execute')")) && !(await one("select has_function_privilege('authenticated', 'public.archive_move(text,text)', 'execute')")), 'and nobody from outside may move rows');
ok((await q("select relname from pg_class where relname in ('accounts','logins','codes') and relrowsecurity")).length === 3, 'row level security is on');
// new receipts, for the task that tells him
const news = async () => await one('select fresh_receipts()'), slip = (n, region, amount, st, dev) => q("insert into orders(id, device, parts, region, amount, gate, ref, status, proof_at) values ($1,$2,'{plan}',$3,$4,'g',$5,$6, now() - interval '1 minute')", [oid(n), dev, region, amount, 'w' + n, st]);
await slip(6, 'ir', 555000, 'sent', 'd6'); await slip(7, 'world', 3350, 'sent', 'd7'); await slip(8, 'world', 5500, 'new', 'd8'); await slip(9, 'ir', 111000, 'sent', ''); // the last one has erased everything
let w = await news(); ok(w.new.map(x => x.order + ' ' + x.sum).sort().join('|') === '00000000 ۳۳٫۵۰ یورو|00000000 ۵۵۵٬۰۰۰ تومان' && w.waiting === 2 && typeof w.morning === 'boolean', 'new receipts: sum and order number; nothing of an order without one, nor of somebody who has erased everything');
w = await news(); ok(w.new.length === 0 && w.waiting === 2, 'the second time nothing is new, but two are still waiting');
await q("update orders set status = 'back' where id = $1", [oid(7)]); w = await news(); await q("update orders set status = 'sent', proof_at = now() + interval '1 second' where id = $1", [oid(7)]); const v = await news();
ok(w.new.length === 0 && w.waiting === 1 && v.new.length === 1 && v.new[0].sum === '۳۳٫۵۰ یورو', 'another receipt in the place of a refused one is news again'); await q("update orders set amount = 5500, known_at = null where id = $1", [oid(7)]); ok((await news()).new[0].sum === '۵۵ یورو', 'whole euros without cents');
ok(!(await one("select has_function_privilege('anon', 'public.fresh_receipts()', 'execute')")) && !(await one("select has_function_privilege('authenticated', 'public.fresh_receipts()', 'execute')")), 'nobody from outside may ask');
// the mailbox that sends the codes
const box1 = '{"user":"codes@azno.test","pass":"abcd"}', box2 = '{"user":"other@azno.test","pass":"efgh"}', kept = () => one('select mailbox_get()');
ok(await kept() === null, 'mailbox: at first there is none'); await q('select mailbox_put($1)', [box1]); const b1 = await kept(); await q('select mailbox_put($1)', [box2]);
ok(b1 === box1 && await kept() === box2 && await one("select count(*)::int from vault.secrets where name = 'mailbox'") === 1, 'mailbox: it is kept in the Vault, and a new one takes its place');
await q('select mailbox_drop()'); ok(await kept() === null && await one('select count(*)::int from vault.secrets') === 1 && a === await one('select mail_print($1)', ['x@example.com']), 'mailbox: leaving it takes it away, and nothing else');
for (const f of ['mailbox_put(text)', 'mailbox_get()', 'mailbox_drop()']) ok(!(await one(`select has_function_privilege('anon', 'public.${f}', 'execute')`)) && !(await one(`select has_function_privilege('authenticated', 'public.${f}', 'execute')`)) && await one(`select has_function_privilege('service_role', 'public.${f}', 'execute')`), 'only the server may call ' + f);
// the answers that wait for the owner
await q('delete from cases'); const story = (id, data) => q('insert into cases(id, device, data) values ($1,$2,$3)', [id, 'd-' + id, { id, risk: 'none', ...data }]), T0 = Date.now(), HOUR = 3600000, A = { summary: 'x' };
await story('h1', { analysis: A, hold_analysis: T0 - 5 * HOUR, plan: A, hold_plan: T0 - 30 * HOUR }); await story('h2', { consult: A, hold_consult: T0 - 2 * HOUR, analysis: A, hold_analysis: null });
await story('out', { analysis: A, hold_analysis: null }); await story('old', { analysis: A }); await story('fail', { analysis: null, hold_analysis: T0 }); await story('none', {});
const held = async () => (await q('select id, device, data from held_cases()')).map(r => r.id + '/' + r.device + '/' + r.data.id).join(' ');
ok(await held() === 'h1/d-h1/h1 h2/d-h2/h2', 'approval: the stories with an answer that waits, the oldest first; not one that is out, was never held or did not come about');
let g = await one('select fresh_answers()'); ok(g.new === 2 && g.waiting === 2 && g.hours === 30 && typeof g.morning === 'boolean' && g.mail_broken === false && Object.keys(g).sort().join() === 'hours,mail_broken,morning,new,waiting', 'approval: how many are new, how many wait, and how long the oldest; nothing else');
g = await one('select fresh_answers()'); ok(g.new === 0 && g.waiting === 2, 'approval: the second time nothing is new'); await q("select case_patch('h2','d-h2',$1)", [{ plan: A, hold_plan: T0 + 1000 }]); g = await one('select fresh_answers()'); ok(g.new === 1 && g.waiting === 2, 'approval: another part of the same story is news again');
await q("select case_patch('h1','d-h1',$1)", [{ hold_analysis: null, hold_plan: null }]); await q("select case_patch('h2','d-h2',$1)", [{ hold_consult: null, hold_plan: null }]); g = await one('select fresh_answers()'); ok(await held() === '' && g.new === 0 && g.waiting === 0 && g.hours === 0, 'approval: what is out does not wait any more');
await q("insert into settings(id, data) values ('post', '{\"bad\": 1798000000000}')"); const b2 = (await one('select fresh_answers()')).mail_broken; await q("update settings set data = '{}' where id = 'post'"); ok(b2 === true && (await one('select fresh_answers()')).mail_broken === false, 'and it says when the mailbox has stopped working');
await q('set role service_role'); let wrote = ''; try { await story('s1', { analysis: A, hold_analysis: T0 }); await q("update cases set data = data || '{\"x\":1}' where id = 's1'"); wrote = await held(); } catch (x) { wrote = x.message; } await q('reset role'); ok(wrote === 's1/d-s1/s1', 'approval: the server can write such a story and find it' + (wrote.startsWith('s1/') ? '' : ': ' + wrote));
for (const f of ['held_cases()', 'fresh_answers()', 'hold_first(jsonb)', 'hold_of(jsonb,text)']) ok(!(await one(`select has_function_privilege('anon', 'public.${f}', 'execute')`)) && !(await one(`select has_function_privilege('authenticated', 'public.${f}', 'execute')`)), 'nobody from outside may call ' + f);
console.log(bad ? 'FAILED ' + bad : 'ALL PASS');
Deno.exit(bad ? 1 : 0);
