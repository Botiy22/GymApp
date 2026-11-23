/* Disposable PostgreSQL via PGlite; never connects to a real Supabase project.
 Install: npm install --prefix /tmp/reppsy-pg @electric-sql/pglite
 Run: node tests/test_security_hardening_sql.mjs */
import fs from 'node:fs';
import assert from 'node:assert/strict';
const {PGlite}=await import(process.argv[2]||'/tmp/reppsy-pg/node_modules/@electric-sql/pglite/dist/index.js');
const db=new PGlite();
await db.exec(`create role anon;create role authenticated;create schema auth;create table auth.users(id uuid primary key);
create function auth.uid() returns uuid language sql as $$select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
create table public.userdata(user_id uuid primary key references auth.users(id) on delete cascade,data jsonb not null default '{}',updated_at timestamptz default now());
alter table public.userdata enable row level security;
grant all on public.userdata to anon, authenticated;
create policy "own row: read" on public.userdata for select to authenticated using ((select auth.uid())=user_id);
create policy "own row: insert" on public.userdata for insert to authenticated with check ((select auth.uid())=user_id);
create policy "own row: update" on public.userdata for update to authenticated using ((select auth.uid())=user_id) with check ((select auth.uid())=user_id);
create policy "own row: delete" on public.userdata for delete to authenticated using ((select auth.uid())=user_id);`);
const ids=['00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000002'];
for(const id of ids){await db.query('insert into auth.users values($1)',[id]);await db.query('insert into public.userdata(user_id,data) values($1,$2)',[id,{w:1}]);}
const as=async n=>{await db.exec('reset role');await db.query("select set_config('request.jwt.claim.sub',$1,false)",[ids[n]]);await db.exec('set role authenticated');};
await as(0);await db.exec('truncate public.userdata');await db.exec('reset role');
assert.equal((await db.query('select count(*)::int n from public.userdata')).rows[0].n,0,'before: TRUNCATE ignores row level security');
for(const id of ids)await db.query('insert into public.userdata(user_id,data) values($1,$2)',[id,{w:1}]);
const sql=fs.readFileSync(new URL('../migrations/20261123_security_hardening.sql',import.meta.url),'utf8');
await db.exec(sql);await db.exec(sql);
await as(0);
await assert.rejects(db.exec('truncate public.userdata'),/permission denied/);
assert.equal((await db.query('select count(*)::int n from public.userdata')).rows[0].n,1,'own row only');
assert.equal((await db.query("update public.userdata set data='{}'")).affectedRows,1);
assert.equal((await db.query("delete from public.userdata where user_id=$1",[ids[1]])).affectedRows,0,'cannot delete someone else');
await assert.rejects(db.query('insert into public.userdata(user_id) values($1)',[ids[1]]),/row-level security/);
await db.exec('reset role');assert.equal((await db.query('select count(*)::int n from public.userdata')).rows[0].n,2);
const privs=(await db.query("select string_agg(privilege_type,',' order by privilege_type) p from information_schema.role_table_grants where table_name='userdata' and grantee='authenticated'")).rows[0].p;
assert.equal(privs,'DELETE,INSERT,SELECT,UPDATE');
console.log('security hardening SQL checks passed');
