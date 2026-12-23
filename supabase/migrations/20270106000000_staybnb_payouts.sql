-- Staybnb payouts (app/game/staybnb.py). Run this before deploying the backend that goes with it.

-- Money from closing a listing (furniture, cancellation fees) that hasn't arrived yet: retried with later weeks.
alter table public.staybnb_listings add column if not exists owed numeric(10,2) not null default 0;

-- Every week a player ends looks up their own Staybnb weeks and listings: without these it reads everyone's.
create index if not exists staybnb_weeks_user_week on public.staybnb_weeks (user_id, week);
create index if not exists staybnb_listings_user on public.staybnb_listings (user_id);

notify pgrst, 'reload schema';
