"""
Real funds, bonds and private capital for the Investments screen. Writes
supabase/migrations/20261222000000_real_funds_bonds_private.sql.

Change a number here and run:  python scripts/catalog/funds_data.py

How a yearly return becomes the game (app/game/market.py):
  * `ret`   average yearly total return, in %.
  * `pay`   the part paid out (dividends, bond interest), in % of the price. It lands on
            paydays as income (assets.monthly_income per unit = price x pay / 12).
  * The rest is price growth (annual_drift), with `swing` as the yearly volatility.
  * `crash` how much of a stock market crash or bull run reaches it (1 = all of it).

Figures are rounded long-run averages from public sources as known in late 2025:
about 20 years where the fund is that old, otherwise since it started. Bond rates
are approximate coupons/yields at that time. Prices are rough share prices, or the
minimum ticket for hedge funds and private capital. Past returns are no promise,
and the game says so on screen.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'supabase/migrations/20261222000000_real_funds_bonds_private.sql'

# name, subcategory, price, ret %, pay %, swing, risk, crash, description
FUNDS = [
    # --- index funds: the whole market in one buy
    ('SPDR S&P 500 ETF (SPY)', 'Index funds', 680, 10.5, 1.1, 0.16, 'medium', 1.0,
     "America's 500 biggest companies in one fund. The one Warren Buffett tells normal people to buy."),
    ('Invesco QQQ Trust (QQQ)', 'Index funds', 600, 15.0, 0.5, 0.22, 'medium', 1.2,
     'The 100 biggest non-bank companies on the Nasdaq: mostly tech. Higher highs, deeper dips.'),
    ('Vanguard Total Stock Market ETF (VTI)', 'Index funds', 330, 10.0, 1.2, 0.17, 'medium', 1.0,
     'Every listed US company, big and small, about 3,600 of them. You own a slice of all of it.'),
    ('Vanguard Total International Stock ETF (VXUS)', 'Index funds', 72, 5.5, 2.9, 0.16, 'medium', 0.9,
     'Thousands of companies outside the US, from Toyota to Nestlé to Samsung. Spreads you round the world.'),
    ('iShares Russell 2000 ETF (IWM)', 'Index funds', 245, 8.0, 1.1, 0.22, 'medium', 1.2,
     "America's 2,000 smaller listed companies. More room to grow, more ways to wobble. Run by BlackRock."),
    # --- mutual funds: a manager picks for you
    ('American Funds Growth Fund of America (AGTHX)', 'Mutual funds', 85, 10.5, 0.4, 0.18, 'medium', 1.0,
     'One of the biggest actively managed funds on Earth. A team picks growing companies for you.'),
    ('Fidelity Contrafund (FCNTX)', 'Mutual funds', 23, 11.5, 0.1, 0.17, 'medium', 1.0,
     'Fidelity\'s flagship: big, well-known companies its managers think the market underrates.'),
    ('Vanguard Wellington Fund (VWELX)', 'Mutual funds', 46, 8.0, 2.3, 0.11, 'low', 0.65,
     "America's oldest balanced fund (since 1929): about two-thirds shares, one-third bonds. Calmer."),
    ('American Funds Washington Mutual (AWSHX)', 'Mutual funds', 66, 9.5, 1.4, 0.14, 'medium', 0.9,
     'Big, steady US companies that pay dividends. The sensible-shoes fund.'),
    ('American Funds Investment Company of America (AIVSX)', 'Mutual funds', 62, 10.0, 1.2, 0.16, 'medium', 1.0,
     'Running since 1934. Large, established companies, picked by a team of managers.'),
    # --- specialist funds: one sector or one thing
    ('Technology Select Sector SPDR (XLK)', 'Specialist funds', 290, 15.0, 0.6, 0.24, 'high', 1.3,
     "Just the tech companies in the S&P 500: Apple, Microsoft, Nvidia and friends. All eggs, one shiny basket."),
    ('Vanguard Information Technology ETF (VGT)', 'Specialist funds', 720, 15.5, 0.5, 0.24, 'high', 1.3,
     'About 300 US tech companies, giants and smaller ones. Great decades, brutal crashes.'),
    ('iShares Semiconductor ETF (SOXX)', 'Specialist funds', 270, 18.0, 0.6, 0.32, 'high', 1.5,
     'The chip makers behind every phone, car and AI model. The biggest returns here, and the wildest ride.'),
    ('SPDR Gold Shares (GLD)', 'Specialist funds', 380, 9.0, 0.0, 0.15, 'medium', 0.0,
     'Real gold in a vault, one share at a time. Pays nothing, but often rises when shares fall.'),
    ('Vanguard Real Estate ETF (VNQ)', 'Specialist funds', 92, 7.0, 3.8, 0.21, 'medium', 1.0,
     'Landlord without the leaking tap: offices, warehouses, flats and towers. Pays a chunky dividend.'),
    # --- hedge funds: famous firms, big tickets. The price is the minimum you put in.
    ('Citadel Wellington Fund', 'Hedge funds', 100000, 19.0, 0.0, 0.10, 'high', 0.2,
     "Ken Griffin's flagship, about 19% a year since 1990. One of the best records in finance."),
    ('Millennium Management', 'Hedge funds', 100000, 14.0, 0.0, 0.06, 'medium', 0.1,
     'Hundreds of trading teams, each on a tight leash. Famous for rarely having a bad year.'),
    ('D. E. Shaw Composite Fund', 'Hedge funds', 100000, 12.0, 0.0, 0.08, 'medium', 0.2,
     'Computer models and mathematicians trading everything. Quiet, steady, hard to get into.'),
    ('Elliott Management', 'Hedge funds', 100000, 12.0, 0.0, 0.07, 'medium', 0.2,
     'Buys stakes and pushes companies to change. Has even seized a country\'s navy ship over a debt.'),
    ('Bridgewater Pure Alpha', 'Hedge funds', 100000, 9.0, 0.0, 0.12, 'medium', 0.2,
     "Ray Dalio's fund, once the biggest hedge fund in the world. Bets on whole economies."),
]

# name, price, ret %, pay %, swing, risk, description
BONDS = [
    ('Kenya 2-year Treasury Bond', 400, 10.0, 10.0, 0.02, 'low',
     'Lend the Kenyan government money for two years. Short, simple, interest on every payday.'),
    ('Kenya Infrastructure Bond (12-year, tax-free)', 400, 13.5, 13.5, 0.05, 'medium',
     'Pays for roads, power and water. The interest is tax-free in Kenya, which is why these sell out fast.'),
    ('Kenya 10-year Treasury Bond', 400, 13.0, 13.0, 0.06, 'medium',
     'Ten years of government interest. Prices dip when rates rise, but the interest keeps coming.'),
    ('Kenya 15-year Treasury Bond', 400, 13.6, 13.6, 0.07, 'medium',
     'Longer loan, a little more interest. You are betting Kenya keeps paying for 15 years. It always has.'),
    ('Kenya 25-year Treasury Bond', 400, 14.0, 14.0, 0.09, 'medium',
     "Kenya's longest bond. The highest interest, and its price moves most when rates change."),
    ('US 10-year Treasury Note', 1000, 4.2, 4.2, 0.07, 'low',
     'Lend to the US government for ten years. The benchmark the whole world prices money against.'),
    ('US 30-year Treasury Bond', 1000, 4.7, 4.7, 0.13, 'low',
     'Thirty years of US interest. Safe to get paid back, but its price swings more than you would think.'),
    ('iShares Investment Grade Corporate Bond ETF (LQD)', 110, 4.6, 4.6, 0.09, 'low',
     'Lend to big, solid companies like Apple, JPMorgan and Verizon, thousands of their bonds in one buy.'),
]

# name, price (minimum), ret %, swing, description. Locked for 3 game years (asset_routes.LOCK_YEARS).
PRIVATE = [
    ('Apollo Private Equity', 250000, 24.0, 0.25,
     'Buys whole companies, often unloved ones, and fixes them. About 24% a year after fees since 1990.'),
    ('KKR Private Equity', 250000, 18.0, 0.22,
     'The firm that invented the leveraged buyout in 1976. Buys companies with borrowed money, sells them later.'),
    ('Carlyle Partners', 250000, 17.0, 0.22,
     'Washington-born buyout giant. Owns pieces of airlines, hospitals and software you use every day.'),
    ('Brookfield Private Equity', 250000, 17.0, 0.20,
     'Canadian firm that buys businesses tied to real things: factories, services, infrastructure.'),
    ('Blackstone Private Equity', 250000, 15.0, 0.18,
     "The world's biggest alternative investor: hotels, warehouses, whole companies. About 15% a year after fees."),
]

RETIRED = ['Balanced Mutual Fund', 'Multi-Asset Special Fund', 'Summit Hedge Fund', 'Frontier Private Capital']

FUND_RISK = {
    'Index funds': 'Past averages, not a promise. A crash can take a third off in a month; patient holders have always come back.',
    'Mutual funds': 'A manager charges fees for picking. Most fail to beat the plain index fund over 20 years.',
    'Specialist funds': 'One sector, one story. When it is out of fashion it can fall for years.',
    'Hedge funds': 'The famous names are the survivors. Many hedge funds closed after bad years.',
}


def q(s):
    return "'" + str(s).replace("'", "''") + "'"


def years(ret):
    return f"{max(1, round(72 / ret))} years" if ret > 0 else 'n/a'


def row(name, cat, sub, price, ret, pay, swing, risk, crash, desc, edu, supply):
    income = round(price * pay / 100 / 12, 4)
    drift = round((ret - pay) / 100, 4)
    return (f"  ({q(name)}, {q(cat)}, {q(sub) if sub else 'null'}, {price}, {income}, {drift}, {swing}, {q(risk)}, "
            f"{ret}, {q(years(ret))}, {supply}, {supply}, {q(desc)}, {q(edu)}, {crash if crash is not None else 'null'})")


def build():
    rows = [row(n, 'funds', s, p, r, y, v, k, c, d, FUND_RISK[s], 1000 if p >= 100000 else 100000) for n, s, p, r, y, v, k, c, d in FUNDS]
    rows += [row(n, 'bonds', None, p, r, y, v, k, None, d, 'The price barely moves. Your return is the interest, paid on every payday.', 100000)
             for n, p, r, y, v, k, d in BONDS]
    rows += [row(n, 'private_capital', None, p, r, 0.0, v, 'high', 0.5, d,
                 'Big minimum, locked for 3 game years, and the famous firms are the ones that lasted.', 500)
             for n, p, r, v, d in PRIVATE]
    retired = ', '.join(q(n) for n in RETIRED)
    values = ',\n'.join(rows)
    return f"""-- =============================================================================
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
 where p.asset_id = a.id and a.name in ({retired})
   and not exists (select 1 from public.user_assets u where u.asset_id = a.id or u.name = a.name);
delete from public.assets a
 where a.name in ({retired})
   and not exists (select 1 from public.user_assets u where u.asset_id = a.id or u.name = a.name);
update public.assets set category = 'funds', subcategory = coalesce(subcategory, 'Mutual funds')
 where category in ('mutual_funds', 'special_funds', 'hedge_funds');

-- The old Government Bond becomes the Kenya 2-year (same kind of thing, a real name).
update public.assets set name = 'Kenya 2-year Treasury Bond'
 where name = 'Government Bond' and not exists (select 1 from public.assets b where b.name = 'Kenya 2-year Treasury Bond');

insert into public.assets (name, category, subcategory, price, monthly_income, annual_drift, annual_volatility, risk_level,
                           roi, time_to_return, availability, total_supply, description, risk_education, crash_exposure)
values
{values}
on conflict (name) do update set
  category = excluded.category, subcategory = excluded.subcategory, price = excluded.price,
  monthly_income = excluded.monthly_income, annual_drift = excluded.annual_drift,
  annual_volatility = excluded.annual_volatility, risk_level = excluded.risk_level, roi = excluded.roi,
  time_to_return = excluded.time_to_return, description = excluded.description,
  risk_education = excluded.risk_education, crash_exposure = excluded.crash_exposure;

commit;
"""


if __name__ == '__main__':
    OUT.write_text(build())
    print(f'wrote {OUT.relative_to(OUT.parents[2])}: {len(FUNDS)} funds, {len(BONDS)} bonds, {len(PRIVATE)} private capital')
