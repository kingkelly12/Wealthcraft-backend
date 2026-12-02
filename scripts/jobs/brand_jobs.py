"""
Jobs at real employers: ten of Kenya's biggest companies and ten of the world's, plus a few
well-known names players will recognise. Each job sits on an industry ladder (entry -> junior ->
mid -> senior -> executive, see app/game/careers.py), so the same experience rules apply.

Titles on the existing ladders are reused on purpose: courses point at job titles
(courses.target_job), so "Junior Developer" at Safaricom is reached by the same bootcamp as
"Junior Developer" anywhere else. Four new industries get full ladders of their own.

Run:  python3 scripts/jobs/brand_jobs.py > supabase/migrations/20261222000000_brand_jobs.sql
"""
import sys

KE, WORLD = 'kenya', 'global'

# (title, industry, company, region, annual salary, level, description)
J = [
    # ------------------------------------------------------------- Telecoms (new ladder)
    ('Customer Care Agent', 'Telecoms', 'Safaricom', KE, 30000, 'entry', 'M-PESA reversals, data bundles and "my line is blocked" all day long.'),
    ('Shop Sales Executive', 'Telecoms', 'Airtel Kenya', KE, 29000, 'entry', 'Phones, SIM swaps and the bundle that is "best value", every time.'),
    ('Network Technician', 'Telecoms', 'Safaricom', KE, 46000, 'junior', 'Masts, fibre and a 3am call when a whole county loses signal.'),
    ('M-PESA Product Analyst', 'Telecoms', 'Safaricom', KE, 78000, 'mid', 'Millions of payments a day, and you decide what the next feature is.'),
    ('Head of Network Engineering', 'Telecoms', 'Safaricom', KE, 122000, 'senior', 'Keep 4G and 5G up from Turkana to the coast.'),
    ('Chief Executive Officer', 'Telecoms', 'Safaricom', KE, 260000, 'executive', 'The biggest company in East Africa, and every subscriber has an opinion.'),
    # ------------------------------------------------------------- Aviation (new ladder)
    ('Ground Services Agent', 'Aviation', 'Kenya Airways', KE, 31000, 'entry', 'Check-in, boarding passes and one suitcase that weighs 31kg.'),
    ('Cabin Crew', 'Aviation', 'Kenya Airways', KE, 44000, 'junior', 'Nairobi to London, Lagos and Bangkok, with a smile at 37,000 feet.'),
    ('Cabin Crew', 'Aviation', 'Emirates', WORLD, 52000, 'junior', 'A Dubai base, a famous red hat and a lot of time zones.'),
    ('First Officer', 'Aviation', 'Kenya Airways', KE, 92000, 'mid', 'The right-hand seat of a Dreamliner. The captain still picks the music.'),
    ('Captain', 'Aviation', 'Kenya Airways', KE, 150000, 'senior', 'Four stripes, a few hundred passengers and the final say.'),
    ('Director of Flight Operations', 'Aviation', 'Kenya Airways', KE, 215000, 'executive', 'Every pilot, every route and every delay report.'),
    # ------------------------------------------------------------- Manufacturing (new ladder)
    ('Production Line Operator', 'Manufacturing', 'East African Breweries', KE, 32000, 'entry', 'Bottles, cans and a very loud packaging line.'),
    ('Machine Operator', 'Manufacturing', 'BAT Kenya', KE, 31000, 'entry', 'Shift work on a factory floor that never stops.'),
    ('Quality Control Technician', 'Manufacturing', 'East African Breweries', KE, 45000, 'junior', 'Taste panels, lab tests and saying no to a whole batch.'),
    ('Quality Control Technician', 'Manufacturing', 'Coca-Cola', WORLD, 47000, 'junior', 'Making sure every bottle tastes exactly like the last one.'),
    ('Brewing Engineer', 'Manufacturing', 'East African Breweries', KE, 82000, 'mid', 'Science, steel tanks and a recipe older than you.'),
    ('Plant Manager', 'Manufacturing', 'BAT Kenya', KE, 125000, 'senior', 'A whole factory, its safety record and its targets.'),
    ('Plant Manager', 'Manufacturing', 'Unilever', WORLD, 130000, 'senior', 'Soap, tea and toothpaste for half the region, made on your watch.'),
    ('Managing Director', 'Manufacturing', 'East African Breweries', KE, 235000, 'executive', 'The brands in every bar in the country, and the board behind them.'),
    # ------------------------------------------------------------- Automotive (new ladder)
    ('Assembly Technician', 'Automotive', 'Toyota', WORLD, 34000, 'entry', 'Bolts, torque wrenches and the famous Toyota way.'),
    ('Service Technician', 'Automotive', 'Toyota', WORLD, 47000, 'junior', 'Every Land Cruiser in Nairobi passes through your hands eventually.'),
    ('Automotive Engineer', 'Automotive', 'Tesla', WORLD, 98000, 'mid', 'Electric drivetrains and very short deadlines.'),
    ('Senior Battery Engineer', 'Automotive', 'Tesla', WORLD, 148000, 'senior', 'More range, faster charging, fewer fires. In that order.'),
    ('VP of Manufacturing', 'Automotive', 'Tesla', WORLD, 255000, 'executive', 'Gigafactories, robots and production targets that move every week.'),
    ('Chief Engineer', 'Automotive', 'Toyota', WORLD, 240000, 'executive', 'The next generation of the world''s best-selling cars.'),

    # ------------------------------------------------------------- Tech
    ('Customer Support Rep', 'Tech', 'Microsoft', WORLD, 41000, 'entry', 'Passwords, licences and "it was working yesterday".'),
    ('Junior Developer', 'Tech', 'Safaricom', KE, 62000, 'junior', 'Build the apps millions of Kenyans open every day.'),
    ('Junior Developer', 'Tech', 'Microsoft', WORLD, 72000, 'junior', 'Your first pull request, reviewed by twelve people at the Nairobi development centre.'),
    ('Software Engineer', 'Tech', 'Google', WORLD, 112000, 'mid', 'Code that runs for billions of people. No pressure.'),
    ('Software Engineer', 'Tech', 'Amazon', WORLD, 106000, 'mid', 'Ship it, measure it, ship it again.'),
    ('Software Engineer', 'Tech', 'M-KOPA', KE, 88000, 'mid', 'Pay-as-you-go phones and solar, built for millions of customers.'),
    ('Senior Software Engineer', 'Tech', 'NVIDIA', WORLD, 165000, 'senior', 'The chips behind every AI model, and the software that drives them.'),
    ('Senior Software Engineer', 'Tech', 'Meta', WORLD, 158000, 'senior', 'Features for WhatsApp, Instagram and Facebook, used by billions.'),
    ('Senior Software Engineer', 'Tech', 'Apple', WORLD, 160000, 'senior', 'Secret projects, beautiful code and you can''t tell anyone.'),
    ('Chief Technology Officer', 'Tech', 'Safaricom', KE, 240000, 'executive', 'M-PESA, the network and the tech teams behind them.'),

    # ------------------------------------------------------------- Finance
    ('Bank Teller', 'Finance', 'KCB Bank', KE, 32000, 'entry', 'Deposits, withdrawals and the month-end queue out of the door.'),
    ('Bank Teller', 'Finance', 'Equity Bank', KE, 32000, 'entry', 'Serving everyone from market traders to big businesses.'),
    ('Bank Teller', 'Finance', 'Co-operative Bank', KE, 31000, 'entry', 'Saccos, farmers and a lot of very loyal customers.'),
    ('Bank Teller', 'Finance', 'NCBA', KE, 33000, 'entry', 'Cash, cards and the M-Shwari questions.'),
    ('Bank Teller', 'Finance', 'Absa Bank Kenya', KE, 33000, 'entry', 'A big red logo and customers who want it done fast.'),
    ('Junior Accountant', 'Finance', 'Equity Bank', KE, 52000, 'junior', 'Reconciliations for one of the biggest banks in Africa.'),
    ('Financial Analyst', 'Finance', 'KCB Bank', KE, 76000, 'mid', 'Loan books, forecasts and a branch network across the region.'),
    ('Financial Analyst', 'Finance', 'JPMorgan Chase', WORLD, 96000, 'mid', 'Models, markets and a building full of very fast talkers.'),
    ('Investment Analyst', 'Finance', 'JPMorgan Chase', WORLD, 138000, 'senior', 'Billion-dollar deals, and your spreadsheet is in the room.'),
    ('Investment Analyst', 'Finance', 'Berkshire Hathaway', WORLD, 142000, 'senior', 'Patient money, annual letters and a lot of reading.'),
    ('Chief Financial Officer', 'Finance', 'Equity Bank', KE, 225000, 'executive', 'Every shilling across six countries, and the auditors who check it.'),
    ('Chief Financial Officer', 'Finance', 'KCB Bank', KE, 225000, 'executive', 'The balance sheet of Kenya''s biggest bank.'),

    # ------------------------------------------------------------- Retail
    ('Retail Associate', 'Retail', 'Naivas', KE, 29000, 'entry', 'Shelves, tills and the Saturday morning rush.'),
    ('Retail Associate', 'Retail', 'Quickmart', KE, 28000, 'entry', 'Fresh produce, loyalty points and a queue that never ends.'),
    ('Retail Associate', 'Retail', 'Carrefour', WORLD, 30000, 'entry', 'Big store, big trolleys, big weekend.'),
    ('Retail Associate', 'Retail', 'Walmart', WORLD, 32000, 'entry', 'The biggest retailer on Earth, one shelf at a time.'),
    ('Store Specialist', 'Retail', 'Apple', WORLD, 36000, 'entry', 'Demos, setups and people who just dropped their phone in a toilet.'),
    ('Assistant Store Manager', 'Retail', 'Naivas', KE, 40000, 'junior', 'Rotas, stock counts and covering every sick day.'),
    ('Assistant Store Manager', 'Retail', 'Walmart', WORLD, 44000, 'junior', 'Open, close and keep a supercentre running.'),
    ('Store Manager', 'Retail', 'Carrefour', WORLD, 60000, 'mid', 'Your hypermarket, your targets, your team of a hundred.'),
    ('Store Manager', 'Retail', 'Walmart', WORLD, 65000, 'mid', 'A store the size of a stadium, and you run it.'),
    ('Regional Manager', 'Retail', 'Naivas', KE, 92000, 'senior', 'Twenty branches and a lot of time on Thika Road.'),
    ('Head of Retail Operations', 'Retail', 'Walmart', WORLD, 185000, 'executive', 'Thousands of stores, and the numbers from every one.'),

    # ------------------------------------------------------------- Logistics
    ('Delivery Driver', 'Logistics', 'Amazon', WORLD, 36000, 'entry', 'A van, a route and 180 parcels before sunset.'),
    ('Delivery Driver', 'Logistics', 'DHL', WORLD, 35000, 'entry', 'Yellow van, red logo, urgent envelopes.'),
    ('Warehouse Team Lead', 'Logistics', 'Amazon', WORLD, 45000, 'junior', 'Scanners, robots and a crew of twelve on the night shift.'),
    ('Logistics Coordinator', 'Logistics', 'DHL', WORLD, 58000, 'mid', 'Air freight, customs forms and a shipment that is always "in transit".'),
    ('Logistics Coordinator', 'Logistics', 'Kenya Ports Authority', KE, 56000, 'mid', 'Ships in, containers out, at the gateway to East Africa.'),
    ('Supply Chain Manager', 'Logistics', 'Amazon', WORLD, 102000, 'senior', 'Getting anything anywhere by tomorrow. Every day.'),
    ('VP of Supply Chain', 'Logistics', 'Amazon', WORLD, 205000, 'executive', 'The most famous delivery network in the world.'),

    # ------------------------------------------------------------- Energy
    ('Plant Operator Trainee', 'Energy', 'KenGen', KE, 35000, 'entry', 'Geothermal wells at Olkaria and a lot of steam.'),
    ('Field Technician', 'Energy', 'Kenya Power', KE, 46000, 'junior', 'Poles, transformers and restoring power in the rain.'),
    ('Field Technician', 'Energy', 'KenGen', KE, 47000, 'junior', 'Dams, turbines and wells across the Rift Valley.'),
    ('Process Engineer', 'Energy', 'Saudi Aramco', WORLD, 108000, 'mid', 'The world''s biggest oil company, and its biggest plants.'),
    ('Process Engineer', 'Energy', 'Shell', WORLD, 98000, 'mid', 'Refineries, LNG and the energy transition, all at once.'),
    ('Operations Manager', 'Energy', 'KenGen', KE, 115000, 'senior', 'Most of the country''s electricity comes through your plants.'),
    ('Operations Manager', 'Energy', 'Saudi Aramco', WORLD, 142000, 'senior', 'Millions of barrels a day and not one surprise allowed.'),
    ('Chief Executive Officer', 'Energy', 'Kenya Power', KE, 230000, 'executive', 'Every home, every meter and every blackout headline.'),

    # ------------------------------------------------------------- Healthcare
    ('Care Assistant', 'Healthcare', 'Aga Khan University Hospital', KE, 30000, 'entry', 'Patients first, every shift.'),
    ('Pharmacy Technician', 'Healthcare', 'Aga Khan University Hospital', KE, 41000, 'junior', 'Prescriptions, stock and a very precise pill counter.'),
    ('Registered Nurse', 'Healthcare', 'The Nairobi Hospital', KE, 72000, 'mid', 'Long shifts on busy wards and patients who remember your name.'),
    ('Registered Nurse', 'Healthcare', 'Aga Khan University Hospital', KE, 74000, 'mid', 'Teaching hospital, high standards, real impact.'),
    ('Registered Nurse', 'Healthcare', 'UnitedHealth Group', WORLD, 86000, 'mid', 'Care for patients across one of the world''s biggest health networks.'),
    ('Nurse Manager', 'Healthcare', 'Aga Khan University Hospital', KE, 100000, 'senior', 'A whole ward, its rota and its emergencies.'),
    ('Hospital Director', 'Healthcare', 'The Nairobi Hospital', KE, 190000, 'executive', 'Budgets, boards and a hospital that never sleeps.'),

    # ------------------------------------------------------------- Hospitality
    ('Barista', 'Hospitality', 'Java House', KE, 28000, 'entry', 'Kenyan coffee, breakfast rushes and a very famous milkshake.'),
    ('Barista', 'Hospitality', 'Starbucks', WORLD, 30000, 'entry', 'Names spelt creatively on every cup.'),
    ('Shift Supervisor', 'Hospitality', 'Java House', KE, 36000, 'junior', 'Keys, rota and every complaint about the Wi-Fi.'),
    ('Restaurant Manager', 'Hospitality', 'Java House', KE, 52000, 'mid', 'A full branch, a lunch rush and a weekend brunch crowd.'),
    ('Hotel Operations Manager', 'Hospitality', 'Serena Hotels', KE, 80000, 'senior', 'Safari lodges, city hotels and guests from everywhere.'),
    ('Hotel Operations Manager', 'Hospitality', 'Marriott', WORLD, 88000, 'senior', 'Hundreds of rooms, a points programme and very high standards.'),
    ('General Manager', 'Hospitality', 'Serena Hotels', KE, 130000, 'executive', 'The whole hotel answers to you, and so do the reviews.'),

    # ------------------------------------------------------------- Marketing
    ('Social Media Assistant', 'Marketing', 'Nation Media Group', KE, 32000, 'entry', 'Headlines, hashtags and the comments section.'),
    ('Social Media Assistant', 'Marketing', 'Meta', WORLD, 38000, 'entry', 'You work for the apps you scroll all day. Ironic.'),
    ('Marketing Coordinator', 'Marketing', 'Coca-Cola', WORLD, 48000, 'junior', 'Campaigns for the most famous drink in the world.'),
    ('Marketing Coordinator', 'Marketing', 'East African Breweries', KE, 46000, 'junior', 'Launches, events and very popular sponsorships.'),
    ('Marketing Manager', 'Marketing', 'Safaricom', KE, 88000, 'mid', 'Adverts the whole country quotes back to you.'),
    ('Marketing Manager', 'Marketing', 'Unilever', WORLD, 90000, 'mid', 'Soap, tea and a budget bigger than some countries.'),
    ('Head of Brand', 'Marketing', 'Coca-Cola', WORLD, 132000, 'senior', 'The red, the logo and every billboard.'),
    ('Head of Brand', 'Marketing', 'Safaricom', KE, 125000, 'senior', 'The green that every Kenyan recognises.'),
    ('Chief Marketing Officer', 'Marketing', 'Unilever', WORLD, 215000, 'executive', 'Hundreds of brands and the boardroom behind them.'),

    # ------------------------------------------------------------- Education
    ('Teaching Assistant', 'Education', 'Strathmore University', KE, 28000, 'entry', 'Tutorials, marking and students who email at midnight.'),
    ('Teacher', 'Education', 'Brookhouse School', KE, 48000, 'junior', 'Small classes, big expectations.'),
    ('Head of Department', 'Education', 'Strathmore University', KE, 64000, 'mid', 'Your subject, your lecturers, your exam results.'),
    ('Deputy Principal', 'Education', 'Brookhouse School', KE, 84000, 'senior', 'Timetables, discipline and parents at the gate.'),

    # ------------------------------------------------------------- Construction
    ('Construction Labourer', 'Construction', 'China Road and Bridge Corporation', WORLD, 31000, 'entry', 'Highways, railways and very early starts.'),
    ('Electrician', 'Construction', 'China Road and Bridge Corporation', WORLD, 64000, 'mid', 'Lighting and power for the roads everyone drives on.'),
    ('Site Manager', 'Construction', 'China Road and Bridge Corporation', WORLD, 95000, 'senior', 'A whole expressway, its safety and its deadline.'),
    ('Apprentice Electrician', 'Construction', 'Bamburi Cement', KE, 38000, 'junior', 'Learning the trade at the country''s best-known cement maker.'),

    # ------------------------------------------------------------- Creative
    ('Production Assistant', 'Creative', 'Nation Media Group', KE, 29000, 'entry', 'Call sheets, cameras and the evening news.'),
    ('Graphic Designer', 'Creative', 'Nation Media Group', KE, 45000, 'junior', 'Front pages, social posts and a deadline every night.'),
    ('UX Designer', 'Creative', 'Google', WORLD, 94000, 'mid', 'Make apps for billions of people a little easier to use.'),
    ('UX Designer', 'Creative', 'Apple', WORLD, 96000, 'mid', 'Every pixel argued over in very quiet meetings.'),
    ('Creative Director', 'Creative', 'Apple', WORLD, 142000, 'senior', 'Adverts people actually want to watch.'),

    # ------------------------------------------------------------- Public Service
    ('Administrative Clerk', 'Public Service', 'Kenya Revenue Authority', KE, 31000, 'entry', 'iTax forms and a lot of panicked June 30th visitors.'),
    ('Policy Officer', 'Public Service', 'Kenya Revenue Authority', KE, 45000, 'junior', 'Tax rules, reports and public consultations.'),
    ('Programme Manager', 'Public Service', 'Kenya Revenue Authority', KE, 63000, 'mid', 'Big public projects with a lot of stakeholders.'),
    ('Department Head', 'Public Service', 'Kenya Revenue Authority', KE, 98000, 'senior', 'Hundreds of staff and targets in the billions.'),
]

# Gigs at real platforms: (title, industry, company, region, weekly pay, hours a week, sanity a week, description)
G = [
    ('Rideshare Driver', 'Gig economy', 'Uber', WORLD, 145, 12, -2, 'Evenings and weekends. Five stars or bust.'),
    ('Rideshare Driver', 'Gig economy', 'Bolt', WORLD, 140, 12, -2, 'Quick trips across town and a passenger who wants the aux.'),
    ('Food Delivery Rider', 'Gig economy', 'Glovo', WORLD, 95, 10, -1, 'The yellow box, the traffic and fries that must arrive warm.'),
    ('Food Delivery Rider', 'Gig economy', 'Uber Eats', WORLD, 98, 10, -1, 'Lunch rush, dinner rush and a lot of stairs.'),
]


def q(s):
    return "'" + str(s).replace("'", "''") + "'"


def check():
    keys = [(t, c) for t, _, c, *_ in J + G]
    assert len(keys) == len(set(keys)), 'duplicate (title, company)'
    levels = ('entry', 'junior', 'mid', 'senior', 'executive')
    for t, ind, c, reg, sal, lvl, desc in J:
        assert reg in (KE, WORLD) and lvl in levels and 20000 <= sal <= 300000, t
    # Every new industry is a full ladder (every rung has at least one job).
    for ind in ('Telecoms', 'Aviation', 'Manufacturing', 'Automotive'):
        have = {lvl for _, i, _, _, _, lvl, _ in J if i == ind}
        assert have == set(levels), (ind, have)


def sql():
    months = {'entry': 0, 'junior': 6, 'mid': 18, 'senior': 36, 'executive': 60}
    rows = ',\n'.join(
        f"  ({q(t)}, {q(ind)}, {q(c)}, {sal}, {q(lvl)}, {months[lvl]}, {q(desc)}, 'job', 0, null, 0, {q(reg)})"
        for t, ind, c, reg, sal, lvl, desc in J)
    rows += ',\n' + ',\n'.join(
        f"  ({q(t)}, {q(ind)}, {q(c)}, 0, 'entry', 0, {q(desc)}, 'gig', {pay}, {hours}, {sanity}, {q(reg)})"
        for t, ind, c, reg, pay, hours, sanity, desc in G)
    kenyan = sorted({c for _, _, c, r, *_ in J if r == KE})
    world = sorted({c for _, _, c, r, *_ in J if r == WORLD})
    return f"""-- =============================================================================
-- {len(J)} jobs and {len(G)} gigs at real employers (generated by scripts/jobs/brand_jobs.py).
-- Kenyan: {', '.join(kenyan)}.
-- Global: {', '.join(world)}.
-- New ladders: Telecoms, Aviation, Manufacturing, Automotive. Safe to re-run.
-- =============================================================================

-- Where an employer is from, so the Job Centre can filter by Kenyan or global brands.
alter table public.job_market add column if not exists brand_region text;
alter table public.job_market drop constraint if exists job_market_brand_region_check;
alter table public.job_market add constraint job_market_brand_region_check
  check (brand_region is null or brand_region in ('kenya', 'global'));

insert into public.job_market (title, industry, company, salary, level, experience_months, description, kind, weekly_pay, hours_per_week, sanity_per_week, brand_region) values
{rows}
on conflict (title, company) do update set
  industry = excluded.industry, salary = excluded.salary, level = excluded.level,
  experience_months = excluded.experience_months, description = excluded.description,
  brand_region = excluded.brand_region, kind = excluded.kind, weekly_pay = excluded.weekly_pay,
  hours_per_week = excluded.hours_per_week, sanity_per_week = excluded.sanity_per_week;
"""


if __name__ == '__main__':
    check()
    if '--count' in sys.argv:
        from collections import Counter
        print(len(J), 'jobs,', len({j[2] for j in J}), 'companies')
        print(Counter(j[3] for j in J))
        print(Counter(j[1] for j in J))
    else:
        sys.stdout.write(sql())
