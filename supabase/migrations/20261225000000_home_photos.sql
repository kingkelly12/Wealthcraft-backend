-- Photos for the 20 homes for sale that had none (or a link that didn't work).
-- All from Unsplash under the Unsplash License (free to use, no credit required), each checked to
-- load and to be at least 2,000 px on its short side. The app re-requests every Unsplash photo at
-- each card's exact screen size, so they stay sharp everywhere.
-- Safe to run more than once. It ends with "Photos set: N" and lists any name it couldn't find.

with v(name, image_url) as (values
  -- Rosemary Media: unsplash.com/photos/white-modern-villa-with-swimming-pool-9gJ_pfIqNrE
  ('Beach Villa',            'https://images.unsplash.com/photo-1790276319291-333b451300ce?w=1080&q=80&fit=crop&auto=format'),
  -- Jamie Hagan: unsplash.com/photos/a-house-with-a-stone-pathway-leading-to-the-front-door-sRG-fo7BYt8
  ('Bungalow',               'https://images.unsplash.com/photo-1653569511862-8a0320ae66cc?w=1080&q=80&fit=crop&auto=format'),
  -- Maarten Zuidhoorn: unsplash.com/photos/a-row-of-buildings-next-to-a-body-of-water-0TZGWX42r1Y
  ('Canal Townhouse',        'https://images.unsplash.com/photo-1650540766219-a54ac707aae7?w=1080&q=80&fit=crop&auto=format'),
  -- Julia: unsplash.com/photos/white-bed-near-white-window-ABohRftG_Os
  ('Canal View Studio',      'https://images.unsplash.com/photo-1585128792103-0b591f96512e?w=1080&q=80&fit=crop&auto=format'),
  -- Daniel Begel: unsplash.com/photos/a-white-house-sits-on-a-sandy-beach-at-sunset-oRbuLUqCclg
  ('Dune House',             'https://images.unsplash.com/photo-1785202761464-075826cd81e2?w=1080&q=80&fit=crop&auto=format'),
  -- Brett Wharton: unsplash.com/photos/a-charming-historic-brick-house-with-a-green-yard-bdBMiUQzOx8
  ('Garden Townhouse',       'https://images.unsplash.com/photo-1745808909538-78d6ac1da31c?w=1080&q=80&fit=crop&auto=format'),
  -- David Garrick - Bangbola: unsplash.com/photos/modern-townhouses-with-black-balconies-02OqSFLsdJ4
  ('Gated Townhouse',        'https://images.unsplash.com/photo-1787788185263-caeb1585dd1c?w=1080&q=80&fit=crop&auto=format'),
  -- Thomas Nolte: unsplash.com/photos/sailboats-moored-at-modern-apartment-quay-o7_0rJ6k-1c
  ('Harbour Studio',         'https://images.unsplash.com/photo-1791722773523-ca99fabd7964?w=1080&q=80&fit=crop&auto=format'),
  -- Rob Wingate: unsplash.com/photos/infinity-pool-on-forested-hillside-rwqKV0j8Zes
  ('Hillside Mansion',       'https://images.unsplash.com/photo-1790535002326-ac8f64a5922b?w=1080&q=80&fit=crop&auto=format'),
  -- Dominik Winter: unsplash.com/photos/a-white-house-sitting-on-the-shore-of-a-lake-lTVdmtPQCYU
  ('Lakehouse',              'https://images.unsplash.com/photo-1637946094815-291767647026?w=1080&q=80&fit=crop&auto=format'),
  -- Thomas K: unsplash.com/photos/modern-apartment-building-by-marina-hZ19zYPBllM
  ('Marina Condo',           'https://images.unsplash.com/photo-1791719814230-680d443616c1?w=1080&q=80&fit=crop&auto=format'),
  -- Roman Vasylovskyi: unsplash.com/photos/colorful-historic-buildings-line-a-european-city-square-OdCXN2paI0E
  ('Market Square Studio',   'https://images.unsplash.com/photo-1772185422217-3e11b909e9e4?w=1080&q=80&fit=crop&auto=format'),
  -- Lisa Anna: unsplash.com/photos/a-room-with-a-loft-bed-and-a-desk-DR2ZXxZpU1o
  ('Micro Studio',           'https://images.unsplash.com/photo-1722942116153-ee3aa0fc2153?w=1080&q=80&fit=crop&auto=format'),
  -- T: unsplash.com/photos/brick-house-overlooking-a-river-with-terraced-garden-gapSKs81hT0
  ('Riverside Duplex',       'https://images.unsplash.com/photo-1783066232742-6c040bd189a7?w=1080&q=80&fit=crop&auto=format'),
  -- Irena Oze: unsplash.com/photos/cozy-modern-living-space-with-sofa-armchair-and-natural-light-5wMfBJqSqIg
  ('Riverside Studio',       'https://images.unsplash.com/photo-1781249144459-0a9ce5bbf77d?w=1080&q=80&fit=crop&auto=format'),
  -- Meg von Haartman: unsplash.com/photos/a-large-swimming-pool-next-to-the-ocean-L6XwCOFpom4
  ('Rooftop Pool Condo',     'https://images.unsplash.com/photo-1735770517146-e95c872226fc?w=1080&q=80&fit=crop&auto=format'),
  -- Marc Wieland: unsplash.com/photos/rooftop-infinity-pool-overlooking-a-sprawling-cityscape-xPyvA9jjFzw
  ('Rooftop Pool Penthouse', 'https://images.unsplash.com/photo-1774284498049-eee34f796ce7?w=1080&q=80&fit=crop&auto=format'),
  -- Owen: unsplash.com/photos/beach-houses-line-a-sandy-shore-BIdeV5iVNlo
  ('Seaside Townhouse',      'https://images.unsplash.com/photo-1748635954738-34c20f7e9733?w=1080&q=80&fit=crop&auto=format'),
  -- Philippe BONTEMPS: unsplash.com/photos/a-turquoise-stilt-house-on-the-water-ETeqUJEEdQM
  ('Stilt House',            'https://images.unsplash.com/photo-1762123179439-3bc15f0195a2?w=1080&q=80&fit=crop&auto=format'),
  -- Alex Perez: unsplash.com/photos/beige-surfboards-on-the-wall-beside-the-beach-97NK3fiH7xA
  ('Surf House',             'https://images.unsplash.com/photo-1519406762059-e32167e1fe0e?w=1080&q=80&fit=crop&auto=format')
),
h as (
  update public.home_listings t
  set image_url = v.image_url, image_credit = null
  from v where t.name = v.name
  returning t.name
)
select 'Photos set: ' || (select count(*) from h)::text as result
union all
select 'Not found (check the spelling): ' || v.name from v where v.name not in (select name from h);
