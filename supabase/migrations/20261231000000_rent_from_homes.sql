-- =============================================================================
-- Rent the homes in home_listings (photos, locations, bedrooms, descriptions), at their market_rent.
--
-- Every home listing is also a rental (rental_properties.home_id), kept in step by triggers: a new or
-- edited listing updates its rental; a removed one stops being offered. All rent code (rent day, bills,
-- roommates, profiles) keeps reading rental_properties, unchanged.
-- An old rental with the same name as a home becomes that home's rental (with its photo). The other old,
-- photo-less rentals stop being offered (listed = false), except the Shared Room; anyone living in one
-- stays until they move.
-- Safe to re-run.
-- =============================================================================
begin;

alter table public.rental_properties add column if not exists home_id uuid unique references public.home_listings(id) on delete set null;
alter table public.rental_properties add column if not exists image_credit text;
alter table public.rental_properties add column if not exists bedrooms integer;
alter table public.rental_properties add column if not exists description text;
alter table public.rental_properties add column if not exists listed boolean not null default true;

create or replace function public.rental_from_home() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'DELETE' then
    update rental_properties set listed = false where home_id = old.id;
    return old;
  end if;
  -- An old rental with this home's name becomes this home's rental (its tenants keep their rent).
  update rental_properties set home_id = new.id where home_id is null and name = new.name;
  insert into rental_properties (name, property_type, monthly_rent, location, image_url, image_credit, bedrooms, description, home_id, listed)
  values (new.name, new.home_type, greatest(1, round(new.market_rent))::int, new.location, new.image_url, new.image_credit,
          new.bedrooms, new.description, new.id, new.market_rent > 0)
  on conflict (home_id) do update set
    name = excluded.name, property_type = excluded.property_type, monthly_rent = excluded.monthly_rent,
    location = excluded.location, image_url = excluded.image_url, image_credit = excluded.image_credit,
    bedrooms = excluded.bedrooms, description = excluded.description, listed = excluded.listed;
  return new;
end $$;

drop trigger if exists home_listings_rental on public.home_listings;
create trigger home_listings_rental after insert or update on public.home_listings
  for each row execute function public.rental_from_home();
drop trigger if exists home_listings_rental_gone on public.home_listings;
create trigger home_listings_rental_gone before delete on public.home_listings
  for each row execute function public.rental_from_home();

-- Every home already listed becomes a rental (the trigger does the work).
update public.home_listings set name = name;

-- The old photo-less rentals without a home behind them: no longer offered. ("Shared Room" stays: it
-- becomes a starter rental with a photo in 20261231500000_starter_rentals.sql.)
update public.rental_properties set listed = false where home_id is null and name in ('Studio Apartment', 'Two-Bedroom Condo');

commit;
