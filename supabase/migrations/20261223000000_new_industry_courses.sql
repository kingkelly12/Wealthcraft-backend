-- Courses for the four ladders added with the real-employer jobs (migration 20261222000000):
-- Telecoms, Aviation, Manufacturing and Automotive. Same pattern as every other industry: a
-- certificate to the junior rung, two diplomas to mid and senior, an executive programme to the
-- top. Each counts as experience in its industry and pays a "certified" bonus while you work there
-- (app/game/courses.py). Safe to re-run: courses are skipped by title.
insert into public.courses (title, description, category, difficulty, duration_hours, cost, salary_boost, industry, tier, emoji, weeks, experience_months, pay_bonus_pct, min_months, target_job, target_gig, gig_bonus_pct)
values
  -- Telecoms: Customer Care Agent -> Network Technician -> M-PESA Product Analyst -> Head of Network Engineering -> CEO
  ('Telecom Networks Certificate', 'Masts, fibre and mobile networks, from the ground up. Climbing included.', 'telecoms', 'beginner', 30, 700, 0, 'Telecoms', 'certificate', '📡', 3, 3, 0.03, 0, 'Network Technician', null, 0),
  ('Mobile Money & Fintech Diploma', 'Payments, wallets and the products millions use every day.', 'telecoms', 'intermediate', 80, 4000, 0, 'Telecoms', 'diploma', '📲', 8, 4, 0.05, 6, 'M-PESA Product Analyst', null, 0),
  ('Network Engineering Leadership Diploma', '4G, 5G and the team that keeps a whole country connected.', 'telecoms', 'intermediate', 100, 7500, 0, 'Telecoms', 'diploma', '🗼', 10, 6, 0.06, 18, 'Head of Network Engineering', null, 0),
  ('Telecoms Executive Program', 'Spectrum, regulators and a few million subscribers. For senior leaders.', 'telecoms', 'advanced', 120, 26000, 0, 'Telecoms', 'executive', '🌐', 12, 9, 0.06, 36, 'Chief Executive Officer', null, 0),
  -- Aviation: Ground Services Agent -> Cabin Crew -> First Officer -> Captain -> Director of Flight Operations
  ('Cabin Crew Training Course', 'Safety drills, first aid and serving 300 people in a narrow aisle.', 'aviation', 'beginner', 40, 900, 0, 'Aviation', 'certificate', '🧳', 4, 3, 0.03, 0, 'Cabin Crew', null, 0),
  ('Commercial Pilot Licence', 'Ground school, simulators and real hours in the right-hand seat.', 'aviation', 'intermediate', 150, 12000, 0, 'Aviation', 'diploma', '🛫', 12, 4, 0.05, 6, 'First Officer', null, 0),
  ('Airline Transport Pilot Licence', 'The licence that puts you in command. Thousands of hours and one hard exam.', 'aviation', 'intermediate', 160, 15000, 0, 'Aviation', 'diploma', '👨‍✈️', 12, 6, 0.06, 18, 'Captain', null, 0),
  ('Aviation Leadership Program', 'Fleets, crews and safety for a whole airline. For senior captains.', 'aviation', 'advanced', 120, 24000, 0, 'Aviation', 'executive', '✈️', 12, 9, 0.06, 36, 'Director of Flight Operations', null, 0),
  -- Manufacturing: Production Line Operator -> Quality Control Technician -> Brewing Engineer -> Plant Manager -> Managing Director
  ('Quality Control Certificate', 'Tests, tolerances and the confidence to stop a whole line.', 'manufacturing', 'beginner', 30, 450, 0, 'Manufacturing', 'certificate', '🔬', 3, 3, 0.03, 0, 'Quality Control Technician', null, 0),
  ('Brewing & Process Science Diploma', 'Fermentation, chemistry and recipes made at scale.', 'manufacturing', 'intermediate', 80, 4000, 0, 'Manufacturing', 'diploma', '🍺', 8, 4, 0.05, 6, 'Brewing Engineer', null, 0),
  ('Lean Plant Management Diploma', 'Run a factory: output, safety, waste and people.', 'manufacturing', 'intermediate', 100, 7000, 0, 'Manufacturing', 'diploma', '🏭', 10, 6, 0.06, 18, 'Plant Manager', null, 0),
  ('Manufacturing Executive Program', 'Brands, factories and the board behind them. For senior plant leaders.', 'manufacturing', 'advanced', 120, 22000, 0, 'Manufacturing', 'executive', '📦', 12, 9, 0.06, 36, 'Managing Director', null, 0),
  -- Automotive: Assembly Technician -> Service Technician -> Automotive Engineer -> Senior Battery Engineer -> VP of Manufacturing / Chief Engineer
  ('Motor Vehicle Mechanics Certificate', 'Engines, brakes and diagnostics. Your way off the line and into the workshop.', 'automotive', 'beginner', 30, 600, 0, 'Automotive', 'certificate', '🔧', 3, 3, 0.03, 0, 'Service Technician', null, 0),
  ('Automotive Engineering Diploma', 'Design, testing and the maths behind every car on the road.', 'automotive', 'intermediate', 90, 5000, 0, 'Automotive', 'diploma', '🚗', 9, 4, 0.05, 6, 'Automotive Engineer', null, 0),
  ('Electric Vehicle & Battery Systems Diploma', 'Cells, packs and charging: the future, with very high voltage.', 'automotive', 'intermediate', 100, 8500, 0, 'Automotive', 'diploma', '🔋', 10, 6, 0.06, 18, 'Senior Battery Engineer', null, 0),
  ('Automotive Executive Program', 'Factories, supply chains and the next generation of cars. For senior engineers.', 'automotive', 'advanced', 120, 26000, 0, 'Automotive', 'executive', '🏁', 12, 9, 0.06, 36, 'VP of Manufacturing', null, 0)
on conflict (title) do nothing;
