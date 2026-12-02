-- Photo fixes across the catalogue, after looking at every photo in the game:
-- * 11 items that had no photo.
-- * 20 that showed the wrong thing (e.g. Sports Roadster showed a temple, Kayak Pair had no kayak, Blue-water
--   Sailing Yacht was a motor yacht, Superyacht repeated the Megayacht photo, Phone Repair Kiosk was a newsstand).
-- * 4 whose photo wasn't free to use: Garden Bungalow (Unsplash+, paid) and Bowrider, Cruising Sailboat and
--   Electric Hypercar (copied from dealer and magazine sites). Electric Hypercar's junk credit is cleared too.
-- All new photos are from Unsplash (free to use, no credit required). Safe to run more than once.

-- Made by scripts/catalog/catalog.py. Paste it in the Supabase SQL Editor and run it.
-- Safe to run more than once.
begin;

-- Photo columns (no-ops once they exist).
alter table public.assets add column if not exists image_url text;
alter table public.assets add column if not exists image_credit text;
alter table public.home_listings add column if not exists image_credit text;
alter table public.liability_items add column if not exists image_credit text;

-- Photos for 35 items, matched by name in homes, businesses and luxury items.
update public.home_listings t set image_url = v.image_url, image_credit = v.image_credit
from (values
  ('Window Cleaning Round', 'https://images.unsplash.com/photo-1775654063422-54e0a71578ad?w=1080&q=80&fit=crop&auto=format', null),
  ('Juice & Smoothie Bar', 'https://images.unsplash.com/photo-1778302076719-30f57dca9509?w=1080&q=80&fit=crop&auto=format', null),
  ('Kebab & Grill', 'https://images.unsplash.com/photo-1777891257717-6a83ac8e0bac?w=1080&q=80&fit=crop&auto=format', null),
  ('Escape Room', 'https://images.unsplash.com/photo-1569002925653-ed18f55d7292?w=1080&q=80&fit=crop&auto=format', null),
  ('App Studio', 'https://images.unsplash.com/photo-1787647562528-c591a0011510?w=1080&q=80&fit=crop&auto=format', null),
  ('Language School', 'https://images.unsplash.com/photo-1758270704226-db897b180243?w=1080&q=80&fit=crop&auto=format', null),
  ('Shoe Shine Stand', 'https://images.unsplash.com/photo-1507144159582-ee8a88b0ce07?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Car Detailing', 'https://images.unsplash.com/photo-1780558852670-3f49298ecc1f?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Phone Accessories Shop', 'https://images.unsplash.com/photo-1535157412991-2ef801c1748b?w=1080&q=80&fit=crop&auto=format', null),
  ('Print & Copy Shop', 'https://images.unsplash.com/photo-1693031630369-bd429a57f115?w=1080&q=80&fit=crop&auto=format', null),
  ('Honey Apiary', 'https://images.unsplash.com/photo-1784623153678-99c506c9ae22?w=1080&q=80&fit=crop&auto=format', null),
  ('Bubble Tea Shop', 'https://images.unsplash.com/photo-1747016804753-866c3ed6b3b7?w=1080&q=80&fit=crop&auto=format', null),
  ('Bike Repair Stall', 'https://images.unsplash.com/photo-1676531356064-0a527118baf4?w=1080&q=80&fit=crop&auto=format', null),
  ('Surf House', 'https://images.unsplash.com/photo-1750184069333-e1f0fef7c1cd?w=1080&q=80&fit=crop&auto=format', null),
  ('Tea Estate Cottage', 'https://images.unsplash.com/photo-1653131136383-d7ccfd71cb9b?w=1080&q=80&fit=crop&auto=format', null),
  ('Modern Lakehouse', 'https://images.unsplash.com/photo-1788145719294-cd9471aedad3?w=1080&q=80&fit=crop&auto=format', null),
  ('Tech Loft', 'https://images.unsplash.com/photo-1766431045668-29cc90215762?w=1080&q=80&fit=crop&auto=format', null),
  ('Golf View Condo', 'https://images.unsplash.com/photo-1758194403577-a9e4dbfbade1?w=1080&q=80&fit=crop&auto=format', null),
  ('Hillside Bungalow', 'https://images.unsplash.com/photo-1773992476452-72b42409d4fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Garden Bungalow', 'https://images.unsplash.com/photo-1779462929245-5fa26aa68924?w=1080&q=80&fit=crop&auto=format', null),
  ('Longtail Boat', 'https://images.unsplash.com/photo-1770198303873-32b096c4b68d?w=1080&q=80&fit=crop&auto=format', null),
  ('Felucca', 'https://images.unsplash.com/photo-1790124426508-1919ce6e1645?w=1080&q=80&fit=crop&auto=format', null),
  ('City Runabout', 'https://images.unsplash.com/photo-1767748840900-65e51c8fe0b3?w=1080&q=80&fit=crop&auto=format', null),
  ('Chauffeur Limousine', 'https://images.unsplash.com/photo-1676107648535-931375db52e2?w=1080&q=80&fit=crop&auto=format', null),
  ('Cafe Racer Bike', 'https://images.unsplash.com/photo-1693496300171-866151cb6872?w=1080&q=80&fit=crop&auto=format', null),
  ('Kayak Pair', 'https://images.unsplash.com/photo-1709657179878-5c3e732a7832?w=1080&q=80&fit=crop&auto=format', null),
  ('Blue-water Sailing Yacht', 'https://images.unsplash.com/photo-1602943554726-d8bebe914982?w=1080&q=80&fit=crop&auto=format', null),
  ('Camper Van', 'https://images.unsplash.com/photo-1780886661843-abc65352bd01?w=1080&q=80&fit=crop&auto=format', null),
  ('Sports Roadster', 'https://images.unsplash.com/photo-1564728131508-c5737aeba3c6?w=1080&q=80&fit=crop&auto=format', null),
  ('Chopper Motorbike', 'https://images.unsplash.com/photo-1543499371-1145bb530065?w=1080&q=80&fit=crop&auto=format', null),
  ('Bowrider', 'https://images.unsplash.com/photo-1602528458925-4e75f2206d1d?w=1080&q=80&fit=crop&auto=format', null),
  ('Cruising Sailboat', 'https://images.unsplash.com/photo-1632899806837-400e81b33686?w=1080&q=80&fit=crop&auto=format', null),
  ('Electric Hypercar', 'https://images.unsplash.com/photo-1773866117133-c0b3c85e2af1?w=1080&q=80&fit=crop&auto=format', null),
  ('Superyacht', 'https://images.unsplash.com/photo-1657469291895-754b9c4328fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Phone Repair Kiosk', 'https://images.unsplash.com/photo-1639776738932-956082f0b704?w=500&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D', null)
) as v(name, image_url, image_credit)
where t.name = v.name;

update public.assets t set image_url = v.image_url, image_credit = v.image_credit
from (values
  ('Window Cleaning Round', 'https://images.unsplash.com/photo-1775654063422-54e0a71578ad?w=1080&q=80&fit=crop&auto=format', null),
  ('Juice & Smoothie Bar', 'https://images.unsplash.com/photo-1778302076719-30f57dca9509?w=1080&q=80&fit=crop&auto=format', null),
  ('Kebab & Grill', 'https://images.unsplash.com/photo-1777891257717-6a83ac8e0bac?w=1080&q=80&fit=crop&auto=format', null),
  ('Escape Room', 'https://images.unsplash.com/photo-1569002925653-ed18f55d7292?w=1080&q=80&fit=crop&auto=format', null),
  ('App Studio', 'https://images.unsplash.com/photo-1787647562528-c591a0011510?w=1080&q=80&fit=crop&auto=format', null),
  ('Language School', 'https://images.unsplash.com/photo-1758270704226-db897b180243?w=1080&q=80&fit=crop&auto=format', null),
  ('Shoe Shine Stand', 'https://images.unsplash.com/photo-1507144159582-ee8a88b0ce07?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Car Detailing', 'https://images.unsplash.com/photo-1780558852670-3f49298ecc1f?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Phone Accessories Shop', 'https://images.unsplash.com/photo-1535157412991-2ef801c1748b?w=1080&q=80&fit=crop&auto=format', null),
  ('Print & Copy Shop', 'https://images.unsplash.com/photo-1693031630369-bd429a57f115?w=1080&q=80&fit=crop&auto=format', null),
  ('Honey Apiary', 'https://images.unsplash.com/photo-1784623153678-99c506c9ae22?w=1080&q=80&fit=crop&auto=format', null),
  ('Bubble Tea Shop', 'https://images.unsplash.com/photo-1747016804753-866c3ed6b3b7?w=1080&q=80&fit=crop&auto=format', null),
  ('Bike Repair Stall', 'https://images.unsplash.com/photo-1676531356064-0a527118baf4?w=1080&q=80&fit=crop&auto=format', null),
  ('Surf House', 'https://images.unsplash.com/photo-1750184069333-e1f0fef7c1cd?w=1080&q=80&fit=crop&auto=format', null),
  ('Tea Estate Cottage', 'https://images.unsplash.com/photo-1653131136383-d7ccfd71cb9b?w=1080&q=80&fit=crop&auto=format', null),
  ('Modern Lakehouse', 'https://images.unsplash.com/photo-1788145719294-cd9471aedad3?w=1080&q=80&fit=crop&auto=format', null),
  ('Tech Loft', 'https://images.unsplash.com/photo-1766431045668-29cc90215762?w=1080&q=80&fit=crop&auto=format', null),
  ('Golf View Condo', 'https://images.unsplash.com/photo-1758194403577-a9e4dbfbade1?w=1080&q=80&fit=crop&auto=format', null),
  ('Hillside Bungalow', 'https://images.unsplash.com/photo-1773992476452-72b42409d4fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Garden Bungalow', 'https://images.unsplash.com/photo-1779462929245-5fa26aa68924?w=1080&q=80&fit=crop&auto=format', null),
  ('Longtail Boat', 'https://images.unsplash.com/photo-1770198303873-32b096c4b68d?w=1080&q=80&fit=crop&auto=format', null),
  ('Felucca', 'https://images.unsplash.com/photo-1790124426508-1919ce6e1645?w=1080&q=80&fit=crop&auto=format', null),
  ('City Runabout', 'https://images.unsplash.com/photo-1767748840900-65e51c8fe0b3?w=1080&q=80&fit=crop&auto=format', null),
  ('Chauffeur Limousine', 'https://images.unsplash.com/photo-1676107648535-931375db52e2?w=1080&q=80&fit=crop&auto=format', null),
  ('Cafe Racer Bike', 'https://images.unsplash.com/photo-1693496300171-866151cb6872?w=1080&q=80&fit=crop&auto=format', null),
  ('Kayak Pair', 'https://images.unsplash.com/photo-1709657179878-5c3e732a7832?w=1080&q=80&fit=crop&auto=format', null),
  ('Blue-water Sailing Yacht', 'https://images.unsplash.com/photo-1602943554726-d8bebe914982?w=1080&q=80&fit=crop&auto=format', null),
  ('Camper Van', 'https://images.unsplash.com/photo-1780886661843-abc65352bd01?w=1080&q=80&fit=crop&auto=format', null),
  ('Sports Roadster', 'https://images.unsplash.com/photo-1564728131508-c5737aeba3c6?w=1080&q=80&fit=crop&auto=format', null),
  ('Chopper Motorbike', 'https://images.unsplash.com/photo-1543499371-1145bb530065?w=1080&q=80&fit=crop&auto=format', null),
  ('Bowrider', 'https://images.unsplash.com/photo-1602528458925-4e75f2206d1d?w=1080&q=80&fit=crop&auto=format', null),
  ('Cruising Sailboat', 'https://images.unsplash.com/photo-1632899806837-400e81b33686?w=1080&q=80&fit=crop&auto=format', null),
  ('Electric Hypercar', 'https://images.unsplash.com/photo-1773866117133-c0b3c85e2af1?w=1080&q=80&fit=crop&auto=format', null),
  ('Superyacht', 'https://images.unsplash.com/photo-1657469291895-754b9c4328fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Phone Repair Kiosk', 'https://images.unsplash.com/photo-1639776738932-956082f0b704?w=500&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D', null)
) as v(name, image_url, image_credit)
where t.name = v.name;

update public.liability_items t set image_url = v.image_url, image_credit = v.image_credit
from (values
  ('Window Cleaning Round', 'https://images.unsplash.com/photo-1775654063422-54e0a71578ad?w=1080&q=80&fit=crop&auto=format', null),
  ('Juice & Smoothie Bar', 'https://images.unsplash.com/photo-1778302076719-30f57dca9509?w=1080&q=80&fit=crop&auto=format', null),
  ('Kebab & Grill', 'https://images.unsplash.com/photo-1777891257717-6a83ac8e0bac?w=1080&q=80&fit=crop&auto=format', null),
  ('Escape Room', 'https://images.unsplash.com/photo-1569002925653-ed18f55d7292?w=1080&q=80&fit=crop&auto=format', null),
  ('App Studio', 'https://images.unsplash.com/photo-1787647562528-c591a0011510?w=1080&q=80&fit=crop&auto=format', null),
  ('Language School', 'https://images.unsplash.com/photo-1758270704226-db897b180243?w=1080&q=80&fit=crop&auto=format', null),
  ('Shoe Shine Stand', 'https://images.unsplash.com/photo-1507144159582-ee8a88b0ce07?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Car Detailing', 'https://images.unsplash.com/photo-1780558852670-3f49298ecc1f?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Phone Accessories Shop', 'https://images.unsplash.com/photo-1535157412991-2ef801c1748b?w=1080&q=80&fit=crop&auto=format', null),
  ('Print & Copy Shop', 'https://images.unsplash.com/photo-1693031630369-bd429a57f115?w=1080&q=80&fit=crop&auto=format', null),
  ('Honey Apiary', 'https://images.unsplash.com/photo-1784623153678-99c506c9ae22?w=1080&q=80&fit=crop&auto=format', null),
  ('Bubble Tea Shop', 'https://images.unsplash.com/photo-1747016804753-866c3ed6b3b7?w=1080&q=80&fit=crop&auto=format', null),
  ('Bike Repair Stall', 'https://images.unsplash.com/photo-1676531356064-0a527118baf4?w=1080&q=80&fit=crop&auto=format', null),
  ('Surf House', 'https://images.unsplash.com/photo-1750184069333-e1f0fef7c1cd?w=1080&q=80&fit=crop&auto=format', null),
  ('Tea Estate Cottage', 'https://images.unsplash.com/photo-1653131136383-d7ccfd71cb9b?w=1080&q=80&fit=crop&auto=format', null),
  ('Modern Lakehouse', 'https://images.unsplash.com/photo-1788145719294-cd9471aedad3?w=1080&q=80&fit=crop&auto=format', null),
  ('Tech Loft', 'https://images.unsplash.com/photo-1766431045668-29cc90215762?w=1080&q=80&fit=crop&auto=format', null),
  ('Golf View Condo', 'https://images.unsplash.com/photo-1758194403577-a9e4dbfbade1?w=1080&q=80&fit=crop&auto=format', null),
  ('Hillside Bungalow', 'https://images.unsplash.com/photo-1773992476452-72b42409d4fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Garden Bungalow', 'https://images.unsplash.com/photo-1779462929245-5fa26aa68924?w=1080&q=80&fit=crop&auto=format', null),
  ('Longtail Boat', 'https://images.unsplash.com/photo-1770198303873-32b096c4b68d?w=1080&q=80&fit=crop&auto=format', null),
  ('Felucca', 'https://images.unsplash.com/photo-1790124426508-1919ce6e1645?w=1080&q=80&fit=crop&auto=format', null),
  ('City Runabout', 'https://images.unsplash.com/photo-1767748840900-65e51c8fe0b3?w=1080&q=80&fit=crop&auto=format', null),
  ('Chauffeur Limousine', 'https://images.unsplash.com/photo-1676107648535-931375db52e2?w=1080&q=80&fit=crop&auto=format', null),
  ('Cafe Racer Bike', 'https://images.unsplash.com/photo-1693496300171-866151cb6872?w=1080&q=80&fit=crop&auto=format', null),
  ('Kayak Pair', 'https://images.unsplash.com/photo-1709657179878-5c3e732a7832?w=1080&q=80&fit=crop&auto=format', null),
  ('Blue-water Sailing Yacht', 'https://images.unsplash.com/photo-1602943554726-d8bebe914982?w=1080&q=80&fit=crop&auto=format', null),
  ('Camper Van', 'https://images.unsplash.com/photo-1780886661843-abc65352bd01?w=1080&q=80&fit=crop&auto=format', null),
  ('Sports Roadster', 'https://images.unsplash.com/photo-1564728131508-c5737aeba3c6?w=1080&q=80&fit=crop&auto=format', null),
  ('Chopper Motorbike', 'https://images.unsplash.com/photo-1543499371-1145bb530065?w=1080&q=80&fit=crop&auto=format', null),
  ('Bowrider', 'https://images.unsplash.com/photo-1602528458925-4e75f2206d1d?w=1080&q=80&fit=crop&auto=format', null),
  ('Cruising Sailboat', 'https://images.unsplash.com/photo-1632899806837-400e81b33686?w=1080&q=80&fit=crop&auto=format', null),
  ('Electric Hypercar', 'https://images.unsplash.com/photo-1773866117133-c0b3c85e2af1?w=1080&q=80&fit=crop&auto=format', null),
  ('Superyacht', 'https://images.unsplash.com/photo-1657469291895-754b9c4328fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Phone Repair Kiosk', 'https://images.unsplash.com/photo-1639776738932-956082f0b704?w=500&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D', null)
) as v(name, image_url, image_credit)
where t.name = v.name;

commit;

select v.name as "not found (check the spelling)" from (values
  ('Window Cleaning Round', 'https://images.unsplash.com/photo-1775654063422-54e0a71578ad?w=1080&q=80&fit=crop&auto=format', null),
  ('Juice & Smoothie Bar', 'https://images.unsplash.com/photo-1778302076719-30f57dca9509?w=1080&q=80&fit=crop&auto=format', null),
  ('Kebab & Grill', 'https://images.unsplash.com/photo-1777891257717-6a83ac8e0bac?w=1080&q=80&fit=crop&auto=format', null),
  ('Escape Room', 'https://images.unsplash.com/photo-1569002925653-ed18f55d7292?w=1080&q=80&fit=crop&auto=format', null),
  ('App Studio', 'https://images.unsplash.com/photo-1787647562528-c591a0011510?w=1080&q=80&fit=crop&auto=format', null),
  ('Language School', 'https://images.unsplash.com/photo-1758270704226-db897b180243?w=1080&q=80&fit=crop&auto=format', null),
  ('Shoe Shine Stand', 'https://images.unsplash.com/photo-1507144159582-ee8a88b0ce07?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Car Detailing', 'https://images.unsplash.com/photo-1780558852670-3f49298ecc1f?w=1080&q=80&fit=crop&auto=format', null),
  ('Mobile Phone Accessories Shop', 'https://images.unsplash.com/photo-1535157412991-2ef801c1748b?w=1080&q=80&fit=crop&auto=format', null),
  ('Print & Copy Shop', 'https://images.unsplash.com/photo-1693031630369-bd429a57f115?w=1080&q=80&fit=crop&auto=format', null),
  ('Honey Apiary', 'https://images.unsplash.com/photo-1784623153678-99c506c9ae22?w=1080&q=80&fit=crop&auto=format', null),
  ('Bubble Tea Shop', 'https://images.unsplash.com/photo-1747016804753-866c3ed6b3b7?w=1080&q=80&fit=crop&auto=format', null),
  ('Bike Repair Stall', 'https://images.unsplash.com/photo-1676531356064-0a527118baf4?w=1080&q=80&fit=crop&auto=format', null),
  ('Surf House', 'https://images.unsplash.com/photo-1750184069333-e1f0fef7c1cd?w=1080&q=80&fit=crop&auto=format', null),
  ('Tea Estate Cottage', 'https://images.unsplash.com/photo-1653131136383-d7ccfd71cb9b?w=1080&q=80&fit=crop&auto=format', null),
  ('Modern Lakehouse', 'https://images.unsplash.com/photo-1788145719294-cd9471aedad3?w=1080&q=80&fit=crop&auto=format', null),
  ('Tech Loft', 'https://images.unsplash.com/photo-1766431045668-29cc90215762?w=1080&q=80&fit=crop&auto=format', null),
  ('Golf View Condo', 'https://images.unsplash.com/photo-1758194403577-a9e4dbfbade1?w=1080&q=80&fit=crop&auto=format', null),
  ('Hillside Bungalow', 'https://images.unsplash.com/photo-1773992476452-72b42409d4fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Garden Bungalow', 'https://images.unsplash.com/photo-1779462929245-5fa26aa68924?w=1080&q=80&fit=crop&auto=format', null),
  ('Longtail Boat', 'https://images.unsplash.com/photo-1770198303873-32b096c4b68d?w=1080&q=80&fit=crop&auto=format', null),
  ('Felucca', 'https://images.unsplash.com/photo-1790124426508-1919ce6e1645?w=1080&q=80&fit=crop&auto=format', null),
  ('City Runabout', 'https://images.unsplash.com/photo-1767748840900-65e51c8fe0b3?w=1080&q=80&fit=crop&auto=format', null),
  ('Chauffeur Limousine', 'https://images.unsplash.com/photo-1676107648535-931375db52e2?w=1080&q=80&fit=crop&auto=format', null),
  ('Cafe Racer Bike', 'https://images.unsplash.com/photo-1693496300171-866151cb6872?w=1080&q=80&fit=crop&auto=format', null),
  ('Kayak Pair', 'https://images.unsplash.com/photo-1709657179878-5c3e732a7832?w=1080&q=80&fit=crop&auto=format', null),
  ('Blue-water Sailing Yacht', 'https://images.unsplash.com/photo-1602943554726-d8bebe914982?w=1080&q=80&fit=crop&auto=format', null),
  ('Camper Van', 'https://images.unsplash.com/photo-1780886661843-abc65352bd01?w=1080&q=80&fit=crop&auto=format', null),
  ('Sports Roadster', 'https://images.unsplash.com/photo-1564728131508-c5737aeba3c6?w=1080&q=80&fit=crop&auto=format', null),
  ('Chopper Motorbike', 'https://images.unsplash.com/photo-1543499371-1145bb530065?w=1080&q=80&fit=crop&auto=format', null),
  ('Bowrider', 'https://images.unsplash.com/photo-1602528458925-4e75f2206d1d?w=1080&q=80&fit=crop&auto=format', null),
  ('Cruising Sailboat', 'https://images.unsplash.com/photo-1632899806837-400e81b33686?w=1080&q=80&fit=crop&auto=format', null),
  ('Electric Hypercar', 'https://images.unsplash.com/photo-1773866117133-c0b3c85e2af1?w=1080&q=80&fit=crop&auto=format', null),
  ('Superyacht', 'https://images.unsplash.com/photo-1657469291895-754b9c4328fd?w=1080&q=80&fit=crop&auto=format', null),
  ('Phone Repair Kiosk', 'https://images.unsplash.com/photo-1639776738932-956082f0b704?w=500&auto=format&fit=crop&q=60&ixlib=rb-4.1.0&ixid=NHwxMjA3fDA%3D', null)
) as v(name, image_url, image_credit)
where not exists (select 1 from public.home_listings h where h.name = v.name)
  and not exists (select 1 from public.assets a where a.name = v.name)
  and not exists (select 1 from public.liability_items l where l.name = v.name);
