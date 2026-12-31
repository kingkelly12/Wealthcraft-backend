-- =============================================================================
-- Businesses in the Feed's deals (app/game/showroom.py)
-- =============================================================================
-- Deals could only be on homes and luxury items. Safe to run again, before or after the deploy: until it has
-- run, the other deals carry on as before.
-- =============================================================================
begin;

alter table public.showroom_deals drop constraint if exists showroom_deals_kind_check;
alter table public.showroom_deals add constraint showroom_deals_kind_check check (kind in ('home', 'business', 'item'));

commit;
