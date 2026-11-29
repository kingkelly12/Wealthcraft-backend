-- =============================================================================
-- Real funds, bonds and private capital (Investments screen)
-- Written by scripts/catalog/funds_data.py: change numbers there, not here.
-- * Mutual, special and hedge funds become one category, Funds, split by
--   subcategory: Index funds, Mutual funds, Specialist funds, Hedge funds.
-- * Real names and rounded long-run average yearly returns (late 2025 figures).
--   Paid-out part (dividends, interest) lands on paydays; the rest is growth.
-- * 8 bonds, 5 private capital firms (locked 3 game years).
-- * The made-up funds go, unless someone owns one: then it stays, as a Fund.
-- Deploy the backend BEFORE running this. Safe to run more than once.
-- =============================================================================
begin;

alter table public.assets add column if not exists subcategory text;
alter table public.assets add column if not exists crash_exposure numeric(4,2);

-- The old made-up ones: gone if nobody holds them, otherwise kept as Funds.
delete from public.player_market_prices p using public.assets a
 where p.asset_id = a.id and a.name in ('Balanced Mutual Fund', 'Multi-Asset Special Fund', 'Summit Hedge Fund', 'Frontier Private Capital')
   and not exists (select 1 from public.user_assets u where u.asset_id = a.id or u.name = a.name);
delete from public.assets a
 where a.name in ('Balanced Mutual Fund', 'Multi-Asset Special Fund', 'Summit Hedge Fund', 'Frontier Private Capital')
   and not exists (select 1 from public.user_assets u where u.asset_id = a.id or u.name = a.name);
update public.assets set category = 'funds', subcategory = coalesce(subcategory, 'Mutual funds')
 where category in ('mutual_funds', 'special_funds', 'hedge_funds');

-- The old Government Bond becomes the Kenya 2-year (same kind of thing, a real name).
update public.assets set name = 'Kenya 2-year Treasury Bond'
 where name = 'Government Bond' and not exists (select 1 from public.assets b where b.name = 'Kenya 2-year Treasury Bond');

insert into public.assets (name, category, subcategory, price, monthly_income, annual_drift, annual_volatility, risk_level,
                           roi, time_to_return, availability, total_supply, description, risk_education, crash_exposure)
values
  ('SPDR S&P 500 ETF (SPY)', 'funds', 'Index funds', 680, 0.6233, 0.094, 0.16, 'medium', 10.5, '7 years', 100000, 100000, 'America''s 500 biggest companies in one fund. The one Warren Buffett tells normal people to buy.', 'Past averages, not a promise. A crash can take a third off in a month; patient holders have always come back.', 1.0),
  ('Invesco QQQ Trust (QQQ)', 'funds', 'Index funds', 600, 0.25, 0.145, 0.22, 'medium', 15.0, '5 years', 100000, 100000, 'The 100 biggest non-bank companies on the Nasdaq: mostly tech. Higher highs, deeper dips.', 'Past averages, not a promise. A crash can take a third off in a month; patient holders have always come back.', 1.2),
  ('Vanguard Total Stock Market ETF (VTI)', 'funds', 'Index funds', 330, 0.33, 0.088, 0.17, 'medium', 10.0, '7 years', 100000, 100000, 'Every listed US company, big and small, about 3,600 of them. You own a slice of all of it.', 'Past averages, not a promise. A crash can take a third off in a month; patient holders have always come back.', 1.0),
  ('Vanguard Total International Stock ETF (VXUS)', 'funds', 'Index funds', 72, 0.174, 0.026, 0.16, 'medium', 5.5, '13 years', 100000, 100000, 'Thousands of companies outside the US, from Toyota to Nestlé to Samsung. Spreads you round the world.', 'Past averages, not a promise. A crash can take a third off in a month; patient holders have always come back.', 0.9),
  ('iShares Russell 2000 ETF (IWM)', 'funds', 'Index funds', 245, 0.2246, 0.069, 0.22, 'medium', 8.0, '9 years', 100000, 100000, 'America''s 2,000 smaller listed companies. More room to grow, more ways to wobble. Run by BlackRock.', 'Past averages, not a promise. A crash can take a third off in a month; patient holders have always come back.', 1.2),
  ('American Funds Growth Fund of America (AGTHX)', 'funds', 'Mutual funds', 85, 0.0283, 0.101, 0.18, 'medium', 10.5, '7 years', 100000, 100000, 'One of the biggest actively managed funds on Earth. A team picks growing companies for you.', 'A manager charges fees for picking. Most fail to beat the plain index fund over 20 years.', 1.0),
  ('Fidelity Contrafund (FCNTX)', 'funds', 'Mutual funds', 23, 0.0019, 0.114, 0.17, 'medium', 11.5, '6 years', 100000, 100000, 'Fidelity''s flagship: big, well-known companies its managers think the market underrates.', 'A manager charges fees for picking. Most fail to beat the plain index fund over 20 years.', 1.0),
  ('Vanguard Wellington Fund (VWELX)', 'funds', 'Mutual funds', 46, 0.0882, 0.057, 0.11, 'low', 8.0, '9 years', 100000, 100000, 'America''s oldest balanced fund (since 1929): about two-thirds shares, one-third bonds. Calmer.', 'A manager charges fees for picking. Most fail to beat the plain index fund over 20 years.', 0.65),
  ('American Funds Washington Mutual (AWSHX)', 'funds', 'Mutual funds', 66, 0.077, 0.081, 0.14, 'medium', 9.5, '8 years', 100000, 100000, 'Big, steady US companies that pay dividends. The sensible-shoes fund.', 'A manager charges fees for picking. Most fail to beat the plain index fund over 20 years.', 0.9),
  ('American Funds Investment Company of America (AIVSX)', 'funds', 'Mutual funds', 62, 0.062, 0.088, 0.16, 'medium', 10.0, '7 years', 100000, 100000, 'Running since 1934. Large, established companies, picked by a team of managers.', 'A manager charges fees for picking. Most fail to beat the plain index fund over 20 years.', 1.0),
  ('Technology Select Sector SPDR (XLK)', 'funds', 'Specialist funds', 290, 0.145, 0.144, 0.24, 'high', 15.0, '5 years', 100000, 100000, 'Just the tech companies in the S&P 500: Apple, Microsoft, Nvidia and friends. All eggs, one shiny basket.', 'One sector, one story. When it is out of fashion it can fall for years.', 1.3),
  ('Vanguard Information Technology ETF (VGT)', 'funds', 'Specialist funds', 720, 0.3, 0.15, 0.24, 'high', 15.5, '5 years', 100000, 100000, 'About 300 US tech companies, giants and smaller ones. Great decades, brutal crashes.', 'One sector, one story. When it is out of fashion it can fall for years.', 1.3),
  ('iShares Semiconductor ETF (SOXX)', 'funds', 'Specialist funds', 270, 0.135, 0.174, 0.32, 'high', 18.0, '4 years', 100000, 100000, 'The chip makers behind every phone, car and AI model. The biggest returns here, and the wildest ride.', 'One sector, one story. When it is out of fashion it can fall for years.', 1.5),
  ('SPDR Gold Shares (GLD)', 'funds', 'Specialist funds', 380, 0.0, 0.09, 0.15, 'medium', 9.0, '8 years', 100000, 100000, 'Real gold in a vault, one share at a time. Pays nothing, but often rises when shares fall.', 'One sector, one story. When it is out of fashion it can fall for years.', 0.0),
  ('Vanguard Real Estate ETF (VNQ)', 'funds', 'Specialist funds', 92, 0.2913, 0.032, 0.21, 'medium', 7.0, '10 years', 100000, 100000, 'Landlord without the leaking tap: offices, warehouses, flats and towers. Pays a chunky dividend.', 'One sector, one story. When it is out of fashion it can fall for years.', 1.0),
  ('Citadel Wellington Fund', 'funds', 'Hedge funds', 100000, 0.0, 0.19, 0.1, 'high', 19.0, '4 years', 1000, 1000, 'Ken Griffin''s flagship, about 19% a year since 1990. One of the best records in finance.', 'The famous names are the survivors. Many hedge funds closed after bad years.', 0.2),
  ('Millennium Management', 'funds', 'Hedge funds', 100000, 0.0, 0.14, 0.06, 'medium', 14.0, '5 years', 1000, 1000, 'Hundreds of trading teams, each on a tight leash. Famous for rarely having a bad year.', 'The famous names are the survivors. Many hedge funds closed after bad years.', 0.1),
  ('D. E. Shaw Composite Fund', 'funds', 'Hedge funds', 100000, 0.0, 0.12, 0.08, 'medium', 12.0, '6 years', 1000, 1000, 'Computer models and mathematicians trading everything. Quiet, steady, hard to get into.', 'The famous names are the survivors. Many hedge funds closed after bad years.', 0.2),
  ('Elliott Management', 'funds', 'Hedge funds', 100000, 0.0, 0.12, 0.07, 'medium', 12.0, '6 years', 1000, 1000, 'Buys stakes and pushes companies to change. Has even seized a country''s navy ship over a debt.', 'The famous names are the survivors. Many hedge funds closed after bad years.', 0.2),
  ('Bridgewater Pure Alpha', 'funds', 'Hedge funds', 100000, 0.0, 0.09, 0.12, 'medium', 9.0, '8 years', 1000, 1000, 'Ray Dalio''s fund, once the biggest hedge fund in the world. Bets on whole economies.', 'The famous names are the survivors. Many hedge funds closed after bad years.', 0.2),
  ('Kenya 2-year Treasury Bond', 'bonds', null, 400, 3.3333, 0.0, 0.02, 'low', 10.0, '7 years', 100000, 100000, 'Lend the Kenyan government money for two years. Short, simple, interest on every payday.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('Kenya Infrastructure Bond (12-year, tax-free)', 'bonds', null, 400, 4.5, 0.0, 0.05, 'medium', 13.5, '5 years', 100000, 100000, 'Pays for roads, power and water. The interest is tax-free in Kenya, which is why these sell out fast.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('Kenya 10-year Treasury Bond', 'bonds', null, 400, 4.3333, 0.0, 0.06, 'medium', 13.0, '6 years', 100000, 100000, 'Ten years of government interest. Prices dip when rates rise, but the interest keeps coming.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('Kenya 15-year Treasury Bond', 'bonds', null, 400, 4.5333, 0.0, 0.07, 'medium', 13.6, '5 years', 100000, 100000, 'Longer loan, a little more interest. You are betting Kenya keeps paying for 15 years. It always has.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('Kenya 25-year Treasury Bond', 'bonds', null, 400, 4.6667, 0.0, 0.09, 'medium', 14.0, '5 years', 100000, 100000, 'Kenya''s longest bond. The highest interest, and its price moves most when rates change.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('US 10-year Treasury Note', 'bonds', null, 1000, 3.5, 0.0, 0.07, 'low', 4.2, '17 years', 100000, 100000, 'Lend to the US government for ten years. The benchmark the whole world prices money against.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('US 30-year Treasury Bond', 'bonds', null, 1000, 3.9167, 0.0, 0.13, 'low', 4.7, '15 years', 100000, 100000, 'Thirty years of US interest. Safe to get paid back, but its price swings more than you would think.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('iShares Investment Grade Corporate Bond ETF (LQD)', 'bonds', null, 110, 0.4217, 0.0, 0.09, 'low', 4.6, '16 years', 100000, 100000, 'Lend to big, solid companies like Apple, JPMorgan and Verizon, thousands of their bonds in one buy.', 'The price barely moves. Your return is the interest, paid on every payday.', null),
  ('Apollo Private Equity', 'private_capital', null, 250000, 0.0, 0.24, 0.25, 'high', 24.0, '3 years', 500, 500, 'Buys whole companies, often unloved ones, and fixes them. About 24% a year after fees since 1990.', 'Big minimum, locked for 3 game years, and the famous firms are the ones that lasted.', 0.5),
  ('KKR Private Equity', 'private_capital', null, 250000, 0.0, 0.18, 0.22, 'high', 18.0, '4 years', 500, 500, 'The firm that invented the leveraged buyout in 1976. Buys companies with borrowed money, sells them later.', 'Big minimum, locked for 3 game years, and the famous firms are the ones that lasted.', 0.5),
  ('Carlyle Partners', 'private_capital', null, 250000, 0.0, 0.17, 0.22, 'high', 17.0, '4 years', 500, 500, 'Washington-born buyout giant. Owns pieces of airlines, hospitals and software you use every day.', 'Big minimum, locked for 3 game years, and the famous firms are the ones that lasted.', 0.5),
  ('Brookfield Private Equity', 'private_capital', null, 250000, 0.0, 0.17, 0.2, 'high', 17.0, '4 years', 500, 500, 'Canadian firm that buys businesses tied to real things: factories, services, infrastructure.', 'Big minimum, locked for 3 game years, and the famous firms are the ones that lasted.', 0.5),
  ('Blackstone Private Equity', 'private_capital', null, 250000, 0.0, 0.15, 0.18, 'high', 15.0, '5 years', 500, 500, 'The world''s biggest alternative investor: hotels, warehouses, whole companies. About 15% a year after fees.', 'Big minimum, locked for 3 game years, and the famous firms are the ones that lasted.', 0.5)
on conflict (name) do update set
  category = excluded.category, subcategory = excluded.subcategory, price = excluded.price,
  monthly_income = excluded.monthly_income, annual_drift = excluded.annual_drift,
  annual_volatility = excluded.annual_volatility, risk_level = excluded.risk_level, roi = excluded.roi,
  time_to_return = excluded.time_to_return, description = excluded.description,
  risk_education = excluded.risk_education, crash_exposure = excluded.crash_exposure;

commit;
