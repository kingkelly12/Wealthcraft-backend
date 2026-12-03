-- The two "properties" on the Stock Exchange become what they behaved like: property funds (REITs).
-- Before, a $240k Duplex paid a fixed $1,900 a month with no costs, beating buying and letting a real
-- home (homes.py: upkeep, empty months, agent's cut, fees). Now:
--   Studio Apartment Unit -> Acorn I-REIT                 (student housing, Nairobi)
--   Duplex                -> Invitation Homes (INVH)      (rented family houses, US)
-- They sit with the other funds (Funds > Specialist funds), cost little a unit, trade on the market
-- like VNQ, and pay income every payday. The Real Estate tab is left to real homes.
-- Yields and growth are game figures set near real REITs (VNQ: ~3.8% income + ~3% growth), not quotes.
-- Anyone holding the old properties keeps the same value, in fund units. Safe to re-run.
begin;

-- Added by the funds migrations; repeated so this file also works on its own.
alter table public.assets add column if not exists subcategory text;
alter table public.assets add column if not exists image_url text;

-- 1. Holdings: same value, now as fund units (the market prices them from now on).
with conv(old_name, new_name, unit_price) as (values
  ('Studio Apartment Unit', 'Acorn I-REIT', 20.00),
  ('Duplex', 'Invitation Homes (INVH)', 33.00)
)
update public.user_assets ua set
  name = c.new_name,
  asset_type = 'stocks',
  quantity = round(greatest(ua.value, 0.01) / c.unit_price, 4),
  purchase_price = round(coalesce(ua.purchase_price, 0) * coalesce(ua.quantity, 1)
                         / nullif(round(greatest(ua.value, 0.01) / c.unit_price, 4), 0), 2)
from conv c
where ua.name = c.old_name;

-- 2. The catalogue: renamed in place, so asset ids (and anything pointing at them) stay.
with funds(old_name, new_name, price, income, drift, vol, risk, roi, horizon, description, education) as (values
  ('Studio Apartment Unit', 'Acorn I-REIT', 20.00, 0.1167, 0.03, 0.12, 'medium', 10.0, '8 years',
   'A fund that owns student hostels near Nairobi''s universities. You own a slice of every room and get a share of the rent.',
   'Rent comes in steadily, but a property fund still falls when markets do. You can sell any day, unlike a building.'),
  ('Duplex', 'Invitation Homes (INVH)', 33.00, 0.0963, 0.05, 0.22, 'medium', 8.5, '10 years',
   'The biggest landlord of family houses in America, as a share. Thousands of homes, and you never fix a boiler.',
   'Pays a dividend from the rent and swings with the stock market. A slice of thousands of houses, not one.')
)
update public.assets a set
  name = f.new_name, category = 'funds', subcategory = 'Specialist funds',
  price = f.price, monthly_income = f.income, annual_drift = f.drift, annual_volatility = f.vol,
  risk_level = f.risk, roi = f.roi, time_to_return = f.horizon,
  availability = 100000, total_supply = 100000,
  description = f.description, risk_education = f.education
from funds f
where a.name = f.old_name;

-- 3. Photos (free Unsplash; not used by any other item). Same pictures as the old properties.
update public.assets t set image_url = v.image_url
from (values
  ('Acorn I-REIT', 'https://images.unsplash.com/photo-1742490382029-98357c08f3cd?w=1080&q=80&fit=crop&auto=format'),
  ('Invitation Homes (INVH)', 'https://images.unsplash.com/photo-1712251850184-54c652a58b22?w=1080&q=80&fit=crop&auto=format')
) as v(name, image_url)
where t.name = v.name and t.image_url is null;

commit;
