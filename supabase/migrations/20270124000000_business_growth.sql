-- =============================================================================
-- Growing a business (app/game/business_growth.py)
-- =============================================================================
-- business_runs.growth: your best worker, manager, branches and local rival.
-- business_weeks.left_alone: what the same week would have made on the usual settings, with nobody
--   answering texts, so the app can say whether running it yourself pays.
-- business_weeks.replies: cash your answers to texts brought in or cost since the week before.
-- Safe to run again. Run it before deploying the server.
-- =============================================================================
begin;

alter table public.business_runs  add column if not exists growth jsonb not null default '{}'::jsonb;
alter table public.business_weeks add column if not exists left_alone numeric(12,2);
alter table public.business_weeks add column if not exists replies numeric(12,2) not null default 0;

notify pgrst, 'reload schema';
commit;
