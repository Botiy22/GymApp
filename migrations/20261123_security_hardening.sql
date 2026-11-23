-- 2.60 security review. Defence in depth only; nothing the app uses changes.
-- Browser roles kept TRUNCATE, TRIGGER and REFERENCES on userdata from the table's default grants. TRUNCATE is not
-- covered by row level security, so a role that can run it could empty every user's diary at once. The web API never
-- exposes it, but the app needs none of the three, so they are removed. SELECT/INSERT/UPDATE/DELETE stay, still limited
-- to the user's own row by the existing "own row" policies. Idempotent.
revoke truncate, trigger, references on public.userdata from anon, authenticated;
