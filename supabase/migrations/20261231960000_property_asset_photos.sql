-- Photos for the two rental properties sold on the Stock Exchange (table assets). Free Unsplash photos,
-- matched by name like the rest of the catalog photos. Neither photo is used by any other home,
-- rental, asset or luxury item (checked against the live database). Safe to re-run.
update public.assets t set image_url = v.image_url
from (values
  -- 대규 배 (@osking): unsplash.com/photos/modern-apartment-interior-with-kitchen-and-living-space-xrnNNnq6djg
  ('Studio Apartment Unit', 'https://images.unsplash.com/photo-1742490382029-98357c08f3cd?w=1080&q=80&fit=crop&auto=format'),
  -- Roger Starnes Sr: unsplash.com/photos/a-green-house-with-blue-shutters-and-trees-NqyjRFjk_ZI
  ('Duplex',                'https://images.unsplash.com/photo-1712251850184-54c652a58b22?w=1080&q=80&fit=crop&auto=format')
) as v(name, image_url)
where t.name = v.name
   or (v.name = 'Studio Apartment Unit' and t.name = 'Acorn I-REIT')
   or (v.name = 'Duplex' and t.name = 'Invitation Homes (INVH)');
