-- =============================================================================
-- Three cheap starter rentals, from $450 a month, each with a photo. Rentals only: not homes for sale.
-- The old photo-less "Shared Room" becomes the first of them (same name and $450 rent, so anyone
-- living there keeps their place and now sees the photo).
-- Photos: Unsplash, Unsplash License (free to use, no credit required).
--   Shared Room     Clay Banks            unsplash.com/photos/vFXMsnuOMTg
--   Bedsitter       Alex Tyson            unsplash.com/photos/6cMRL_hVMHU
--   Compact Studio  Harsh Vardhan Yadav   unsplash.com/photos/YDLDyqibZmU
-- Run after 20261231000000_rent_from_homes.sql. Safe to re-run.
-- =============================================================================
insert into public.rental_properties (name, property_type, monthly_rent, location, amenities, image_url, image_credit, bedrooms, description, listed) values
  ('Shared Room',    'room',      450, 'Eastside',      '{"Wi-Fi","Shared kitchen"}',
     'https://images.unsplash.com/photo-1719569332255-030dd517952f?w=1080&q=80&fit=crop&auto=format', null, 1,
     'Your own bed, someone else''s alarm. Shared kitchen, shared bathroom, strong shared opinions about the dishes.', true),
  ('Bedsitter',      'bedsitter', 520, 'Old Town',      '{"Wi-Fi","Own door"}',
     'https://images.unsplash.com/photo-1723640582986-1c969ef540b3?w=1080&q=80&fit=crop&auto=format', null, 1,
     'One room with a bed, a desk and a hotplate. Small, but the door locks and the whole place is yours.', true),
  ('Compact Studio', 'studio',    580, 'Downtown Edge', '{"Wi-Fi","Kitchenette"}',
     'https://images.unsplash.com/photo-1787507470186-deb4523d46cb?w=1080&q=80&fit=crop&auto=format', null, 1,
     'A kitchenette at the foot of the bed. You can make breakfast without getting up.', true)
on conflict (name) do update set
  property_type = excluded.property_type, monthly_rent = excluded.monthly_rent, location = excluded.location,
  amenities = excluded.amenities, image_url = excluded.image_url, image_credit = excluded.image_credit,
  bedrooms = excluded.bedrooms, description = excluded.description, listed = true;
