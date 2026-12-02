-- Every job now has a real employer: the game's made-up companies get recognisable Kenyan or
-- global ones. Titles, pay, levels and ladders don't change (courses point at titles, so they
-- still match). Players already working at a renamed company see the new name too.
-- None of the new names already offers the same job title, so (title, company) stays unique.
-- Safe to re-run.

-- Normally added by 20261222000000_brand_jobs.sql; repeated here so this file also works on its own.
alter table public.job_market add column if not exists brand_region text;

with renames(old_company, new_company, region) as (values
  -- Hospitality
  ('Bean There Café',       'Artcaffe',                 'kenya'),
  ('The Copper Pot',        'Carnivore Restaurant',     'kenya'),
  ('Grand Meridian Hotels', 'Sarova Hotels',            'kenya'),
  -- Retail
  ('MegaMart',              'Chandarana Foodplus',      'kenya'),
  -- Logistics
  ('ZoomDrop',              'Fargo Courier',            'kenya'),
  ('Atlas Freight',         'Maersk',                   'global'),
  -- Tech
  ('HelpDesk Inc.',         'IBM',                      'global'),
  ('ByteForge',             'Cellulant',                'kenya'),
  ('CloudNine Systems',     'IBM',                      'global'),
  -- Finance
  ('First Harbour Bank',    'Standard Chartered',       'global'),
  ('Ledger & Co.',          'PwC',                      'global'),
  ('Summit Capital',        'Britam',                   'kenya'),
  -- Healthcare
  ('Sunrise Care Homes',    'Kenyatta National Hospital', 'kenya'),
  ('City General',          'Kenyatta National Hospital', 'kenya'),
  -- Marketing
  ('Hype Labs',             'Scanad',                   'kenya'),
  ('Northstar Media',       'Ogilvy',                   'global'),
  -- Education
  ('Riverside Academy',     'Alliance High School',     'kenya'),
  -- Construction
  ('BuildRight',            'Bechtel',                  'global'),
  -- Creative
  ('Lumen Studios',         'Netflix',                  'global'),
  -- Public Service
  ('City Council',          'Nairobi City County',      'kenya'),
  -- Energy
  ('Solaris Power',         'TotalEnergies',            'global'),
  -- Gigs
  ('Rydr',                  'Little',                   'kenya'),
  ('ChowNow',               'Bolt Food',                'global'),
  ('The Tipsy Goat',        'Alchemist Bar',            'kenya'),
  ('BrightMinds',           'Preply',                   'global'),
  ('TaskHive',              'Appen',                    'global'),
  ('CityWalks',             'Airbnb Experiences',       'global'),
  ('LiftLoad',              'TaskRabbit',               'global')
),
market as (
  update public.job_market m set company = r.new_company, brand_region = r.region
  from renames r where m.company = r.old_company
  returning m.id
)
update public.jobs j set company = r.new_company
from renames r where j.company = r.old_company;

-- A photographer who shoots weddings and graduations works for themselves.
update public.jobs set company = 'Self-employed' where company = 'Snapshot Events';
update public.job_market set company = 'Self-employed', brand_region = null where company = 'Snapshot Events';
