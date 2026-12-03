-- =============================================================================
-- Crash reporting removed. Most reports would have been phones closing the app (low memory, the
-- phone's own cleanup) rather than bugs in the game, so the table would fill with noise.
-- The app no longer sends reports and the server no longer has the endpoint. Safe to re-run.
-- =============================================================================
drop table if exists public.client_errors;
