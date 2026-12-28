-- =============================================================================
-- Adulting / Wealthcraft — consolidated Supabase schema
-- =============================================================================
-- Run this ONCE on a brand-new Supabase project (SQL Editor → paste → Run),
-- then run supabase/seed.sql, supabase/seed_mentors.sql and
-- supabase/seed_life_events.sql.
--
-- Design rules this schema enforces:
--   * Every per-player table keys on auth.users.id (stored as `user_id` /
--     `player_id`) and has a FK to profiles(user_id). No more "auth uid vs
--     profile id" ambiguity, and PostgREST embeds like
--     profiles!user_follows_follower_id_fkey(...) resolve.
--   * Money only moves through public.adjust_balance(), which is atomic,
--     refuses to overdraw and always writes a transactions row.
--   * The Flask backend uses the service_role key (bypasses RLS). The mobile
--     app uses the anon key + user JWT, so RLS below only grants what the app
--     reads/writes directly: catalogue reads, follow lists, chat, own push token.
--   * Players can NOT write their own balance, net worth, sanity or credit score.
-- =============================================================================

create extension if not exists pgcrypto;

-- -----------------------------------------------------------------------------
-- Helpers
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end $$;

-- -----------------------------------------------------------------------------
-- Players
-- -----------------------------------------------------------------------------
create table public.profiles (
  id                           uuid primary key default gen_random_uuid(),
  user_id                      uuid not null unique references auth.users(id) on delete cascade,
  username                     text not null unique check (char_length(username) between 3 and 50),
  net_worth                    numeric(15,2) not null default 0,
  base_monthly_income          numeric(15,2) not null default 0,   -- permanent boosts (courses, life events)
  monthly_income               numeric(15,2) not null default 0,   -- cached: base + job salaries/12 + asset yield
  credit_score                 integer not null default 650 check (credit_score between 300 and 850),
  wealth_level                 text not null default 'Beginner',   -- set by a trigger from net_worth
  experience_points            integer not null default 0,
  profile_picture_url          text,
  trading_profits              numeric(15,2) not null default 0,
  income_sources_count         integer not null default 1,
  monthly_savings              numeric(15,2) not null default 0,
  engagement_days              integer not null default 0,
  sanity                       integer not null default 100 check (sanity between 0 and 100),
  has_completed_onboarding     boolean not null default false,
  expo_push_token              text,
  fcm_token                    text,          -- Android: Firebase token, pushes go straight through FCM (app/services/fcm.py)
  push_token_updated_at        timestamptz,
  last_active_at               timestamptz not null default now(),
  last_inactivity_ping_sent_at timestamptz,
  last_free_recovery_at        timestamptz,                         -- daily cooldown for free 'touch grass'
  founding_tester_no           integer unique check (founding_tester_no between 1 and 1000),  -- first 1,000 players (migration 20261231990000)
  created_at                   timestamptz not null default now(),
  updated_at                   timestamptz not null default now()
);
create index profiles_net_worth_idx on public.profiles (net_worth desc);
create index profiles_last_active_idx on public.profiles (last_active_at);
create trigger profiles_updated_at before update on public.profiles
  for each row execute function public.set_updated_at();

create table public.user_balances (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null unique references public.profiles(user_id) on delete cascade,
  current_balance numeric(15,2) not null default 0 check (current_balance >= 0),
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now()
);
create trigger user_balances_updated_at before update on public.user_balances
  for each row execute function public.set_updated_at();

create table public.transactions (
  id               uuid primary key default gen_random_uuid(),
  user_id          uuid not null references public.profiles(user_id) on delete cascade,
  type             text not null check (type in ('income', 'expense')),
  category         text not null default 'balance_adjustment',
  amount           numeric(15,2) not null check (amount >= 0),
  description      text,
  transaction_date timestamptz not null default now(),
  created_at       timestamptz not null default now()
);
create index transactions_user_created_idx on public.transactions (user_id, created_at desc);

-- -----------------------------------------------------------------------------
-- Market: assets
-- -----------------------------------------------------------------------------
create table public.assets (
  id                      text primary key default gen_random_uuid()::text,
  name                    text not null unique,          -- code looks assets up by name
  category                text not null,                 -- stocks | crypto | forex | real_estate | business
  price                   numeric(14,2) not null check (price > 0),
  price_change            numeric(14,2) not null default 0,
  price_change_percent    numeric(7,2) not null default 0,
  monthly_income          numeric(14,2) not null default 0,  -- yield per unit per month
  description             text,
  risk_level              text not null default 'medium' check (risk_level in ('low', 'medium', 'high', 'very_high')),
  roi                     numeric(7,2) not null default 0,
  time_to_return          text default 'unknown',
  availability            integer not null default 0,
  total_supply            integer not null default 0,
  mission_prerequisites   text[] not null default '{}',
  recommended_for_mission text[] not null default '{}',
  risk_education          text,
  educational_tier        text not null default 'beginner',
  mission_only            boolean not null default false,
  unlocks_on_purchase     text[] not null default '{}',
  created_at              timestamptz not null default now(),
  updated_at              timestamptz not null default now(),
  image_url               text,
  image_credit            text
);
create index assets_category_idx on public.assets (category);
create trigger assets_updated_at before update on public.assets
  for each row execute function public.set_updated_at();

create table public.user_assets (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references public.profiles(user_id) on delete cascade,
  asset_id       text references public.assets(id) on delete set null,
  asset_type     text not null,                 -- stocks | crypto | forex | property
  name           text not null,
  value          numeric(15,2) not null default 0,
  quantity       numeric(15,4) not null default 1 check (quantity > 0),
  purchase_price numeric(15,2),                 -- per-unit cost basis
  purchase_date  timestamptz not null default now(),
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now()
);
create index user_assets_user_idx on public.user_assets (user_id);
create index user_assets_name_idx on public.user_assets (name);
create trigger user_assets_updated_at before update on public.user_assets
  for each row execute function public.set_updated_at();

create table public.market_news (
  id               uuid primary key default gen_random_uuid(),
  headline         text not null,
  body             text,
  analyst_tip      text,
  category         text not null default 'market',  -- market | profile | jobs | rentals | lifestyle | banking | education
  sentiment        text,
  asset_name       text,
  price_change_pct numeric(7,2) not null default 0,
  created_at       timestamptz not null default now()
);
create index market_news_category_created_idx on public.market_news (category, created_at desc);
create index market_news_created_idx on public.market_news (created_at desc);

-- -----------------------------------------------------------------------------
-- Jobs & education
-- -----------------------------------------------------------------------------
create table public.job_market (
  id                uuid primary key default gen_random_uuid(),
  title             text not null,
  industry          text not null,
  company           text not null,
  salary            numeric(15,2) not null check (salary > 0),   -- ANNUAL salary
  level             text not null default 'entry',
  experience_months integer not null default 0,
  description       text,
  created_at        timestamptz not null default now(),
  unique (title, company)
);

create table public.jobs (
  id                  uuid primary key default gen_random_uuid(),
  user_id             uuid not null references public.profiles(user_id) on delete cascade,
  job_market_id       uuid references public.job_market(id) on delete set null,
  title               text not null,
  company             text,
  salary              numeric(15,2) not null default 0,         -- ANNUAL salary
  level               text not null default 'entry',
  experience_months   integer not null default 0,
  promotion_progress  integer not null default 0,
  is_current          boolean not null default true,
  work_hours_per_week integer default 40,
  start_date          timestamptz not null default now(),
  end_date            timestamptz,
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now()
);
create index jobs_user_current_idx on public.jobs (user_id) where is_current;
create unique index jobs_one_current_per_listing on public.jobs (user_id, job_market_id) where is_current;
create trigger jobs_updated_at before update on public.jobs
  for each row execute function public.set_updated_at();

create table public.courses (
  id                    uuid primary key default gen_random_uuid(),
  title                 text not null unique,
  description           text,
  category              text not null,
  difficulty            text not null default 'beginner',
  duration_hours        integer not null default 1,
  cost                  numeric(10,2) not null default 0 check (cost >= 0),
  salary_boost          numeric(10,2) not null default 0,   -- permanent MONTHLY income boost
  mission_prerequisites text[] not null default '{}',
  unlocks_assets        text[] not null default '{}',
  mission_only          boolean not null default false,
  difficulty_rating     integer not null default 1,
  learning_path         text,
  created_at            timestamptz not null default now(),
  -- Courses on game time (app/game/courses.py)
  industry              text,                              -- career courses: the ladder they help you climb
  tier                  text not null default 'certificate', -- certificate | diploma | executive | skill
  emoji                 text,
  weeks                 integer not null default 4,         -- game weeks to finish
  experience_months     integer not null default 0,         -- counts as this much experience in the industry
  pay_bonus_pct         numeric not null default 0,         -- paid on paydays while your main job is in the industry
  min_months            integer not null default 0,         -- experience needed to enrol
  target_job            text,                              -- the job_market job it leads to
  target_gig            text,                              -- side-hustle courses: the gig it boosts
  gig_bonus_pct         numeric not null default 0          -- extra weekly pay for that gig
);

create table public.user_courses (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles(user_id) on delete cascade,
  course_id    uuid not null references public.courses(id) on delete cascade,
  progress     integer not null default 0 check (progress between 0 and 100),
  started_at   timestamptz not null default now(),
  completed_at timestamptz,
  created_at   timestamptz not null default now(),
  started_week integer,                                    -- game week enrolled (courses run on game time)
  unique (user_id, course_id)
);

-- -----------------------------------------------------------------------------
-- Housing & lifestyle
-- -----------------------------------------------------------------------------
create table public.rental_properties (
  id            uuid primary key default gen_random_uuid(),
  name          text not null unique,
  property_type text not null,
  monthly_rent  integer not null check (monthly_rent > 0),
  location      text not null,
  amenities     text[] not null default '{}',
  image_url     text,
  created_at    timestamptz not null default now()
);

create table public.player_rentals (
  id           uuid primary key default gen_random_uuid(),
  player_id    uuid not null references public.profiles(user_id) on delete cascade,
  property_id  uuid not null references public.rental_properties(id) on delete restrict,
  monthly_rent integer not null,
  is_active    boolean not null default true,
  rented_at    timestamptz not null default now(),
  ended_at     timestamptz
);
create unique index player_rentals_one_active on public.player_rentals (player_id) where is_active;
-- Rentals are the homes in home_listings, kept in step by triggers (migration 20261231000000).
alter table public.rental_properties add column if not exists home_id uuid unique;   -- references home_listings (added below it)
alter table public.rental_properties add column if not exists image_credit text;
alter table public.rental_properties add column if not exists bedrooms integer;
alter table public.rental_properties add column if not exists description text;
alter table public.rental_properties add column if not exists listed boolean not null default true;

-- Homes for sale, and homes players own (app/game/homes.py). Living in one you
-- own ends your lease: no rent, just upkeep and bills.
create table public.home_listings (
  id           uuid primary key default gen_random_uuid(),
  name         text not null unique,
  home_type    text not null,              -- studio | apartment | townhouse | bungalow | lakehouse | villa | penthouse | mansion | manor
  bills_type   text,                       -- a key of economy.HOME_BILLS; null = bills scale with market_rent
  price        numeric(14,2) not null check (price > 0),
  market_rent  numeric(12,2) not null default 0 check (market_rent >= 0),
  bedrooms     integer not null default 1,
  location     text not null,
  description  text,
  upkeep       jsonb not null default '[]', -- [{"label": "Insurance", "monthly": 40}, ...]
  image_url    text,
  image_credit text,                         -- "Photo: name / CC BY 4.0" when the licence asks for credit
  created_at   timestamptz not null default now()
);

create table public.player_homes (
  id             uuid primary key default gen_random_uuid(),
  player_id      uuid not null references public.profiles(user_id) on delete cascade,
  home_id        uuid not null references public.home_listings(id) on delete restrict,
  purchase_price numeric(15,2) not null,
  current_value  numeric(15,2) not null,
  lives_in       boolean not null default false,
  months_held    integer not null default 0,
  is_active      boolean not null default true,
  purchased_at   timestamptz not null default now(),
  sold_at        timestamptz,
  repossessed_at timestamptz                    -- the bank took it after missed mortgage payments
);
create index player_homes_player_idx on public.player_homes (player_id) where is_active;
-- You live in at most one home you own.
create unique index player_homes_one_lived_in on public.player_homes (player_id) where is_active and lives_in;

create table public.liability_items (
  id           uuid primary key default gen_random_uuid(),
  name         text not null unique,
  category     text not null,
  base_price   numeric(15,2) not null check (base_price > 0),
  monthly_cost numeric(15,2) not null default 0,
  description  text,
  image_url    text,
  image_credit text,
  created_at   timestamptz not null default now()
);

create table public.player_liabilities (
  id                     uuid primary key default gen_random_uuid(),
  player_id              uuid not null references public.profiles(user_id) on delete cascade,
  liability_id           uuid not null references public.liability_items(id) on delete restrict,
  purchase_price         numeric(15,2) not null,
  monthly_cost           numeric(15,2) not null default 0,
  current_value          numeric(15,2),                  -- depreciated resale value
  purchase_date          timestamptz not null default now(),
  is_active              boolean not null default true,
  last_depreciation_date date,
  months_owned           integer not null default 0
);
create index player_liabilities_player_active_idx on public.player_liabilities (player_id) where is_active;

-- -----------------------------------------------------------------------------
-- Credit: bank loans, P2P loans, and the unified `liabilities` debt ledger
-- -----------------------------------------------------------------------------
create table public.bank_loans (
  id              uuid primary key default gen_random_uuid(),
  borrower_id     uuid references public.profiles(user_id) on delete cascade,  -- NULL = loan product template
  type            text not null,
  amount          numeric(15,2) not null check (amount > 0),
  interest_rate   numeric(6,4) not null,               -- fraction, e.g. 0.05 = 5%
  term            integer not null check (term > 0),   -- months
  monthly_payment numeric(15,2) not null,
  total_interest  numeric(15,2) not null default 0,
  credit_required integer not null default 300,
  status          text not null default 'available' check (status in ('available', 'active', 'completed', 'defaulted')),
  collateral      text not null default 'none',
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now(),
  funded_at       timestamptz,
  due_date        timestamptz
);
create index bank_loans_borrower_idx on public.bank_loans (borrower_id, status);
create unique index bank_loans_product_type on public.bank_loans (type) where borrower_id is null;
create trigger bank_loans_updated_at before update on public.bank_loans
  for each row execute function public.set_updated_at();

create table public.p2p_loans (
  id                uuid primary key default gen_random_uuid(),
  lender_id         uuid not null,
  borrower_id       uuid,
  amount            numeric(15,2) not null check (amount > 0),
  interest_rate     numeric(6,2) not null check (interest_rate between 0 and 100),  -- percent, simple interest
  term_months       integer not null check (term_months between 1 and 120),
  purpose           text not null default 'General Loan',
  status            text not null default 'pending' check (status in ('pending', 'active', 'completed', 'cancelled', 'defaulted')),
  monthly_payment   numeric(15,2),
  collateral_amount numeric(15,2),
  next_payment_date timestamptz,
  remaining_balance numeric(15,2),
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  funded_at         timestamptz,
  due_date          timestamptz,
  constraint p2p_loans_lender_id_fkey   foreign key (lender_id)   references public.profiles(user_id) on delete cascade,
  constraint p2p_loans_borrower_id_fkey foreign key (borrower_id) references public.profiles(user_id) on delete set null
);
create index p2p_loans_status_idx on public.p2p_loans (status);
create trigger p2p_loans_updated_at before update on public.p2p_loans
  for each row execute function public.set_updated_at();

create table public.liabilities (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid not null references public.profiles(user_id) on delete cascade,
  name              text not null,
  liability_type    text not null constraint liabilities_liability_type_check
                    check (liability_type in ('bank_loan', 'p2p_loan', 'luxury', 'personal_loan')),  -- personal_loan: from a life event
  amount            numeric(15,2) not null,          -- original principal
  interest_rate     numeric(6,2) not null default 0, -- percent
  monthly_payment   numeric(15,2) not null default 0,
  remaining_balance numeric(15,2),                   -- principal + interest still owed
  total_interest    numeric(15,2) not null default 0, -- interest in the original balance (refunded in proportion on early payoff)
  player_home_id    uuid references public.player_homes(id) on delete set null, -- a mortgage: the home it is secured on
  missed_streak     integer not null default 0,      -- paydays missed in a row; a mortgage is repossessed after 3
  remaining_term    integer,
  due_date          timestamptz,
  p2p_loan_id       uuid references public.p2p_loans(id) on delete set null,
  bank_loan_id      uuid references public.bank_loans(id) on delete set null,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now()
);
create index liabilities_user_idx on public.liabilities (user_id);
create trigger liabilities_updated_at before update on public.liabilities
  for each row execute function public.set_updated_at();

-- -----------------------------------------------------------------------------
-- Social
-- -----------------------------------------------------------------------------
create table public.user_follows (
  id           uuid primary key default gen_random_uuid(),
  follower_id  uuid not null,
  following_id uuid not null,
  created_at   timestamptz not null default now(),
  constraint user_follows_follower_id_fkey  foreign key (follower_id)  references public.profiles(user_id) on delete cascade,
  constraint user_follows_following_id_fkey foreign key (following_id) references public.profiles(user_id) on delete cascade,
  constraint user_follows_unique unique (follower_id, following_id),
  constraint user_follows_not_self check (follower_id <> following_id)
);
create index user_follows_following_idx on public.user_follows (following_id);

create table public.chat_messages (
  id           uuid primary key default gen_random_uuid(),
  sender_id    uuid not null,
  recipient_id uuid not null,
  content      text not null check (char_length(content) between 1 and 2000),
  timestamp    timestamptz not null default now(),
  status       text not null default 'sent' check (status in ('sent', 'delivered', 'read')),
  type         text not null default 'text' check (type in ('text', 'file', 'image')),
  reply_to_id  uuid references public.chat_messages(id) on delete set null,  -- the message this one replies to
  reactions    jsonb not null default '{}'::jsonb,  -- {"<user id>": "❤️"}: one per person (chat_react)
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),
  constraint chat_messages_sender_id_fkey    foreign key (sender_id)    references public.profiles(user_id) on delete cascade,
  constraint chat_messages_recipient_id_fkey foreign key (recipient_id) references public.profiles(user_id) on delete cascade
);
create index chat_messages_pair_idx on public.chat_messages (sender_id, recipient_id, timestamp);
create index chat_messages_recipient_idx on public.chat_messages (recipient_id, status);
create index chat_messages_reply_to_idx on public.chat_messages (reply_to_id) where reply_to_id is not null;
create trigger chat_messages_updated_at before update on public.chat_messages
  for each row execute function public.set_updated_at();

create table public.notifications (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null references public.profiles(user_id) on delete cascade,
  type            text not null,
  title           text not null,
  message         text not null,
  asset_id        text,
  related_user_id uuid,
  read            boolean not null default false,
  created_at      timestamptz not null default now()
);
create index notifications_user_created_idx on public.notifications (user_id, created_at desc);
create index notifications_user_unread_idx on public.notifications (user_id) where not read;

-- -----------------------------------------------------------------------------
-- Life events
-- -----------------------------------------------------------------------------
create table public.life_events (
  id                 uuid primary key default gen_random_uuid(),
  title              text not null,
  description        text not null,
  event_type         text not null,
  impact_cash        numeric(15,2) not null default 0,
  impact_income      numeric(15,2) not null default 0,
  impact_expenses    numeric(15,2) not null default 0,
  impact_sanity      integer not null default 0,
  impact_assets      text,
  time_limit_seconds integer not null default 604800,
  icon_name          text not null default 'Zap',
  is_active          boolean not null default true,
  created_at         timestamptz not null default now(),
  updated_at         timestamptz not null default now()
);
create trigger life_events_updated_at before update on public.life_events
  for each row execute function public.set_updated_at();
-- New events, regularly (migration 20261202000000): release dates and yearly seasons.
alter table public.life_events add column if not exists released_at timestamptz;
alter table public.life_events add column if not exists season_start text check (season_start ~ '^[0-1][0-9]-[0-3][0-9]$');
alter table public.life_events add column if not exists season_end text check (season_end ~ '^[0-1][0-9]-[0-3][0-9]$');
alter table public.life_events add column if not exists season_label text;
alter table public.life_events add column if not exists season_emoji text;
alter table public.life_events add column if not exists pack text;
-- Who an event fits (migration 20261220000000): job | rental | vehicle | student_loan | payday; null = anyone.
alter table public.life_events add column if not exists requires text
  constraint life_events_requires_check
  check (requires is null or requires in ('job', 'no_job', 'rental', 'vehicle', 'student_loan', 'payday'));
-- Consequences (migration 20261227000000, app/game/story.py): who an event fits, and whether it can
-- change a big thing (at most one such event is dealt a week).
alter table public.life_events add column if not exists conditions jsonb;
alter table public.life_events add column if not exists major boolean not null default false;

create table public.life_event_choices (
  id                  uuid primary key default gen_random_uuid(),
  life_event_id       uuid not null references public.life_events(id) on delete cascade,
  choice_label        text not null,
  outcome_description text not null,
  cost                numeric(15,2) not null default 0,
  benefit             numeric(15,2) not null default 0,
  choice_order        integer not null default 0,
  impact_sanity       integer not null default 0,
  impact_income       numeric(15,2) not null default 0,
  effects             jsonb,                        -- what the choice does beyond cash and sanity (app/game/story.py)
  created_at          timestamptz not null default now()
);
create index life_event_choices_event_idx on public.life_event_choices (life_event_id, choice_order);

create table public.user_life_events (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid not null references public.profiles(user_id) on delete cascade,
  life_event_id     uuid not null references public.life_events(id) on delete cascade,
  choice_id         uuid references public.life_event_choices(id) on delete set null,
  was_auto_selected boolean not null default false,
  created_at        timestamptz not null default now()
);
create index user_life_events_user_created_idx on public.user_life_events (user_id, created_at desc);
create index user_life_events_pending_idx on public.user_life_events (user_id, life_event_id) where choice_id is null;

-- -----------------------------------------------------------------------------
-- Missions
-- -----------------------------------------------------------------------------
create table public.integrated_missions (
  id                      uuid primary key default gen_random_uuid(),
  name                    text not null unique,
  description             text not null,
  short_description       text,
  icon                    text not null default '🎯',
  category                text not null,
  difficulty              text not null default 'beginner' check (difficulty in ('beginner', 'intermediate', 'advanced')),
  duration_months         integer not null default 12 check (duration_months > 0),
  learning_objectives     text[] not null default '{}',
  affects_main_game       boolean not null default true,
  income_multiplier       double precision not null default 1.0,
  expense_multiplier      double precision not null default 1.0,
  can_change_job          boolean not null default true,
  can_buy_assets          boolean not null default true,
  can_take_loans          boolean not null default true,
  can_rent_property       boolean not null default true,
  can_sell_assets         boolean not null default true,
  can_buy_lifestyle_items boolean not null default true,
  allowed_asset_types     text[],
  max_loan_amount         numeric(15,2),
  allowed_loan_types      text[],
  max_monthly_spending    numeric(15,2),
  completion_reward       numeric(15,2) not null default 0,
  created_at              timestamptz not null default now(),
  updated_at              timestamptz not null default now()
);
create trigger integrated_missions_updated_at before update on public.integrated_missions
  for each row execute function public.set_updated_at();

create table public.mission_decision_points (
  id                      uuid primary key default gen_random_uuid(),
  mission_id              uuid not null references public.integrated_missions(id) on delete cascade,
  month                   integer not null check (month >= 1),
  is_required             boolean not null default true,
  auto_resolve_after_days integer,
  auto_resolve_option_id  uuid,
  title                   text not null,
  description             text not null,
  context                 text,
  learning_lesson         text,
  created_at              timestamptz not null default now(),
  unique (mission_id, month)
);

create table public.mission_decision_options (
  id                     uuid primary key default gen_random_uuid(),
  decision_point_id      uuid not null references public.mission_decision_points(id) on delete cascade,
  label                  text not null,
  description            text not null,
  game_action_type       text,
  game_action_data       jsonb not null default '{}',
  immediate_cash         numeric(15,2) not null default 0,
  monthly_income_change  numeric(15,2) not null default 0,
  monthly_expense_change numeric(15,2) not null default 0,
  asset_impact           numeric(15,2) not null default 0,
  debt_impact            numeric(15,2) not null default 0,
  happiness_change       integer not null default 0,
  stress_change          integer not null default 0,
  motivation_change      integer not null default 0,
  risk_level             text not null default 'medium',
  success_probability    double precision,
  unlocks_decision_id    uuid references public.mission_decision_points(id) on delete set null,
  blocks_decision_id     uuid references public.mission_decision_points(id) on delete set null,
  affects_story          boolean not null default false,
  hidden                 boolean not null default false,
  condition              text,
  option_order           integer not null default 0,
  created_at             timestamptz not null default now()
);

create table public.mission_success_criteria (
  id                    uuid primary key default gen_random_uuid(),
  mission_id            uuid not null references public.integrated_missions(id) on delete cascade,
  metric                text not null check (metric in ('net_worth', 'monthly_income', 'debt_ratio', 'credit_score',
                                                        'asset_value', 'passive_income', 'business_value', 'custom')),
  target                numeric(15,2) not null,
  comparison            text not null check (comparison in ('greater_than', 'less_than', 'equals', 'between')),
  target_min            numeric(15,2),
  custom_metric_formula text,
  label                 text not null,
  description           text,
  icon                  text,
  created_at            timestamptz not null default now(),
  unique (mission_id, metric)
);

create table public.mission_story_events (
  id                uuid primary key default gen_random_uuid(),
  mission_id        uuid not null references public.integrated_missions(id) on delete cascade,
  title             text not null,
  emoji             text not null default '📖',
  narrative         text not null,
  financial_context text,
  story_type        text not null,
  trigger_type      text not null,     -- e.g. 'month'
  trigger_value     integer,
  trigger_condition text,
  probability       double precision not null default 1.0,
  audio_cue         text,
  background_image  text,
  mood_color        text,
  happiness_change  integer not null default 0,
  stress_change     integer not null default 0,
  motivation_change integer not null default 0,
  immediate_cash    numeric(15,2) not null default 0,
  display_order     integer not null default 0,
  is_active         boolean not null default true,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (mission_id, display_order)
);

create table public.player_mission_progress (
  id                  uuid primary key default gen_random_uuid(),
  player_id           uuid not null references public.profiles(user_id) on delete cascade,
  mission_id          uuid not null references public.integrated_missions(id) on delete cascade,
  is_active           boolean not null default false,
  is_completed        boolean not null default false,
  is_failed           boolean not null default false,
  current_month       integer not null default 1,
  started_at          timestamptz not null default now(),
  month_started_at    timestamptz not null default now(),  -- decision deadlines count from here
  completed_at        timestamptz,
  failed_at           timestamptz,
  abandoned_at        timestamptz,
  constraints_applied jsonb not null default '{}',
  game_state_snapshot jsonb not null default '{}',
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now()
);
-- One active mission per player; abandoned missions can be retried later.
create unique index player_mission_progress_one_active on public.player_mission_progress (player_id) where is_active;
create trigger player_mission_progress_updated_at before update on public.player_mission_progress
  for each row execute function public.set_updated_at();

create table public.player_mission_decisions (
  id                uuid primary key default gen_random_uuid(),
  player_mission_id uuid not null references public.player_mission_progress(id) on delete cascade,
  decision_point_id uuid not null references public.mission_decision_points(id) on delete cascade,
  chosen_option_id  uuid not null references public.mission_decision_options(id) on delete cascade,
  month_made        integer not null,
  decision_data     jsonb not null default '{}',
  created_at        timestamptz not null default now(),
  unique (player_mission_id, decision_point_id)   -- a decision can only be made once
);

create table public.player_mission_success_tracking (
  id                uuid primary key default gen_random_uuid(),
  player_mission_id uuid not null references public.player_mission_progress(id) on delete cascade,
  criteria_id       uuid not null references public.mission_success_criteria(id) on delete cascade,
  current_value     numeric(15,2) not null default 0,
  is_met            boolean not null default false,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (player_mission_id, criteria_id)
);

create table public.player_story_progress (
  id                  uuid primary key default gen_random_uuid(),
  player_mission_id   uuid not null references public.player_mission_progress(id) on delete cascade,
  story_event_id      uuid not null references public.mission_story_events(id) on delete cascade,
  has_triggered       boolean not null default false,
  has_been_viewed     boolean not null default false,
  triggered_at        timestamptz,
  viewed_at           timestamptz,
  game_state_snapshot jsonb not null default '{}',
  mission_month       integer,
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now(),
  unique (player_mission_id, story_event_id)
);

create table public.mission_completion_results (
  id                  uuid primary key default gen_random_uuid(),
  mission_id          uuid not null references public.integrated_missions(id) on delete cascade,
  player_mission_id   uuid not null unique references public.player_mission_progress(id) on delete cascade,
  player_id           uuid not null references public.profiles(user_id) on delete cascade,
  completed           boolean not null default false,
  failed              boolean not null default false,
  abandoned           boolean not null default false,
  duration_months     integer not null,
  net_worth_change    numeric(15,2) not null default 0,
  income_change       numeric(15,2) not null default 0,
  credit_score_change integer not null default 0,
  criteria_met        integer not null default 0,
  criteria_total      integer not null default 0,
  success_percentage  double precision not null default 0,
  rewards_earned      jsonb not null default '[]',
  total_cash_reward   numeric(15,2) not null default 0,
  learning_score      integer,
  financial_iq_gain   integer,
  completion_message  text,
  completed_at        timestamptz not null default now(),
  created_at          timestamptz not null default now()
);
create index mission_completion_results_player_idx on public.mission_completion_results (player_id, completed_at desc);

-- -----------------------------------------------------------------------------
-- Mentors & AI
-- -----------------------------------------------------------------------------
create table public.mentors (
  id                uuid primary key default gen_random_uuid(),
  name              text not null,
  role              text not null,
  personality       text not null,
  avatar_url        text,
  greeting_template text not null,
  created_at        timestamptz not null default now()
);

create table public.mentor_messages (
  id                 uuid primary key default gen_random_uuid(),
  mentor_id          uuid not null references public.mentors(id) on delete cascade,
  trigger_type       text not null,
  message_template   text not null,
  cta_text           text,
  cta_action         text,
  trigger_conditions jsonb not null default '{}',
  min_net_worth      numeric(15,2),
  max_net_worth      numeric(15,2),
  priority           integer not null default 1,
  points_reward      integer not null default 10,
  is_active          boolean not null default true,
  created_at         timestamptz not null default now()
);

create table public.player_mentor_interactions (
  id                    uuid primary key default gen_random_uuid(),
  player_id             uuid not null references public.profiles(user_id) on delete cascade,
  mentor_id             uuid not null references public.mentors(id) on delete cascade,
  message_id            uuid references public.mentor_messages(id) on delete set null,
  message_content       text not null,
  trigger_type          text not null,
  player_data_snapshot  jsonb not null default '{}',
  sent_at               timestamptz not null default now(),
  read_at               timestamptz,
  action_taken          boolean not null default false,
  action_taken_at       timestamptz,
  points_earned         integer not null default 0,
  relationship_score    integer not null default 0,
  is_player_message     boolean not null default false,
  parent_interaction_id uuid references public.player_mentor_interactions(id) on delete set null,
  ai_metadata           jsonb not null default '{}',
  created_at            timestamptz not null default now()
);
create index player_mentor_interactions_player_idx on public.player_mentor_interactions (player_id, mentor_id, sent_at desc);

create table public.ai_response_cache (
  cache_key  text primary key,
  response   jsonb not null,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);

-- Scheduler bookkeeping: monthly jobs insert (job_name, 'YYYY-MM') first and
-- skip if it already exists, so retries never double-charge players.
create table public.cron_runs (
  job_name text not null,
  period   text not null,
  ran_at   timestamptz not null default now(),
  primary key (job_name, period)
);

-- Push tests (migration 20261224000000): who got which version of a daily push. The
-- push_test_results view (in that migration) compares how often each group came back to play.
create table public.push_test_sends (
  id        uuid primary key default gen_random_uuid(),
  user_id   uuid not null references public.profiles(user_id) on delete cascade,
  test      text not null,
  variant   text not null,
  sent_on   date not null,
  sent_at   timestamptz not null default now(),
  week      integer not null,
  card_id   text,
  event_id  uuid,
  unique (user_id, test, sent_on)
);
create index push_test_sends_test_idx on public.push_test_sends (test, variant, sent_on);

-- Turn-based time ("This Week"): one row per player on game time, one row per
-- dealt week. See migrations/20261121000000_game_clock.sql.
create table public.player_game_clock (
  user_id          uuid primary key references public.profiles(user_id) on delete cascade,
  week             integer not null default 1 check (week >= 1),   -- the week being played
  banked_weeks     integer not null default 4 check (banked_weeks >= 0),  -- = week_service.FIRST_DAY_WEEKS (the signup trigger relies on it)
  bank_updated_on  date not null default (now() at time zone 'utc')::date,
  last_nudged_on   date,                                            -- max one "week ready" push a day
  started_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now()
);
create trigger player_game_clock_updated_at before update on public.player_game_clock
  for each row execute function public.set_updated_at();

create table public.player_weeks (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references public.profiles(user_id) on delete cascade,
  week          integer not null,
  cards         jsonb not null default '[]',
  version       integer not null default 0,     -- optimistic lock for card choices
  status        text not null default 'open' check (status in ('open', 'completed')),
  receipt       jsonb,
  created_at    timestamptz not null default now(),
  completed_at  timestamptz,
  unique (user_id, week)
);
create index player_weeks_user_week_idx on public.player_weeks (user_id, week desc);

-- Lives: character, age, background and ending per run. See migrations/20261122000000_player_lives.sql.
create table public.player_lives (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles(user_id) on delete cascade,
  life_number  integer not null check (life_number >= 1),
  background   text not null,
  start_age    integer not null default 18 check (start_age between 14 and 30),
  avatar       jsonb not null default '{}',
  is_current   boolean not null default true,
  started_at   timestamptz not null default now(),
  ended_at     timestamptz,
  ending       text,
  summary      jsonb,
  unique (user_id, life_number)
);
-- At most one current life per player.
create unique index player_lives_one_current on public.player_lives (user_id) where is_current;
create index player_lives_user_idx on public.player_lives (user_id, life_number desc);

-- The cast and roommates. See migrations/20261123000000_cast_and_roommates.sql.
create table public.player_relationships (
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  character   text not null,
  score       integer not null default 50 check (score between 0 and 100),
  updated_at  timestamptz not null default now(),
  primary key (user_id, character)
);

-- Your life story for the current life (app/game/story.py): who you are and who you're into, standing,
-- warnings, partner, exes, children, pregnancy, follow-up events, alimony and child support.
create table public.player_story (
  user_id     uuid primary key references public.profiles(user_id) on delete cascade,
  version     integer not null default 0,
  data        jsonb not null default '{}'::jsonb,
  updated_at  timestamptz not null default now()
);
alter table public.player_story enable row level security;

create table public.cast_messages (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles(user_id) on delete cascade,
  character    text not null,
  week         integer,
  body         text not null,
  from_player  boolean not null default false,
  replies      jsonb,          -- [{id, label, ...effects}] or null
  replied_with text,           -- the reply id chosen, once
  read_at      timestamptz,
  created_at   timestamptz not null default now()
);
create index cast_messages_thread_idx on public.cast_messages (user_id, character, created_at desc);
-- Texts push a few hours later if unread (jobs/cast_pushes.py; migration 20261214000000).
alter table public.cast_messages add column if not exists push_due_at timestamptz;
alter table public.cast_messages add column if not exists pushed_at timestamptz;
create index if not exists cast_messages_push_due_idx on public.cast_messages (push_due_at) where pushed_at is null;
-- One question at a time (migration 20261230000000): a held text waits for the previous one to be answered.
alter table public.cast_messages add column if not exists held boolean not null default false;
create index if not exists cast_messages_held_idx on public.cast_messages (user_id, character, created_at) where held;

create table public.roommates (
  id              uuid primary key default gen_random_uuid(),
  leaseholder_id  uuid not null references public.profiles(user_id) on delete cascade,
  roommate_id     uuid not null references public.profiles(user_id) on delete cascade,
  rental_id       uuid references public.player_rentals(id) on delete set null,
  status          text not null default 'pending' check (status in ('pending', 'active', 'declined', 'ended')),
  rent_share      numeric(4,3) not null default 0.5 check (rent_share > 0 and rent_share < 1),
  created_at      timestamptz not null default now(),
  accepted_at     timestamptz,
  ended_at        timestamptz,
  check (leaseholder_id <> roommate_id)
);
-- A roommate lives in one place. A leaseholder can have one roommate per spare bedroom
-- (app/game/roommates.py), so many active rows per leaseholder.
create index roommates_leaseholder_status_idx on public.roommates (leaseholder_id, status);
create unique index roommates_active_roommate on public.roommates (roommate_id) where status = 'active';
create unique index roommates_one_pending_pair on public.roommates (leaseholder_id, roommate_id) where status = 'pending';

-- Staybnb: guests in your spare room (app/game/staybnb.py). See migrations/20261231999980_staybnb.sql.
create table public.staybnb_listings (
  id                     uuid primary key default gen_random_uuid(),
  user_id                uuid not null references public.profiles(user_id) on delete cascade,
  player_rental_id       uuid references public.player_rentals(id) on delete set null,
  player_home_id         uuid references public.player_homes(id) on delete set null,
  room_kind              text not null check (room_kind in ('bedroom', 'sofa')),
  tier                   text not null default 'cosy' check (tier in ('basic', 'cosy', 'boutique')),
  furnish_cost           numeric(10,2) not null default 0,
  price                  numeric(8,2) not null check (price > 0),
  cleaning               text not null default 'cleaner' check (cleaning in ('diy', 'cleaner', 'cohost')),
  parties                boolean not null default false,
  min_nights             integer not null default 1 check (min_nights between 1 and 3),
  status                 text not null default 'draft' check (status in ('draft', 'listed', 'paused', 'frozen', 'closed')),
  permission             text not null check (permission in ('owner', 'none', 'pending', 'approved', 'refused')),
  permission_asked_week  integer,
  permission_rent_uplift numeric(8,2) not null default 0,
  ask_halved             boolean not null default false,
  strikes                integer not null default 0,
  quiet_doubling         boolean not null default false,
  eviction_week          integer,
  references_until_week  integer,
  listed_week            integer not null,
  boost_until_week       integer,
  texts_used             jsonb not null default '[]',
  created_at             timestamptz not null default now(),
  closed_at              timestamptz
);
-- One listing that isn't closed per player.
create unique index staybnb_one_open on public.staybnb_listings (user_id) where status <> 'closed';

create table public.staybnb_stays (
  id            uuid primary key default gen_random_uuid(),
  listing_id    uuid not null references public.staybnb_listings(id) on delete cascade,
  user_id       uuid not null references public.profiles(user_id) on delete cascade,
  guest         jsonb not null,
  start_week    integer not null,
  start_day     integer not null check (start_day between 0 and 6),
  nights        integer not null check (nights between 1 and 14),
  price         numeric(8,2) not null,
  booked_week   integer not null,
  status        text not null default 'upcoming'
                check (status in ('upcoming', 'staying', 'completed', 'cancelled_guest', 'cancelled_host')),
  text_effects  jsonb not null default '{}',
  cancel_fee    numeric(8,2) not null default 0,
  review_stars  numeric(2,1),
  review_text   text,
  created_at    timestamptz not null default now()
);
create index staybnb_stays_listing_week on public.staybnb_stays (listing_id, start_week);

create table public.staybnb_weeks (
  listing_id  uuid not null references public.staybnb_listings(id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  week        integer not null,
  nights      integer not null default 0,
  revenue     numeric(10,2) not null default 0,
  fee         numeric(10,2) not null default 0,
  cohost      numeric(10,2) not null default 0,
  cleaning    numeric(10,2) not null default 0,
  supplies    numeric(10,2) not null default 0,
  damage      numeric(10,2) not null default 0,
  net         numeric(10,2) not null default 0,
  sanity      integer not null default 0,
  reviews     jsonb not null default '[]',
  created_at  timestamptz not null default now(),
  primary key (listing_id, week)
);

alter table public.staybnb_listings enable row level security;
alter table public.staybnb_stays enable row level security;
alter table public.staybnb_weeks enable row level security;

-- Running a business week by week (app/game/business.py). See migrations/20261231999990_business_runs.sql.
create table public.business_runs (
  user_asset_id  uuid primary key references public.user_assets(id) on delete cascade,
  user_id        uuid not null references public.profiles(user_id) on delete cascade,
  plan           jsonb not null default '{}',
  reputation     numeric(5,2) not null default 50,
  next_fx        jsonb not null default '{}',
  texts_used     jsonb not null default '[]',
  since_week     integer not null,
  updated_at     timestamptz not null default now()
);
create index business_runs_user on public.business_runs (user_id);

create table public.business_weeks (
  user_asset_id  uuid not null references public.user_assets(id) on delete cascade,
  user_id        uuid not null references public.profiles(user_id) on delete cascade,
  week           integer not null,
  name           text not null,
  revenue        numeric(12,2) not null default 0,
  goods          numeric(12,2) not null default 0,
  waste          numeric(12,2) not null default 0,
  wages          numeric(12,2) not null default 0,
  overheads      numeric(12,2) not null default 0,
  marketing      numeric(12,2) not null default 0,
  events         numeric(12,2) not null default 0,
  profit         numeric(12,2) not null default 0,
  customers      integer not null default 0,
  lost           integer not null default 0,
  causes         jsonb not null default '[]',
  plan           jsonb not null default '{}',
  reputation     numeric(5,2) not null default 50,
  sanity         integer not null default 0,
  outlook        text,
  created_at     timestamptz not null default now(),
  primary key (user_asset_id, week)
);
create index business_weeks_user_week on public.business_weeks (user_id, week);

alter table public.business_runs enable row level security;
alter table public.business_weeks enable row level security;

-- Money realism (gigs, item running costs & leasing, friend loans). See migrations/20261125000000_money_realism.sql.
-- --- Gigs ---------------------------------------------------------------------------
alter table public.job_market add column if not exists kind text not null default 'job';
alter table public.job_market add column if not exists weekly_pay numeric(12,2) not null default 0;
alter table public.job_market add column if not exists hours_per_week integer;
alter table public.job_market add column if not exists sanity_per_week integer not null default 0;
alter table public.jobs add column if not exists kind text not null default 'job';
alter table public.jobs add column if not exists weekly_pay numeric(12,2) not null default 0;
-- Careers (app/game/careers.py): months of experience earned on this job, and its industry.
alter table public.jobs add column if not exists months_worked integer not null default 0;
alter table public.jobs add column if not exists industry text;
alter table public.jobs add column if not exists sanity_per_week integer not null default 0;
-- Where a real employer is from (migration 20261222000000_brand_jobs.sql): kenya | global; null = fictional.
alter table public.job_market add column if not exists brand_region text
  check (brand_region is null or brand_region in ('kenya', 'global'));
do $$ begin
  alter table public.job_market add constraint job_market_kind_check check (kind in ('job', 'gig'));
exception when duplicate_object then null; end $$;
do $$ begin
  alter table public.jobs add constraint jobs_kind_check check (kind in ('job', 'gig'));
exception when duplicate_object then null; end $$;
-- Gigs have no annual salary (they pay weekly_pay).
alter table public.job_market drop constraint if exists job_market_salary_check;
alter table public.job_market add constraint job_market_salary_check check (salary > 0 or kind = 'gig');
-- --- Lifestyle items: running costs, depreciation, leasing -------------------------
alter table public.liability_items add column if not exists depreciation_rate numeric(5,4) not null default 0.125;  -- per year
alter table public.liability_items add column if not exists costs jsonb not null default '[]';                       -- [{"label","monthly"}]
alter table public.liability_items add column if not exists service_cost numeric(12,2) not null default 0;
alter table public.liability_items add column if not exists service_every_months integer not null default 0;
alter table public.liability_items add column if not exists lease_income numeric(12,2) not null default 0;           -- monthly, fully booked
alter table public.liability_items add column if not exists lease_label text;
alter table public.liability_items add column if not exists lease_wear numeric(5,4) not null default 0;              -- extra depreciation a year while leased
alter table public.player_liabilities add column if not exists is_leased boolean not null default false;
alter table public.player_liabilities add column if not exists leased_since timestamptz;
-- --- Assets: game months held (property and businesses grow on game months) -------
alter table public.user_assets add column if not exists months_held integer not null default 0;
-- --- Friend loans (P2P) -------------------------------------------------------------
alter table public.p2p_loans add column if not exists offered_to uuid references public.profiles(user_id) on delete cascade;
alter table public.p2p_loans add column if not exists requested boolean not null default false;
alter table public.p2p_loans add column if not exists rate_basis text not null default 'total';   -- older loans: flat total %
alter table public.p2p_loans add column if not exists payments_made integer not null default 0;
alter table public.p2p_loans add column if not exists payments_missed integer not null default 0;
alter table public.p2p_loans alter column rate_basis set default 'annual';
alter table public.p2p_loans drop constraint if exists p2p_loans_status_check;
alter table public.p2p_loans add constraint p2p_loans_status_check
  check (status in ('requested', 'pending', 'active', 'completed', 'cancelled', 'declined', 'defaulted'));
create index if not exists p2p_loans_offered_to_idx on public.p2p_loans (offered_to) where status in ('pending', 'requested');

-- Squads. See migrations/20261124000000_squads.sql.
create table public.squads (
  id             uuid primary key default gen_random_uuid(),
  name           text not null check (char_length(name) between 2 and 24),
  emoji          text not null default '🔥',
  code           text not null unique,
  owner_id       uuid references public.profiles(user_id) on delete set null,
  created_at     timestamptz not null default now(),
  settled_week   date not null,                         -- Monday of the last week whose MVP was decided
  goal_hit_week  date not null default '2000-01-03',    -- Monday of the last week the squad goal was hit
  streak         integer not null default 0,            -- consecutive weeks the goal was hit
  last_mvp       jsonb,                                 -- {user_id, username, growth, week_start}
  goal_type       text not null default 'net_worth',    -- the owner's pick: net_worth | income, from goal_level_from on
  goal_type_prev  text not null default 'net_worth',    -- the goal before goal_level_from
  goal_level      text not null default 'steady',       -- how hard: chill | steady | grind, from goal_level_from on
  goal_level_prev text not null default 'steady',       -- the level before goal_level_from
  goal_level_from date not null default '2000-01-03',   -- Monday the pick starts (always a week ahead)
  constraint squads_goal_level_check
    check (goal_level in ('chill', 'steady', 'grind') and goal_level_prev in ('chill', 'steady', 'grind')
           and goal_type in ('net_worth', 'income') and goal_type_prev in ('net_worth', 'income'))
);

create table public.squad_members (
  user_id    uuid primary key references public.profiles(user_id) on delete cascade,
  squad_id   uuid not null references public.squads(id) on delete cascade,
  role       text not null default 'member' check (role in ('owner', 'member')),
  joined_at  timestamptz not null default now()
);
create index squad_members_squad_idx on public.squad_members (squad_id);

-- At most 8 members, enforced in the database so two people joining at once
-- can't make it 9.
create or replace function public.squad_members_limit() returns trigger
language plpgsql as $$
begin
  perform 1 from public.squads where id = new.squad_id for update;
  if (select count(*) from public.squad_members where squad_id = new.squad_id) >= 8 then
    raise exception 'SQUAD_FULL' using errcode = 'P0001';
  end if;
  return new;
end $$;
drop trigger if exists squad_members_limit on public.squad_members;
create trigger squad_members_limit before insert on public.squad_members
  for each row execute function public.squad_members_limit();

create table public.squad_member_weeks (
  squad_id         uuid not null references public.squads(id) on delete cascade,
  user_id          uuid not null references public.profiles(user_id) on delete cascade,
  week_start       date not null,
  start_net_worth  numeric(14,2) not null default 0,
  start_income     numeric(14,2),                 -- monthly income when the week began (the income goal)
  end_net_worth    numeric(14,2),                 -- net worth at their last finished game week of the week (MVP is judged on it)
  weeks_played     integer not null default 0,
  primary key (squad_id, user_id, week_start)
);
create index squad_member_weeks_user_idx on public.squad_member_weeks (user_id, week_start);

-- Squad-goal payouts, once per player per calendar week. No FK to squads: it must outlive an
-- emptied (deleted) squad, or leave -> re-create -> replay pays out again.
-- Player activity: the timeline on a player's profile. Server-only.
create table public.player_activity (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references public.profiles(user_id) on delete cascade,
  kind       text not null,
  emoji      text,
  text       text not null,
  item_name  text,
  amount     numeric,
  profit     numeric,
  created_at timestamptz not null default now()
);
create index player_activity_user_idx on public.player_activity (user_id, created_at desc);
alter table public.player_activity enable row level security;

-- Showroom: wishlists, first-seen weeks and deals (app/game/showroom.py). Server-only.
create table public.showroom_wishlist (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  kind        text not null check (kind in ('home', 'business', 'item')),
  item_id     text not null,
  added_at    timestamptz not null default now(),
  notified_at timestamptz,
  unique (user_id, kind, item_id)
);
create index showroom_wishlist_user_idx on public.showroom_wishlist (user_id);
alter table public.showroom_wishlist enable row level security;

create table public.showroom_seen (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null references public.profiles(user_id) on delete cascade,
  life_number     integer not null default 1,
  kind            text not null check (kind in ('home', 'business', 'item')),
  item_id         text not null,
  first_seen_week integer not null,
  price           numeric not null,
  seen_at         timestamptz not null default now(),
  unique (user_id, life_number, kind, item_id)
);
create index showroom_seen_user_idx on public.showroom_seen (user_id, life_number);
alter table public.showroom_seen enable row level security;

create table public.showroom_deals (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid not null references public.profiles(user_id) on delete cascade,
  life_number       integer not null default 1,
  window_start_week integer not null,
  ends_week         integer not null,
  kind              text not null check (kind in ('home', 'item')),
  item_id           text not null,
  discount_pct      numeric not null check (discount_pct > 0 and discount_pct < 0.5),
  label             text,
  emoji             text,
  created_at        timestamptz not null default now(),
  redeemed_at       timestamptz,
  saving            numeric,
  unique (user_id, life_number, kind, item_id)
);
create index showroom_deals_window_idx on public.showroom_deals (user_id, life_number, window_start_week);
alter table public.showroom_deals enable row level security;

create table public.squad_rewards (
  user_id    uuid not null references public.profiles(user_id) on delete cascade,
  week_start date not null,
  squad_id   uuid,
  created_at timestamptz not null default now(),
  primary key (user_id, week_start)
);

create table public.squad_feed (
  id          uuid primary key default gen_random_uuid(),
  squad_id    uuid not null references public.squads(id) on delete cascade,
  user_id     uuid references public.profiles(user_id) on delete set null,  -- null for squad-wide posts
  kind        text not null,
  emoji       text not null,
  body        text not null,
  created_at  timestamptz not null default now()
);
create index squad_feed_squad_idx on public.squad_feed (squad_id, created_at desc);

create table public.squad_reactions (
  feed_id     uuid not null references public.squad_feed(id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  emoji       text not null,
  created_at  timestamptz not null default now(),
  primary key (feed_id, user_id)
);

-- =============================================================================
-- Functions
-- =============================================================================

-- Who still has to be asked. No policies: only the server reads it ("this name is someone's email" is private).
create table if not exists public.username_prompts (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  reason      text not null check (reason in ('new', 'email', 'taken')),   -- made up by us, from their email, or theirs with digits added
  created_at  timestamptz not null default now(),
  answered_at timestamptz
);
alter table public.username_prompts enable row level security;
revoke all on public.username_prompts from anon, authenticated;
grant select, insert, update, delete on public.username_prompts to service_role;

-- Made-up names nobody has. Fewer than asked for if the dice repeat themselves.
create or replace function public.suggest_usernames(p_count integer default 6)
 returns setof text
 language sql
 volatile
 security definer
 set search_path to ''
as $function$
  with words as (
    select array['Lucky','Bold','Calm','Swift','Sunny','Clever','Brave','Mellow','Golden','Quiet','Witty','Zesty',
                 'Cosmic','Velvet','Rapid','Humble','Jolly','Nimble','Steady','Bright','Wild','Cool','Royal','Smooth'] as a,
           array['Mango','Falcon','Tiger','Comet','Panda','Otter','Maple','Pepper','Rocket','Lemon','Koala','Raven',
                 'Cobra','Biscuit','Zebra','Coconut','Puma','Waffle','Gecko','Cactus','Dolphin','Ginger','Lynx','Peach'] as b
  ), made as materialized (
    select a[1 + floor(random() * 24)::int] || b[1 + floor(random() * 24)::int] || (100 + floor(random() * 900))::int::text as name
      from words, generate_series(1, greatest(1, least(p_count, 20)) * 3)
  )
  select distinct m.name from made m
   where not exists (select 1 from public.profiles p where p.username = m.name)
   limit greatest(1, least(p_count, 20));
$function$;
revoke execute on function public.suggest_usernames(integer) from public, anon, authenticated;
grant execute on function public.suggest_usernames(integer) to service_role;

-- The label for a net worth: the same names as the app (Adulting/lib/wealthLevels.ts).
create or replace function public.wealth_level_for(p_net_worth numeric)
 returns text
 language sql
 immutable
 set search_path to ''
as $function$
  select case
    when p_net_worth >= 10000000000 then 'Generational Wealth'
    when p_net_worth >= 1000000000 then 'Billionaire'
    when p_net_worth >= 100000000 then 'Centimillionaire'
    when p_net_worth >= 10000000 then 'Multi-millionaire'
    when p_net_worth >= 1000000 then 'Millionaire'
    when p_net_worth >= 500000 then 'Halfway to a Million'
    when p_net_worth >= 250000 then 'Quarter-Millionaire'
    when p_net_worth >= 100000 then 'Six-Figure Saver'
    when p_net_worth >= 50000 then 'Index Fund Enjoyer'
    when p_net_worth >= 15000 then 'Getting Comfortable'
    when p_net_worth >= 5000 then 'Emergency Fund Haver'
    when p_net_worth >= 1000 then 'Paycheck to Paycheck'
    when p_net_worth >= 0 then 'Broke Intern'
    when p_net_worth >= -25000 then 'In the Red'
    when p_net_worth is null then 'Broke Intern'
    else 'Drowning'
  end;
$function$;
revoke execute on function public.wealth_level_for(numeric) from public, anon, authenticated;

-- The label follows the net worth, whoever saves it.
create or replace function public.set_wealth_level()
 returns trigger
 language plpgsql
 security definer
 set search_path to ''
as $function$
begin
  new.wealth_level := public.wealth_level_for(new.net_worth);
  return new;
end $function$;
revoke execute on function public.set_wealth_level() from public, anon, authenticated;

drop trigger if exists profiles_wealth_level on public.profiles;
create trigger profiles_wealth_level
  before insert or update of net_worth, wealth_level on public.profiles
  for each row execute function public.set_wealth_level();

-- Sign-up. Same as before apart from the name.
create or replace function public.handle_new_user()
 returns trigger
 language plpgsql
 security definer
 set search_path to ''
as $function$
declare
  v_username text;
  v_ask      boolean := false;
  v_avatar   text;
  -- Starting cash for a new player. Tune to taste.
  c_starting_balance constant numeric := 5000;
begin
  -- Only an app that hasn't updated yet sends a name.
  v_username := left(regexp_replace(coalesce(new.raw_user_meta_data ->> 'username', ''), '[^A-Za-z0-9_.]', '', 'g'), 50);
  if char_length(v_username) < 3 or exists (select 1 from public.profiles where username = v_username) then
    v_ask := true;
    v_username := coalesce(
      (select s from public.suggest_usernames(1) s limit 1),
      'player' || left(replace(gen_random_uuid()::text, '-', ''), 12)
    );
  end if;

  -- Google sign-in sends the account's photo; any other address is dropped.
  v_avatar := new.raw_user_meta_data ->> 'avatar_url';
  if v_avatar is not null
     and v_avatar !~ '^https://([a-z0-9-]+\.)*googleusercontent\.com/[^@\s]*$' then
    v_avatar := null;
  end if;

  -- Their cash is all they have, so it's their net worth too.
  insert into public.profiles (user_id, username, profile_picture_url, net_worth)
  values (new.id, v_username, v_avatar, c_starting_balance);

  if v_ask then
    insert into public.username_prompts (user_id, reason) values (new.id, 'new') on conflict do nothing;
  end if;

  insert into public.user_balances (user_id, current_balance)
  values (new.id, c_starting_balance);

  insert into public.transactions (user_id, type, category, amount, description)
  values (new.id, 'income', 'starting_balance', c_starting_balance, 'Starting cash');

  -- Every player is on game time from the start (week 1, a day's weeks ready to play).
  insert into public.player_game_clock (user_id) values (new.id) on conflict do nothing;

  return new;
end $function$;
revoke execute on function public.handle_new_user() from public, anon, authenticated;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- The ONLY way money moves. Positive amount = credit, negative = debit.
-- Atomic (single UPDATE with a guard), never overdraws, always logs.
create or replace function public.adjust_balance(
  p_user_id  uuid,
  p_amount   numeric,
  p_reason   text,
  p_category text default 'balance_adjustment'
) returns numeric
language plpgsql
security definer set search_path = public
as $$
declare
  v_new numeric;
begin
  if p_amount is null or p_amount = 0 then
    raise exception 'Amount must be non-zero';
  end if;

  insert into user_balances (user_id, current_balance)
  values (p_user_id, 0)
  on conflict (user_id) do nothing;

  update user_balances
     set current_balance = current_balance + p_amount
   where user_id = p_user_id
     and (p_amount > 0 or current_balance + p_amount >= 0)
  returning current_balance into v_new;

  if v_new is null then
    raise exception 'Insufficient funds' using errcode = 'P0001';
  end if;

  insert into transactions (user_id, type, category, amount, description)
  values (p_user_id,
          case when p_amount > 0 then 'income' else 'expense' end,
          coalesce(p_category, 'balance_adjustment'),
          abs(p_amount),
          p_reason);

  return v_new;
end $$;

-- Atomic sanity change, clamped to 0..100. Returns the new value.
create or replace function public.adjust_sanity(p_user_id uuid, p_delta integer)
returns integer
language sql
security definer set search_path = public
as $$
  update profiles
     set sanity = greatest(0, least(100, sanity + p_delta))
   where user_id = p_user_id
  returning sanity;
$$;

create or replace function public.get_top_players(limit_count integer default 5)
returns table (id uuid, user_id uuid, username text, net_worth numeric, profile_picture_url text)
language sql stable
security definer set search_path = public
as $$
  select p.id, p.user_id, p.username, p.net_worth, p.profile_picture_url
    from profiles p
   order by p.net_worth desc
   limit greatest(1, least(limit_count, 100));
$$;

create or replace function public.start_integrated_mission(p_player_id uuid, p_mission_id uuid)
returns uuid
language plpgsql
security definer set search_path = public
as $$
declare
  v_id      uuid;
  v_mission integrated_missions%rowtype;
  v_profile profiles%rowtype;
begin
  select * into v_mission from integrated_missions where id = p_mission_id;
  if not found then
    raise exception 'Mission not found: %', p_mission_id;
  end if;

  select * into v_profile from profiles where user_id = p_player_id;
  if not found then
    raise exception 'Player not found: %', p_player_id;
  end if;

  insert into player_mission_progress (player_id, mission_id, is_active, current_month,
                                       constraints_applied, game_state_snapshot)
  values (
    p_player_id, p_mission_id, true, 1,
    jsonb_build_object(
      'income_multiplier',       v_mission.income_multiplier,
      'expense_multiplier',      v_mission.expense_multiplier,
      'can_change_job',          v_mission.can_change_job,
      'can_buy_assets',          v_mission.can_buy_assets,
      'can_take_loans',          v_mission.can_take_loans,
      'can_rent_property',       v_mission.can_rent_property,
      'can_sell_assets',         v_mission.can_sell_assets,
      'can_buy_lifestyle_items', v_mission.can_buy_lifestyle_items,
      'allowed_asset_types',     v_mission.allowed_asset_types,
      'max_loan_amount',         v_mission.max_loan_amount,
      'allowed_loan_types',      v_mission.allowed_loan_types,
      'max_monthly_spending',    v_mission.max_monthly_spending
    ),
    jsonb_build_object(
      'net_worth',      v_profile.net_worth,
      'monthly_income', v_profile.monthly_income,
      'credit_score',   v_profile.credit_score,
      'started_at',     now()
    )
  )
  returning id into v_id;   -- unique index rejects a second active mission

  insert into player_mission_success_tracking (player_mission_id, criteria_id, current_value, is_met)
  select v_id, sc.id,
         case sc.metric
           when 'net_worth'      then v_profile.net_worth
           when 'monthly_income' then v_profile.monthly_income
           when 'credit_score'   then v_profile.credit_score
           else 0
         end,
         false
    from mission_success_criteria sc
   where sc.mission_id = p_mission_id;

  return v_id;
end $$;

-- Server-only functions: never callable with the anon/authenticated key.
revoke execute on function public.adjust_balance(uuid, numeric, text, text)   from public, anon, authenticated;
revoke execute on function public.adjust_sanity(uuid, integer)                from public, anon, authenticated;
revoke execute on function public.start_integrated_mission(uuid, uuid)        from public, anon, authenticated;
revoke execute on function public.handle_new_user()                           from public, anon, authenticated;
grant  execute on function public.adjust_balance(uuid, numeric, text, text)   to service_role;
grant  execute on function public.adjust_sanity(uuid, integer)                to service_role;
grant  execute on function public.start_integrated_mission(uuid, uuid)        to service_role;
grant  execute on function public.get_top_players(integer)                    to anon, authenticated, service_role;

-- =============================================================================
-- The market on game time (app/game/market.py): each player's own prices.
-- =============================================================================
alter table public.assets add column if not exists annual_drift numeric(6,4);
alter table public.assets add column if not exists annual_volatility numeric(6,4);
-- Funds tab grouping (Index funds, Mutual funds, Specialist funds, Hedge funds).
alter table public.assets add column if not exists subcategory text;
-- Fund income per unit needs cents and fractions of cents (migration 20261218000000_dividends_and_growth.sql).
alter table public.assets alter column monthly_income type numeric(14,4);


create table public.player_market_prices (
  user_id    uuid not null references public.profiles(user_id) on delete cascade,
  asset_id   text not null references public.assets(id) on delete cascade,
  price      numeric(18,2) not null check (price > 0),
  prev_price numeric(18,2),
  week       integer not null default 0,
  updated_at timestamptz not null default now(),
  primary key (user_id, asset_id)
);

create table public.player_market_events (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references public.profiles(user_id) on delete cascade,
  week       integer not null,
  kind       text not null,
  emoji      text,
  title      text not null,
  body       text,
  shock_pct  numeric(6,1),
  assets     text[] not null default '{}',
  created_at timestamptz not null default now()
);
create index player_market_events_user_week_idx on public.player_market_events (user_id, week desc);


-- =============================================================================
-- Row Level Security
-- =============================================================================
-- RLS on everywhere. No policy = no access for anon/authenticated
-- (the Flask backend's service_role key bypasses RLS).
do $$
declare t record;
begin
  for t in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table public.%I enable row level security', t.tablename);
  end loop;
end $$;

-- Catalogue / reference data: readable by any signed-in player.
create policy "catalogue read" on public.assets                   for select to anon, authenticated using (true);
create policy "catalogue read" on public.job_market               for select to authenticated using (true);
create policy "catalogue read" on public.courses                  for select to authenticated using (true);
create policy "catalogue read" on public.rental_properties        for select to authenticated using (true);
create policy "catalogue read" on public.home_listings            for select to authenticated using (true);
create policy "catalogue read" on public.liability_items          for select to authenticated using (true);
create policy "catalogue read" on public.life_events              for select to authenticated using (true);
create policy "catalogue read" on public.life_event_choices       for select to authenticated using (true);
create policy "catalogue read" on public.integrated_missions      for select to authenticated using (true);
create policy "catalogue read" on public.mission_decision_points  for select to authenticated using (true);
create policy "catalogue read" on public.mission_decision_options for select to authenticated using (true);
create policy "catalogue read" on public.mission_success_criteria for select to authenticated using (true);
create policy "catalogue read" on public.mission_story_events     for select to authenticated using (true);
create policy "catalogue read" on public.mentors                  for select to authenticated using (true);
create policy "catalogue read" on public.market_news              for select to authenticated using (true);
create policy "catalogue read" on public.bank_loans               for select to authenticated using (borrower_id is null or borrower_id = auth.uid());

-- Profiles: public game stats are readable, private columns are not.
create policy "profiles readable" on public.profiles for select to authenticated using (true);
create policy "own push token"    on public.profiles for update to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());
revoke select, insert, update, delete on public.profiles from anon, authenticated;
grant select (id, user_id, username, net_worth, monthly_income, credit_score, wealth_level,
              experience_points, profile_picture_url, trading_profits, sanity,
              has_completed_onboarding, created_at)
  on public.profiles to authenticated;
-- The app writes its own Expo push token directly; nothing else.
grant update (expo_push_token, push_token_updated_at) on public.profiles to authenticated;

-- Social graph: readable (follower lists, counts). Writes go through the API.
create policy "follows readable" on public.user_follows for select to authenticated using (true);

-- Chat: participants can read; only the recipient can flip status to 'read'.
create policy "chat participants read" on public.chat_messages for select to authenticated
  using (auth.uid() in (sender_id, recipient_id));
create policy "chat recipient marks read" on public.chat_messages for update to authenticated
  using (recipient_id = auth.uid()) with check (recipient_id = auth.uid());
revoke update on public.chat_messages from anon, authenticated;
grant update (status) on public.chat_messages to authenticated;
-- Reactions go through the server only (POST /api/chat/react/ → chat_react).
create or replace function public.chat_react(p_message uuid, p_user uuid, p_emoji text)
returns jsonb language sql security definer set search_path = public as $$
  update public.chat_messages
     set reactions = case when p_emoji is null then reactions - p_user::text
                          else reactions || jsonb_build_object(p_user::text, p_emoji) end
   where id = p_message
  returning reactions;
$$;
revoke all on function public.chat_react(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.chat_react(uuid, uuid, text) to service_role;

-- Own data (read-only from the app).
create policy "own life events" on public.user_life_events for select to authenticated using (user_id = auth.uid());
create policy "own notifications" on public.notifications for select to authenticated using (user_id = auth.uid());

-- =============================================================================
-- Realtime (the app subscribes to these)
-- =============================================================================
alter publication supabase_realtime add table public.chat_messages;
alter publication supabase_realtime add table public.assets;

-- =============================================================================
-- Storage: avatars bucket (profile pictures)
-- =============================================================================
insert into storage.buckets (id, name, public)
values ('avatars', 'avatars', true)
on conflict (id) do nothing;

create policy "avatars public read" on storage.objects for select
  using (bucket_id = 'avatars');
create policy "avatars owner write" on storage.objects for insert to authenticated
  with check (bucket_id = 'avatars' and auth.uid()::text = (storage.foldername(name))[1]);
create policy "avatars owner update" on storage.objects for update to authenticated
  using (bucket_id = 'avatars' and auth.uid()::text = (storage.foldername(name))[1]);
create policy "avatars owner delete" on storage.objects for delete to authenticated
  using (bucket_id = 'avatars' and auth.uid()::text = (storage.foldername(name))[1]);

-- Founding Testers and website enquiries (migration 20261231990000) ---------------------------
create sequence if not exists public.founding_tester_seq;

create or replace function public.assign_founding_tester()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
declare
  v_no bigint;
begin
  if new.founding_tester_no is null then
    v_no := nextval('public.founding_tester_seq');
    if v_no <= 1000 then
      new.founding_tester_no := v_no;
    end if;
  end if;
  return new;
end $$;

drop trigger if exists profiles_founding_tester on public.profiles;
create trigger profiles_founding_tester
  before insert on public.profiles
  for each row execute function public.assign_founding_tester();

revoke execute on function public.assign_founding_tester() from public, anon, authenticated;

-- Website enquiries (pilots, partnerships, advisors). Written by the server only.
create table if not exists public.partner_enquiries (
  id           uuid primary key default gen_random_uuid(),
  kind         text not null default 'pilot' check (kind in ('pilot', 'partner', 'advisor', 'ios', 'other')),
  name         text not null check (char_length(name) between 2 and 120),
  email        text not null check (char_length(email) between 5 and 200),
  organisation text check (char_length(organisation) <= 200),
  role         text check (char_length(role) <= 120),
  message      text check (char_length(message) <= 4000),
  handled      boolean not null default false,
  created_at   timestamptz not null default now()
);
create index if not exists partner_enquiries_created_idx on public.partner_enquiries (created_at desc);
alter table public.partner_enquiries enable row level security;   -- no policies: only the server's service key reads or writes

-- Founding Testers: feedback and the money quiz (migration 20261231995000) -------------------------
create table if not exists public.tester_feedback (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references auth.users(id) on delete cascade,
  kind           text not null constraint tester_feedback_kind_check check (kind in ('bug', 'confusing', 'idea', 'love', 'challenge')),
  message        text not null check (char_length(message) between 3 and 4000),
  screen         text check (char_length(screen) <= 200),
  app_version    text check (char_length(app_version) <= 60),
  platform       text check (char_length(platform) <= 60),
  device         text check (char_length(device) <= 120),
  screenshot     text check (char_length(screenshot) <= 300),   -- path in the private `feedback` bucket
  challenge      text check (char_length(challenge) <= 40),     -- Builder Challenge id (migration 20261231996000)
  score          smallint check (score between 0 and 3),        -- the team's rating, for the shortlist
  handled        boolean not null default false,
  created_at     timestamptz not null default now()
);
create index if not exists tester_feedback_created_idx on public.tester_feedback (created_at desc);
create index if not exists tester_feedback_user_idx on public.tester_feedback (user_id, created_at desc);
alter table public.tester_feedback enable row level security;

create table if not exists public.money_quiz_attempts (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users(id) on delete cascade,
  phase       text not null check (phase in ('pre', 'post')),
  answers     jsonb not null,               -- {question id: option index}
  score       integer not null check (score >= 0),
  out_of      integer not null check (out_of > 0),
  confidence  integer check (confidence between 1 and 5),
  game_week   integer,                      -- the player's game week when they took it
  created_at  timestamptz not null default now(),
  unique (user_id, phase)
);
alter table public.money_quiz_attempts enable row level security;

create table if not exists public.money_quiz_invites (
  user_id  uuid not null references auth.users(id) on delete cascade,
  phase    text not null check (phase in ('pre', 'post')),
  sent_at  timestamptz not null default now(),
  primary key (user_id, phase)
);
alter table public.money_quiz_invites enable row level security;

-- Screenshots: private. Players upload into their own folder; nobody but the server can read them.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('feedback', 'feedback', false, 5242880, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do nothing;

drop policy if exists "feedback owner write" on storage.objects;
create policy "feedback owner write" on storage.objects for insert to authenticated
  with check (bucket_id = 'feedback' and auth.uid()::text = (storage.foldername(name))[1]);

-- Build with us: Founding Team recruitment (migration 20261231996000) ------------------------------
create table if not exists public.tester_profiles (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  heard_from  text check (heard_from in ('tiktok', 'instagram', 'x', 'linkedin', 'facebook', 'whatsapp',
                                         'friend', 'campus', 'job_site', 'other')),
  role        text check (role in ('qa_playtester', 'eng_intern', 'eng_junior', 'design_intern',
                                   'design_junior', 'finance')),
  status      text check (status in ('student', 'graduate')),
  course      text check (char_length(course) <= 120),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index if not exists tester_profiles_role_idx on public.tester_profiles (role) where role is not null;
alter table public.tester_profiles enable row level security;

create index if not exists tester_feedback_unscored_idx on public.tester_feedback (created_at) where score is null;

-- Points: each feedback score point x3, each challenge done x2, each day played x1 (up to 30),
-- each question gained between the two quizzes x1.
create or replace view public.volunteer_contributors as
select
  p.user_id,
  p.username,
  tp.heard_from,
  coalesce(f.sent, 0)        as feedback_sent,
  coalesce(f.unscored, 0)    as feedback_unscored,
  coalesce(f.score, 0)       as feedback_score,
  coalesce(f.challenges, 0)  as challenges_done,
  coalesce(w.days, 0)        as days_played,
  coalesce(w.weeks, 0)       as weeks_played,
  pre.score                  as quiz_before,
  post.score                 as quiz_after,
  coalesce(f.score, 0) * 3 + coalesce(f.challenges, 0) * 2 + least(coalesce(w.days, 0), 30)
    + greatest(coalesce(post.score - pre.score, 0), 0) as points
from public.profiles p
left join public.tester_profiles tp on tp.user_id = p.user_id
left join lateral (
  select count(*) as sent, count(*) filter (where score is null) as unscored,
         sum(score) as score, count(distinct challenge) as challenges
  from public.tester_feedback where user_id = p.user_id
) f on true
left join lateral (
  select count(distinct (completed_at at time zone 'Africa/Nairobi')::date) as days, count(*) as weeks
  from public.player_weeks where user_id = p.user_id and status = 'completed'
) w on true
left join public.money_quiz_attempts pre on pre.user_id = p.user_id and pre.phase = 'pre'
left join public.money_quiz_attempts post on post.user_id = p.user_id and post.phase = 'post'
where coalesce(f.sent, 0) > 0 or coalesce(w.weeks, 0) > 0
order by points desc;

revoke all on public.volunteer_contributors from anon, authenticated;

-- Cohorts (20261231999000_cohorts.sql)
create table if not exists public.cohorts (
  code         text primary key check (code ~ '^[A-Z0-9][A-Z0-9-]{2,23}$'),
  name         text not null check (char_length(name) <= 120),
  institution  text not null check (char_length(institution) <= 120),
  contact      text check (char_length(contact) <= 200),     -- the staff contact, for your records
  starts_on    date,
  ends_on      date,                                          -- no new joins after this day
  active       boolean not null default true,
  created_at   timestamptz not null default now()
);
alter table public.cohorts enable row level security;

alter table public.tester_profiles add column if not exists cohort_code text
  references public.cohorts(code) on update cascade on delete set null;
alter table public.tester_profiles add column if not exists cohort_joined_at timestamptz;
create index if not exists tester_profiles_cohort_idx on public.tester_profiles (cohort_code) where cohort_code is not null;

create table if not exists public.money_quiz_key (
  id         text primary key,
  position   smallint not null,
  topic      text not null,
  answer     smallint not null,      -- index of the right option
  dont_know  smallint not null       -- index of "I don't know"
);
alter table public.money_quiz_key enable row level security;
insert into public.money_quiz_key (id, position, topic, answer, dont_know) values
  ('compound',  1, 'Saving',    0, 3),
  ('inflation', 2, 'Inflation', 2, 3),
  ('diversify', 3, 'Investing', 1, 2),
  ('loan_rate', 4, 'Borrowing', 1, 3),
  ('credit',    5, 'Credit',    0, 3),
  ('emergency', 6, 'Planning',  0, 3),
  ('true_cost', 7, 'Spending',  1, 3)
on conflict (id) do update set position = excluded.position, topic = excluded.topic,
  answer = excluded.answer, dont_know = excluded.dont_know;

-- One row per cohort.
create or replace view public.cohort_report as
with m as (
  select tp.cohort_code, tp.user_id, tp.cohort_joined_at,
         pre.score as pre_score, post.score as post_score, pre.out_of,
         pre.confidence as pre_conf, post.confidence as post_conf,
         (pre.created_at >= tp.cohort_joined_at - interval '7 days') as baseline,
         w.weeks, w.days, w.last_played, f.sent as feedback_sent
  from public.tester_profiles tp
  left join public.money_quiz_attempts pre on pre.user_id = tp.user_id and pre.phase = 'pre'
  left join public.money_quiz_attempts post on post.user_id = tp.user_id and post.phase = 'post'
  left join lateral (
    select count(*) as weeks, count(distinct (completed_at at time zone 'Africa/Nairobi')::date) as days,
           max(completed_at) as last_played
    from public.player_weeks where user_id = tp.user_id and status = 'completed'
  ) w on true
  left join lateral (select count(*) as sent from public.tester_feedback where user_id = tp.user_id) f on true
  where tp.cohort_code is not null
)
select
  c.code, c.name, c.institution, c.starts_on, c.ends_on, c.active,
  count(m.user_id)                                                        as members,
  count(m.user_id) filter (where m.weeks > 0)                             as played,
  count(m.user_id) filter (where m.last_played > now() - interval '7 days') as active_last_7_days,
  round(avg(m.days), 1)                                                   as avg_days_played,
  count(m.user_id) filter (where m.pre_score is not null)                 as took_first_quiz,
  count(m.user_id) filter (where m.baseline)                              as true_baseline,
  count(m.user_id) filter (where m.baseline and m.post_score is not null) as completed_both,
  max(m.out_of)                                                           as quiz_out_of,
  round(avg(m.pre_score) filter (where m.baseline and m.post_score is not null), 2)  as avg_score_before,
  round(avg(m.post_score) filter (where m.baseline and m.post_score is not null), 2) as avg_score_after,
  round(avg(m.post_score - m.pre_score) filter (where m.baseline and m.post_score is not null), 2) as avg_gain,
  round(100.0 * count(m.user_id) filter (where m.baseline and m.post_score > m.pre_score)
        / nullif(count(m.user_id) filter (where m.baseline and m.post_score is not null), 0)) as pct_improved,
  round(avg(m.pre_conf) filter (where m.baseline and m.post_score is not null), 2)  as avg_confidence_before,
  round(avg(m.post_conf) filter (where m.baseline and m.post_score is not null), 2) as avg_confidence_after,
  coalesce(sum(m.feedback_sent), 0)                                       as feedback_sent
from public.cohorts c
left join m on m.cohort_code = c.code
group by c.code, c.name, c.institution, c.starts_on, c.ends_on, c.active
order by c.created_at desc;

-- One row per cohort and question: what students got right, and how often they said "I don't know",
-- before and after. Only students with a true baseline who took both quizzes.
create or replace view public.cohort_question_report as
select
  tp.cohort_code as code, k.position, k.id as question, k.topic,
  count(*) as students,
  round(100.0 * avg(case when (pre.answers ->> k.id)::int = k.answer then 1 else 0 end))     as pct_right_before,
  round(100.0 * avg(case when (post.answers ->> k.id)::int = k.answer then 1 else 0 end))    as pct_right_after,
  round(100.0 * avg(case when (pre.answers ->> k.id)::int = k.dont_know then 1 else 0 end))  as pct_dont_know_before,
  round(100.0 * avg(case when (post.answers ->> k.id)::int = k.dont_know then 1 else 0 end)) as pct_dont_know_after
from public.tester_profiles tp
join public.money_quiz_attempts pre on pre.user_id = tp.user_id and pre.phase = 'pre'
join public.money_quiz_attempts post on post.user_id = tp.user_id and post.phase = 'post'
cross join public.money_quiz_key k
where tp.cohort_code is not null
  and pre.created_at >= tp.cohort_joined_at - interval '7 days'
group by tp.cohort_code, k.position, k.id, k.topic
order by tp.cohort_code, k.position;

revoke all on public.cohort_report from anon, authenticated;
revoke all on public.cohort_question_report from anon, authenticated;


-- The Daily Money Question (app/game/daily_question.py): one question a day, the same for everyone.
-- The questions live in the server code (app/game/daily_bank); this stores the answers.

create table if not exists public.daily_question_answers (
  user_id      uuid not null references auth.users (id) on delete cascade,
  day          date not null,                    -- the player's local date (sets the question)
  number       int  not null,                    -- the question number, #1 on 2026-12-11
  question_id  text not null,
  choice       int  not null check (choice between 0 and 3),
  correct      boolean not null,
  created_at   timestamptz not null default now(),
  primary key (user_id, day)                     -- one answer per player per day
);
create index if not exists daily_question_answers_day_idx on public.daily_question_answers (day);
alter table public.daily_question_answers enable row level security;   -- server only (service role)

-- How everyone answered on a day: {"answered": n, "correct": n, "picks": {"0": n, "1": n, ...}}.
create or replace function public.daily_question_stats(p_day date)
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
  select jsonb_build_object(
    'answered', count(*),
    'correct',  count(*) filter (where correct),
    'picks',    coalesce((select jsonb_object_agg(choice::text, n)
                          from (select choice, count(*) as n from public.daily_question_answers
                                where day = p_day group by choice) c), '{}'::jsonb))
  from public.daily_question_answers
  where day = p_day;
$$;
revoke all on function public.daily_question_stats(date) from public, anon, authenticated;
grant execute on function public.daily_question_stats(date) to service_role;

-- Save an answer and pay its reward as one step.
create or replace function public.daily_question_answer(
  p_user uuid, p_day date, p_number int, p_question text, p_choice int, p_correct boolean, p_amount numeric, p_reason text
) returns numeric                                -- the new balance
language plpgsql
security definer
set search_path = public
as $$
begin
  -- A second answer to the same day stops here (the primary key), before any money moves.
  insert into daily_question_answers (user_id, day, number, question_id, choice, correct)
  values (p_user, p_day, p_number, p_question, p_choice, p_correct);
  -- If this fails, the answer above is undone with it.
  return adjust_balance(p_user, p_amount, p_reason, 'daily_question');
end $$;
revoke all on function public.daily_question_answer(uuid, date, int, text, int, boolean, numeric, text) from public, anon, authenticated;
grant execute on function public.daily_question_answer(uuid, date, int, text, int, boolean, numeric, text) to service_role;

-- For you: how each day's question went. A question almost nobody gets right may be badly worded;
-- one everybody gets right may be too easy.
create or replace view public.daily_question_results as
select day, number, question_id,
       count(*) as answered,
       round(100.0 * avg(case when correct then 1 else 0 end)) as pct_correct
from public.daily_question_answers
group by day, number, question_id
order by day desc;
revoke all on public.daily_question_results from anon, authenticated;

-- ---------------------------------------------------------------------------
-- Writes from the app's own keys (migration 20270105000000_lock_down_grants)
-- ---------------------------------------------------------------------------
-- anon and authenticated keep SELECT only (RLS picks the rows); the server writes as service_role.
-- The two things the app writes itself are column grants: profiles' push token, chat_messages.status.
revoke insert, update, delete, truncate, references, trigger on all tables in schema public from anon;
revoke insert, update, delete, truncate, references, trigger on all tables in schema public from authenticated;
grant update (expo_push_token, push_token_updated_at) on public.profiles to authenticated;
grant update (status) on public.chat_messages to authenticated;
alter default privileges for role postgres in schema public
  revoke insert, update, delete, truncate, references, trigger on tables from anon, authenticated;
