-- Adulting Life Events Seed File (Total: 236; 61-120 also in migration 20261126000000, 121-156 in 20261202000000, 157-236 in 20261212000000)
-- Generated for "Adulting"
-- Themes: Work, Finance, Social, Domestic, Health, Existential

BEGIN;


-- Safe to re-run: each event is skipped if one with the same title exists.

-- 1. The Dental Gamble (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Dental Gamble', 'You feel a twinge in your molar. Pay now or pray later?', 'challenge', -200.00, 0, 0, -10, 'Smile', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Dental Gamble')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Ignore it and pray', 'You turn up the music to drown out the pain.', 0, 0, 1),
    ('Book the dentist', 'You pay the copay. You survive.', 200, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 2. The Subscription Vampire (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Subscription Vampire', 'You are paying for a gym you haven''t visited since 2023.', 'neutral', -45.00, 0, 0, -5, 'CreditCard', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Subscription Vampire')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('The Great Purge', 'You cancel everything. Silence is free.', 0, 45, 1),
    ('Keep ''em', 'At least you can watch "The Office" again.', 45, 2, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 3. Therapy vs. Savings (Finance/Health)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Therapy vs. Savings', 'Existential dread is hitting hard. Budget allows for one.', 'challenge', -150.00, 0, 0, 20, 'Heart', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Therapy vs. Savings')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Go to Therapy', 'You cry for 50 minutes. It helps.', 150, 10, 1),
    ('Raw dog reality', 'You bottle it up. Free but heavy.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 4. The Destination Wedding (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Destination Wedding', 'Your cousin is getting married in Bali. The flight is $2,000.', 'opportunity', -2000.00, 0, 0, 10, 'Plane', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Destination Wedding')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Go (YOLO)', 'Great photos, empty wallet.', 2000, 15, 1),
    ('Decline politely', 'You send a toaster and stay home.', 50, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 5. The "Buy Now Pay Later" Trap (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The "Buy Now Pay Later" Trap', 'A shiny gadget, in four easy payments of $50.', 'opportunity', 0, 0, 0, 5, 'ShoppingBag', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The "Buy Now Pay Later" Trap')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Split it up!', 'Future You hates Present You.', 50, 5, 1),
    ('Wait', 'Delayed gratification is boring.', 0, 2, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 6. The Student Loan Email (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Student Loan Email', 'An email: "ACTION REQUIRED: recertify your income plan."', 'neutral', 0, 0, 0, -15, 'FileText', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Student Loan Email')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Do the paperwork', '3 hours later, you are safe.', 0, 5, 1),
    ('Ignore it', 'Future panic awaits.', 0, -10, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 7. The Avocado Toast Moment (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Avocado Toast Moment', 'Your friends invite you to a bottomless brunch. It''s $50 minimum.', 'opportunity', -50.00, 0, 0, 10, 'Coffee', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Avocado Toast Moment')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Go to brunch', 'Mediocre toast, top tier gossip.', 50, 8, 1),
    ('Eat leftovers', 'Responsible but lonely.', 0, -2, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 8. The Check Engine Light (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Check Engine Light', 'An orange light is on, and there''s a weird clunking sound.', 'emergency', -400.00, 0, 0, -20, 'Tool', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Check Engine Light')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Turn up the radio', 'Can''t hear it, not happening.', 0, 0, 1),
    ('Go to a mechanic', 'Safe, but expensive.', 400, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 9. The 9 PM Email (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The 9 PM "Urgent" Email', 'It''s Friday at 9pm. Your boss needs a report by Monday morning.', 'challenge', 0, 0, 0, -10, 'Mail', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The 9 PM "Urgent" Email')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Reply on Monday', 'Reply Monday. Enjoy weekend.', 0, 5, 1),
    ('Do it', 'Work late. No bonus.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 10. The "Voluntold" Committee (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The "Voluntold" Committee', 'Your boss needs someone to lead the "Office Fun" committee.', 'neutral', 0, 0, 0, -5, 'Users', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The "Voluntold" Committee')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Accept the burden', 'Lose 5 hours/week.', 0, 2, 1),
    ('Stare at the floor', 'Avoid eye contact. Freedom!', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 11. Return to Office Mandate (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Return to Office Mandate', 'The CEO misses "hallway collisions". Everyone must be in the office three days a week.', 'challenge', -100.00, 0, 0, -10, 'Briefcase', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Return to Office Mandate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Buy a train pass', 'Commute is brutal.', 100, 0, 1),
    ('Fight to stay remote', 'Might work or get labeled.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 12. The LinkedIn Gloat Post (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The LinkedIn Gloat Post', 'Your nemesis just made a "30 Under 30" list.', 'neutral', 0, 0, 0, -5, 'Linkedin', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The LinkedIn Gloat Post')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Congratulate', 'Fake smiles.', 0, 2, 1),
    ('Mute and scroll', 'Inner peace.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 13. Pizza Party (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Pizza Party', 'Record profits! Your reward: lukewarm pepperoni.', 'neutral', 0, 0, 0, -5, 'Pizza', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Pizza Party')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Eat pizza', 'Free food.', 0, 2, 1),
    ('Skip it', 'Sad desk salad protest.', 0, 3, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 14. Spinach Standoff (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Spinach Standoff', 'A bag of rotting spinach is judging you from the fridge.', 'neutral', 0, 0, 0, -2, 'Leaf', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Spinach Standoff')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Cook it', 'Health god.', 0, 5, 1),
    ('Order Thai', 'Spinach dies.', 40, 3, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 15. The YouTube Ph.D. (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The YouTube Ph.D.', 'Your sink is clogged.', 'challenge', -15.00, 0, 0, -5, 'Youtube', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The YouTube Ph.D.')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('DIY', 'Feel powerful.', 15, 10, 1),
    ('Call a plumber', 'Solved but pricey.', 150, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 16. IKEA Meltdown (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The IKEA Meltdown', '5,000 parts, no words.', 'challenge', 0, 0, 0, -10, 'Hammer', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The IKEA Meltdown')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Hire TaskRabbit', 'Money well spent.', 100, 5, 1),
    ('DIY', 'Leans to the left.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 17. Laundry Mountain (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Laundry Mountain', 'You''re out of clean underwear.', 'neutral', 0, 0, 0, -5, 'Shirt', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Laundry Mountain')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Do the washing', 'Accomplished.', 5, 5, 1),
    ('Buy new ones', 'Lazy but effective.', 20, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 18. Plant Parent (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Plant Parent', 'Your succulent is looking sad.', 'neutral', -20.00, 0, 0, 5, 'Flower', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Plant Parent')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Buy a fake one', 'Pragmatic.', 20, 0, 1),
    ('Research', 'Hope it lives.', 0, 2, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 19. Internet Outage (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Internet Outage', 'Your Wi-Fi is down.', 'emergency', 0, 0, 0, -20, 'WifiOff', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Internet Outage')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Call support', 'Hold music.', 0, -5, 1),
    ('Hotspot', 'Expensive data.', 20, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 20. Grocery Tetris (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Grocery Tetris', 'You have 15 bags of shopping. One trip?', 'neutral', 0, 0, 0, -5, 'ShoppingBag', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Grocery Tetris')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('One trip', 'Heroic.', 0, 5, 1),
    ('Two trips', 'Shame.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 21. Zoom Cat Filter (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Zoom Cat Filter', 'You are stuck as a cat in a serious meeting.', 'challenge', 0, 0, 0, -10, 'Video', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Zoom Cat Filter')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Embrace it', 'Accept your feline fate.', 0, 5, 1),
    ('Panic and leave', 'Fake a connection error.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 22. "Reply All" Apocalypse (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Reply All Apocalypse', 'You hit Reply All on a snarky comment meant for one person.', 'emergency', 0, 0, 0, -25, 'AlertTriangle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Reply All Apocalypse')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Own it', 'Claim it was satire.', 0, -5, 1),
    ('Hide', 'Turn off phone.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 23. Forgot to Mute (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Forgot to Mute', 'You sighed loudly while the CEO was talking.', 'challenge', 0, 0, 0, -15, 'MicOff', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Forgot to Mute')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Pretend it wasn''t you', 'Gaslight the room.', 0, 0, 1),
    ('Apologise', 'Awkward silence.', 0, -2, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 24. Printer Jam (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Printer Jam', 'PC Load Letter? What does that mean?', 'neutral', 0, 0, 0, -5, 'Printer', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Printer Jam')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Kick it', 'Percussive maintenance.', 0, 2, 1),
    ('Call IT', 'Submit a ticket.', 0, -2, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 25. Coworker Oversharing (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Coworker Oversharing', 'Dave is talking about his divorce... again.', 'neutral', 0, 0, 0, -10, 'MessageSquare', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Coworker Oversharing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Listen knowingly', 'You are now his therapist.', 0, -5, 1),
    ('Fake phone call', 'Escape!', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 26. Performance Review (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Performance Review', 'Time to justify your existence.', 'challenge', 0, 0, 0, -15, 'Clipboard', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Performance Review')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Hype yourself', 'Confidence is key.', 0, 5, 1),
    ('Panic', 'Sweat through shirt.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 27. Free Snacks vs Dignity (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Free Snacks', 'Leftover sandwiches from a client meeting.', 'opportunity', 0, 0, 0, 0, 'Coffee', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Free Snacks')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Take them all', 'Groceries for the week.', 0, 10, 1),
    ('Abstain', 'Keep your pride.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 28. "Quick Sync" (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The "Quick Sync"', 'Your manager sends a calendar invite with no subject.', 'challenge', 0, 0, 0, -10, 'Calendar', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The "Quick Sync"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Prepare for the worst', 'Anxiety spike.', 0, -5, 1),
    ('Assume it''s fine', 'Ignorance is bliss.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 29. Jargon Overload (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Jargon Overload', 'Your manager says: "Let''s circle back and synergise the low-hanging fruit."', 'neutral', 0, 0, 0, -5, 'Hash', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Jargon Overload')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Nod along', 'Dissociate.', 0, 0, 1),
    ('Use more jargon', 'Become the problem.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 30. Friday 4PM Meeting (Work)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Friday 4PM Meeting', 'Why does this exist?', 'challenge', 0, 0, 0, -15, 'Clock', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Friday 4PM Meeting')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Attend', 'Soul crushing.', 0, -5, 1),
    ('Decline', 'Risky move.', 0, 10, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 31. Forgot Free Trial (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Forgot Free Trial', 'You''ve been charged $99 for an app you used once.', 'neutral', -99.00, 0, 0, -10, 'CreditCard', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Forgot Free Trial')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Beg for a refund', 'Customer service hold.', 99, 5, 1),
    ('Accept defeat', 'Expensive lesson.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 32. Splitting the Bill (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Splitting the Bill', 'Friend ordered 3 cocktails, you had water.', 'neutral', -20.00, 0, 0, -10, 'Divide', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Splitting the Bill')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Pay excess', 'Avoid conflict.', 20, 0, 1),
    ('Itemize it', 'Be "that guy".', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 33. Impulse Buy Regret (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Impulse Buy Regret', 'You bought a kayak. You live in a desert.', 'neutral', -300.00, 0, 0, -5, 'ShoppingBag', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Impulse Buy Regret')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Return it', 'Hassle.', 300, 5, 1),
    ('Keep it', 'Aspirational decor.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 34. Tax Season Panic (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Tax Season Panic', 'The tax deadline is tomorrow. Where are your documents?', 'emergency', 0, 0, 0, -20, 'FileText', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Tax Season Panic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Do it now', 'Get it over with.', 0, 10, 1),
    ('Procrastinate', 'File extension.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 35. Overdraft Fee (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Overdraft Fee', 'Your balance is -$4. The bank charges you $35 for it.', 'neutral', -35.00, 0, 0, -15, 'DollarSign', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Overdraft Fee')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Call the bank', 'Plead poverty.', 35, 5, 1),
    ('Cry', 'It is unfair.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 36. Wedding Gift Inflation (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Wedding Gift Inflation', 'The cheapest gift on the wedding registry is $150.', 'neutral', -150.00, 0, 0, -5, 'Gift', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Wedding Gift Inflation')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Buy the blender', 'Standard.', 150, 0, 1),
    ('Put cash in a card', 'Easy.', 100, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 37. Gym Cancellation (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Gym Cancellation', 'Requires certified letter and blood sacrifice.', 'challenge', 0, 0, 0, -15, 'Activity', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Gym Cancellation')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Do it', 'Freedom.', 0, 10, 1),
    ('Stay member', 'Waste money.', -30, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 38. Crypto FOMO (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Crypto FOMO', 'Dogecoin is up. Should you buy?', 'opportunity', -100.00, 0, 0, -5, 'TrendingUp', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Crypto FOMO')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Buy!', 'Gambling.', 100, 5, 1),
    ('Ignore', 'Safe.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 39. Rent Increase (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Rent Increase', 'Landlord wants $200 more.', 'challenge', 0, 0, 200, -20, 'Home', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Rent Increase')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Pay it', 'No choice.', 0, -5, 1),
    ('Move', 'Packing hell.', -500, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 40. Generic Brand Disappointment (Finance)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Generic Brand Fail', 'The "Oat Circles" taste like cardboard.', 'neutral', -5.00, 0, 0, -2, 'ShoppingCart', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Generic Brand Fail')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Eat them', 'Sad breakfast.', 0, -2, 1),
    ('Throw away', 'Waste.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 41. Ghosted (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Ghosted', 'Three great dates within silence.', 'neutral', 0, 0, 0, -15, 'Ghost', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Ghosted')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Check their story', 'Stalking.', 0, -5, 1),
    ('Move on', 'Healthy.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 42. Awkward Date (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Awkward Date', 'Your date talked about their ex... for two hours.', 'neutral', -50.00, 0, 0, -10, 'Heart', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Awkward Date')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Fake emergency', 'Classic exit.', 0, 5, 1),
    ('Endure', 'Polite.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 43. Social Battery Drained (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Social Battery Dead', 'You are at a party and want to leave.', 'neutral', 0, 0, 0, -10, 'Battery', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Social Battery Dead')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Irish Exit', 'Disappear.', 0, 10, 1),
    ('Stay', 'Suffer.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 44. Forgot Name (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Forgot Name', 'Someone says hi. You have no idea who they are.', 'challenge', 0, 0, 0, -5, 'HelpCircle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Forgot Name')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Say "Hey, you!"', 'Risky.', 0, 0, 1),
    ('Admit it', 'Awkward honesty.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 45. The Ex Sighting (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'The Ex Sighting', 'You look terrible. They look great.', 'emergency', 0, 0, 0, -20, 'Eye', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ex Sighting')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Hide in the aisle', 'Dignity lost.', 0, 5, 1),
    ('Say hi', 'Painful.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 46. Everyone is Engaged (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Everyone is Engaged', 'Your feed is just ring photos.', 'neutral', 0, 0, 0, -5, 'Heart', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Everyone is Engaged')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Delete the app', 'Cleanse.', 0, 5, 1),
    ('Compare yourself', 'Spiral.', 0, -10, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 47. Cancelled Plans (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Cancelled Plans', 'They cancelled! You can stay in.', 'opportunity', 0, 0, 0, 15, 'Smile', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Cancelled Plans')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Order pizza', 'Celebration.', -20, 5, 1),
    ('Sleep', 'Best night ever.', 0, 10, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 48. Accidental Like (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Accidental Like', 'You liked a photo from 2016.', 'emergency', 0, 0, 0, -20, 'ThumbsUp', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Accidental Like')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Unlike immediately', 'They still saw it.', 0, 0, 1),
    ('Move to Nepal', 'Start new life.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 49. Bad Haircut (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Bad Haircut', 'You asked for a trim. You got a bowl cut.', 'challenge', -50.00, 0, 0, -15, 'Scissors', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Bad Haircut')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Wear hat', 'For 3 months.', 0, 5, 1),
    ('Cry', 'Therapeutic.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 50. Same Outfit (Social)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Same Outfit', 'Your coworker is wearing the same shirt as you.', 'neutral', 0, 0, 0, -2, 'Shirt', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Same Outfit')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Take a photo together', 'Laugh it off.', 0, 5, 1),
    ('Go home', 'Change.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 51. WebMD Doom (Health)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'WebMD Doom', 'Headache? Internet says "rare disease".', 'neutral', 0, 0, 0, -15, 'Activity', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'WebMD Doom')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Close Tab', 'Denial.', 0, 5, 1),
    ('Spiral', 'Write will.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 52. Mystery Ailment (Health)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Mystery Ailment', 'Your back hurts. Why? You slept funny.', 'challenge', 0, 0, 0, -10, 'Frown', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mystery Ailment')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Yoga', 'Effort.', 0, 5, 1),
    ('Complain', 'Easy.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 53. Dentist Shame (Health)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Dentist Shame', 'You haven''t flossed. They know.', 'neutral', 0, 0, 0, -5, 'Smile', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dentist Shame')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Lie', 'I floss daily!', 0, 0, 1),
    ('Accept lecture', 'I am garbage.', 0, 5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 54. Hangover at 30 (Health)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Hangover at 30', 'Two drinks last night. Bedridden today.', 'challenge', 0, 0, 0, -20, 'Frown', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Hangover at 30')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Greasy food', 'Cure.', -20, 5, 1),
    ('Vow sobriety', 'Lie to self.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 55. Dehydration (Health)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Dehydration', 'You''ve had nothing but coffee today.', 'neutral', 0, 0, 0, -5, 'Coffee', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dehydration')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Drink water', 'Self care.', 0, 5, 1),
    ('More coffee', 'Jitters.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 56. Package Stolen (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Package Stolen', 'The porch pirate has struck again.', 'emergency', -50.00, 0, 0, -15, 'Box', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Package Stolen')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Report it', 'Paperwork.', 50, 0, 1),
    ('Seethe', 'Rage.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 57. Burnt Dinner (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Burnt Dinner', 'The smoke alarm counts as a timer, right?', 'neutral', -10.00, 0, 0, -5, 'Flame', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Burnt Dinner')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Order pizza', 'Backup plan.', -30, 5, 1),
    ('Eat charcoal', 'Sadness.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 58. Noisy Neighbors (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Noisy Neighbours', 'Clogs. Why are they wearing clogs?', 'neutral', 0, 0, 0, -10, 'Speaker', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Noisy Neighbours')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Bang on the ceiling', 'War.', 0, 5, 1),
    ('Earplugs', 'Peace.', 0, 0, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 59. Spider Disappearance (Domestic)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Spider Disappearance', 'It was on the wall. Now it is gone.', 'emergency', 0, 0, 0, -15, 'Bug', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Spider Disappearance')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Burn the house down', 'Logical.', 0, 5, 1),
    ('Sleep with one eye open', 'Fear.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- 60. Sunday Scaries (Existential)
WITH event_insert AS (
    INSERT INTO life_events (id, title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT gen_random_uuid(), 'Sunday Scaries', 'The weekend is over. Work looms.', 'neutral', 0, 0, 0, -10, 'Calendar', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sunday Scaries')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order)
SELECT gen_random_uuid(), event_insert.id, v.* FROM event_insert CROSS JOIN (VALUES
    ('Prepare', 'Productive panic.', 0, 5, 1),
    ('Denial', 'Stay up late.', 0, -5, 2)
) AS v(choice_label, outcome_description, cost, benefit, choice_order);

-- ---------------------------------------------------------------------------
-- 61-120: everyday adult chaos (skipped if a title already exists)
-- ---------------------------------------------------------------------------

-- 61. "Quick call?"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"Quick call?"', 'Friday, 4:52pm. Your manager sends "got a sec for a quick call?" with no context.', 'challenge', 0, 0, 0, 0, 'Phone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"Quick call?"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join right away', 'It was about the font on one slide. Your heart rate was not about the font.', 0, 0, 1, -5, 0),
    ('"Sorry, driving!"', 'You were on your couch. They fixed the font themselves. You never find out what it was about.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 62. Reply-All Apocalypse
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Reply-All Apocalypse', 'Someone in HR hits Reply All to the whole company asking for a banana bread recipe. 400 people reply "please remove me".', 'neutral', 0, 0, 0, 0, 'Mail', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Reply-All Apocalypse')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Reply "please remove me"', 'You become part of the problem. IT sends a sternly worded email to everyone.', 0, 0, 1, -2, 0),
    ('Grab popcorn', 'You watch 400 adults lose their minds in real time. Best Tuesday in months.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 63. Secret Santa
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Secret Santa', 'Office Secret Santa: the limit is $20. You drew the CEO.', 'challenge', 0, 0, 0, 0, 'Gift', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Secret Santa')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Spend the $20', 'A mug that says "World''s Okayest Boss". They laugh. Nervously. So does HR.', 20, 0, 1, -2, 0),
    ('Regift last year''s candle', 'The CEO opens it. Your old name tag is still stuck to the bottom. Iconic.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 64. The Humblebrag
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Humblebrag', 'An old classmate posts: "Humbled and honoured to announce I''m now Chief Vision Officer" at a startup with two employees.', 'neutral', 0, 0, 0, 0, 'Briefcase', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Humblebrag')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Comment "Congrats!"', 'They reply "Let''s grab coffee!" You both know it will never happen.', 0, 0, 1, 1, 0),
    ('Update your own profile', 'You add "Excel wizard" to your skills. A recruiter messages you. It''s a pyramid scheme.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 65. Headhunted
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Headhunted', 'A recruiter says a rival company wants you for weekend contract work. The interview is at 10am on a workday.', 'opportunity', 0, 0, 0, 0, 'TrendingUp', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Headhunted')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fake a dentist appointment', 'You nail it. They offer a weekend contract worth $150 a month. Your "dentist" was very generous.', 0, 0, 1, -3, 150),
    ('Stay loyal', 'Your manager never finds out you were loyal. Loyalty is free, and also unpaid.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 66. Team-Building Weekend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Team-Building Weekend', 'Mandatory team-building weekend. There will be trust falls. There will be a man called Kevin with a guitar.', 'neutral', 0, 0, 0, 0, 'Tent', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Team-Building Weekend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Commit fully', 'You win the egg-and-spoon race. Kevin plays the same song twice. Your team trusts you now, sort of.', 0, 0, 1, 4, 0),
    ('Develop a sudden cough', 'A peaceful weekend at home. Monday''s group photo has a suspicious gap where you should be.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 67. The Office Fridge
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Office Fridge', 'Something in the office fridge has developed a personality. It''s in your container.', 'emergency', 0, 0, 0, 0, 'AlertTriangle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Office Fridge')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bin the container', 'Goodbye, $25 lunchbox. You couldn''t save it. Nobody could have.', 25, 0, 1, 2, 0),
    ('Deny it''s yours', 'You watch facilities carry it out in a sealed bag. You''ll take this secret to your grave.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 68. Paid Twice
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Paid Twice', 'Payroll accidentally paid you twice this month. HR hasn''t noticed. Yet.', 'opportunity', 0, 0, 0, 0, 'Wallet', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Paid Twice')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Report it', 'HR thanks you and takes it back the next day. Honesty: priceless. Literally, it pays nothing.', 0, 0, 1, 5, 0),
    ('Say nothing', 'Three weeks later HR claws it back plus a $60 "processing fee", in an email cc''d to your boss.', 60, 0, 2, -8, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 69. Work Bestie Is Leaving
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Work Bestie Is Leaving', 'Your work bestie got a new job. The farewell cake collection is $15, and you have to write something original in the card.', 'challenge', 0, 0, 0, 0, 'Users', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Work Bestie Is Leaving')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Chip in and write from the heart', 'You write "Don''t forget us little people 😭". They cry at the party. So do you, in the bathroom.', 15, 0, 1, 3, 0),
    ('Sign "Best wishes!"', 'You''re the fourth "Best wishes!" in the card. They notice. They notice everything.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 70. Promotion, No Raise
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Promotion, No Raise', 'Your boss offers a "promotion": a new title, double the work, same pay. "It''s great exposure!"', 'challenge', 0, 0, 0, 0, 'Award', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Promotion, No Raise')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Accept the exposure', 'You''re now "Senior Associate Lead". Your landlord does not accept exposure.', 0, 0, 1, -6, 0),
    ('Ask for money', 'Awkward silence. Then: "+$120 a month, deal?" Turns out asking works.', 0, 0, 2, -2, 120)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 71. Wrong Group Chat
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Wrong Group Chat', 'You just sent a meme roasting your manager to the team group chat. Your manager is typing...', 'emergency', 0, 0, 0, 0, 'MessageCircle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Wrong Group Chat')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Delete for everyone', '"This message was deleted." Somehow worse. Everyone saw it. Your manager sends 🙂.', 0, 0, 1, -6, 0),
    ('"That one''s for you boss 😂"', 'Your manager loves it and makes it the group icon. You are untouchable.', 0, 0, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 72. Free Pizza (Terms Apply)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Free Pizza (Terms Apply)', 'There''s free pizza in the meeting room after a 90-minute session on "Synergy in the Workplace".', 'opportunity', 0, 0, 0, 0, 'Pizza', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Free Pizza (Terms Apply)')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sit through the synergy', 'Cold pizza, but you take four slices home. Dinner sorted for two days.', 0, 20, 1, -2, 0),
    ('Skip it', 'Everyone says the pizza was actually great. The regret is warmer than the pizza.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 73. Your Turn for the Pot
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Your Turn for the Pot', 'It''s finally your turn to collect from the savings group you''ve contributed to every month this year.', 'opportunity', 0, 0, 0, 0, 'PiggyBank', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Turn for the Pot')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the pot', 'A year of discipline pays out at once. Then the group reminds you next month''s contribution is due.', 0, 800, 1, 6, 0),
    ('Let a friend go first', 'Your friend''s rent is sorted. You''re the group''s favourite now. Your turn comes later.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 74. Sent to the Wrong Number
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Sent to the Wrong Number', 'You sent $150 with your banking app to the wrong number. One digit off. The stranger isn''t replying.', 'emergency', 0, 0, 0, 0, 'Smartphone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sent to the Wrong Number')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call the provider', 'Three calls, two forms and one near-tears moment later, you get it back minus a $10 fee.', 10, 0, 1, -4, 0),
    ('Text them "God sees you"', 'Plot twist: they''re honest. The money comes back with a "sorry 🙏🏾".', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 75. Crypto Bro at Dinner
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Crypto Bro at Dinner', 'Your friend''s new partner explains blockchain for 45 minutes, then offers you "early access" to his coin for $300.', 'challenge', 0, 0, 0, 0, 'Bitcoin', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Crypto Bro at Dinner')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get in early', 'The coin is called $VIBES. Your stake is now worth $11. He has moved on to selling courses.', 289, 0, 1, -6, 0),
    ('Ask what problem it solves', 'He doesn''t know. Long silence. Your friend mouths "thank you" across the table.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 76. "You Have an iPhone, Right?"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"You Have an iPhone, Right?"', 'A friend''s cousin needs a photographer for a baby shower. Their entire vetting process was that question.', 'opportunity', 0, 0, 0, 0, 'Camera', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"You Have an iPhone, Right?"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the gig', 'You take 600 photos and four are in focus. They pay $180 and call you "the photographer".', 0, 180, 1, -3, 0),
    ('Recommend a real one', 'The cousin is less impressed, but the baby shower is spared. You keep your Saturday.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 77. "Hey Stranger!! 😊"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"Hey Stranger!! 😊"', 'An old friend messages after four years of silence. You know exactly where this is going.', 'challenge', 0, 0, 0, 0, 'Phone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"Hey Stranger!! 😊"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hear them out', 'Supplements. You buy a $60 starter pack to be nice. It tastes like regret.', 60, 0, 1, -5, 0),
    ('"Not interested in any business 🙏"', '"Wow ok I just wanted to catch up." They did not just want to catch up.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 78. Tax Refund
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Tax Refund', 'The tax office says you overpaid last year and are owed $340. The letter is suspiciously polite.', 'opportunity', 0, 0, 0, 0, 'Receipt', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Tax Refund')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Claim it properly', 'Six weeks and an hour on hold later, $340 lands. You feel like a real adult.', 0, 340, 1, 4, 0),
    ('Ignore it, it''s a scam', 'It wasn''t a scam. You find the letter in a drawer two years later.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 79. Black Friday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Black Friday', 'Everything is 70% off. You suddenly "need" an air fryer, a ring light and a massage gun.', 'challenge', 0, 0, 0, 0, 'ShoppingBag', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Black Friday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Checkout', '$240 later you own three things you''ll use twice. The air fryer is genuinely life-changing though.', 240, 0, 1, 5, 0),
    ('Close the app', 'You save $240. You also refresh the sale page eleven more times out of spite.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 80. The Cousin Who Owes You
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Cousin Who Owes You', 'The cousin you lent $200 last year just posted beach holiday photos.', 'neutral', 0, 0, 0, 0, 'Wallet', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Cousin Who Owes You')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Comment "nice! 🙂 btw..."', 'They pay back $120 and blame "the economy" for the rest. Progress.', 0, 120, 1, 2, 0),
    ('Let it go', 'You let it go. At the next family lunch, your aunt says he "struggles". Okay.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 81. Old Jacket Money
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Old Jacket Money', 'Cleaning out an old jacket, you find an envelope with $75 from a birthday you forgot about.', 'opportunity', 0, 0, 0, 0, 'Mail', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Old Jacket Money')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Brunch on past you', 'Half goes on brunch. Smugness lasts all week.', 0, 35, 1, 6, 0),
    ('Straight to savings', 'Sensible. Somewhere in the future, an older you nods approvingly.', 0, 75, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 82. A "Loyalty Reward"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'A "Loyalty Reward"', 'Your phone provider calls to "reward your loyalty" with an upgrade. It costs $35 more a month.', 'challenge', 0, 0, 0, 0, 'Smartphone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A "Loyalty Reward"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Upgrade', 'New phone, same scrolling. Your bill is permanently heavier.', 0, 0, 1, 4, -35),
    ('Ask about cheaper plans', 'There''s a plan $15 a month cheaper that they "forgot" to mention.', 0, 0, 2, 3, 15)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 83. Made in Itlay
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Made in Itlay', 'A guy at the market swears this $50 designer bag is genuine. The label says "Made in Itlay".', 'neutral', 0, 0, 0, 0, 'ShoppingBag', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Made in Itlay')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy it for the plot', 'Your friends call it "the Itlay" with love. Best $50 you ever wasted.', 50, 0, 1, 4, 0),
    ('Walk away', 'He drops it to $15 as you leave. You keep walking. Discipline.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 84. Lights Out Mid-Dinner
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Lights Out Mid-Dinner', 'Your prepaid electricity runs out halfway through cooking. The rice is half-cooked. So are you.', 'emergency', 0, 0, 0, 0, 'Zap', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Lights Out Mid-Dinner')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy tokens now', 'Lights back on, rice saved. You vow to top up before it runs out next time. You won''t.', 20, 0, 1, 2, 0),
    ('Candlelit dinner', 'Crunchy rice by candlelight. You tell everyone it was "aesthetic".', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 85. Wedding Season
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Wedding Season', 'Three weddings in one month. Each has a dress code, a gift registry and a "contribution".', 'challenge', 0, 0, 0, 0, 'Heart', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Wedding Season')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to all three', 'You dance at all three and eat at all three. Your wallet attends a funeral: its own.', 280, 0, 1, 6, 0),
    ('Send voice-note blessings', 'Heartfelt, free and a little awkward when you see them at Christmas.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 86. "Somewhere Chill"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"Somewhere Chill"', 'Your date suggested "somewhere chill". It''s a rooftop where cocktails cost $22.', 'neutral', 0, 0, 0, 0, 'Wine', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"Somewhere Chill"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Offer to split', 'They let you. Of course they let you. The conversation was great though.', 60, 0, 1, 5, 0),
    ('Suggest a walk instead', 'They love it. Two hours of talking about everything. Cost: zero. Feet: destroyed.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 87. Left on Read
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Left on Read', 'The person you''ve been talking to for three weeks hasn''t replied in five days. They posted a story four minutes ago.', 'challenge', 0, 0, 0, 0, 'Ghost', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Left on Read')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send "hey stranger 👀"', 'Seen 9:42pm. No reply. You have closure now, the hard way.', 0, 0, 1, -5, 0),
    ('Delete the chat, hit the gym', 'You lift something heavy and feel something. Growth.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 88. "Let's Just Split It"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"Let''s Just Split It"', 'The group ordered four bottles of wine and lobster. You had soup. Someone says "let''s just split it evenly".', 'challenge', 0, 0, 0, 0, 'Utensils', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"Let''s Just Split It"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Split evenly', '$95 for soup. It was very good soup. It was not $95 soup.', 95, 0, 1, -3, 0),
    ('Pay for what you had', '$18. One friend calls you "a calculator". You''re a calculator with $77.', 18, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 89. Baby Shower Registry
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Baby Shower Registry', 'Your friend is having a baby. The registry has a $300 stroller and a $9 bib.', 'neutral', 0, 0, 0, 0, 'Baby', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Baby Shower Registry')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the bib', 'With a heartfelt card. The bib says "Mum''s little tax deduction". Massive hit.', 9, 0, 1, 3, 0),
    ('Go in on the stroller', '$60 each with five friends. You are now collectively Godparents of Transportation.', 60, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 90. Your Ex's Wedding
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Your Ex''s Wedding', 'Your ex invited you to their wedding, plus one included. A revenge outfit is available for $120.', 'challenge', 0, 0, 0, 0, 'Mail', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Ex''s Wedding')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go, in the outfit', 'You look incredible. You dance. The best man asks for your number. Healing.', 120, 0, 1, 8, 0),
    ('Decline gracefully', 'A nice card, a couch, a tub of ice cream. Also healing.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 91. Friend's Startup Launch
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Friend''s Startup Launch', 'Your friend''s startup is live. They want you to download the app, rate it 5 stars and "tell ten people".', 'neutral', 0, 0, 0, 0, 'Rocket', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Friend''s Startup Launch')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hype it hard', 'You post it everywhere. It''s an app for rating other apps. You still believe in them.', 0, 0, 1, 3, 0),
    ('Download, rate, delete', 'Five stars, then gone. Supportive, technically.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 92. Forgot the Birthday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Forgot the Birthday', 'You forgot your best friend''s birthday. It was yesterday. They posted "it''s fine, birthdays don''t matter anyway".', 'emergency', 0, 0, 0, 0, 'Cake', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Forgot the Birthday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Surprise dinner tonight', '$70 and a lot of grovelling at their favourite place. You''re forgiven.', 70, 0, 1, 5, 0),
    ('Belated meme', 'They reply "lol". A lowercase lol. You are not forgiven.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 93. The Plus-One Problem
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Plus-One Problem', 'Your cousin''s wedding is in two weeks. Your mum has already told everyone you''re bringing "someone special".', 'neutral', 0, 0, 0, 0, 'Users', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Plus-One Problem')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bring a friend as your "date"', 'You buy them a $40 outfit. They charm the aunties so well they''re now invited to Christmas.', 40, 0, 1, 5, 0),
    ('Go solo', 'Seven aunties ask when you''re getting married. You develop a new smile just for this.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 94. 3am Party Next Door
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '3am Party Next Door', 'Your neighbour''s party is still going at 3am. Same song, fourth time.', 'neutral', 0, 0, 0, 0, 'Music', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '3am Party Next Door')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join them', 'You''re best friends with the neighbour now. You know all their business. Sleep is for the weak.', 0, 0, 1, 4, 0),
    ('Call the caretaker', 'No answer. Fifth time. You know every word now.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 95. Group Trip Treasurer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Group Trip Treasurer', 'You''re planning the group trip. Eight people, eight opinions, two people who "will send it tomorrow".', 'challenge', 0, 0, 0, 0, 'Plane', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Group Trip Treasurer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Front the deposit', 'Six people pay you back. Two send "will sort you out bro". You''re out $100.', 100, 0, 1, -5, 0),
    ('Everyone pays first', 'Nobody pays. The trip becomes a group call. The group call becomes "next year".', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 96. Content Day
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Content Day', 'Your friend needs you to be their photographer for the day. They need 300 photos in front of one wall.', 'neutral', 0, 0, 0, 0, 'Camera', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Content Day')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do it for love', 'You take 300 photos. They post the blurry one. 12k likes.', 0, 0, 1, 2, 0),
    ('Charge them', '$40. They pay and start calling you "my content team". You''re a business now.', 0, 40, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 97. Family Group Chat
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Family Group Chat', 'Your uncle forwarded a message saying 5G towers can read your thoughts. Fourteen relatives reacted 🙏.', 'neutral', 0, 0, 0, 0, 'MessageCircle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Family Group Chat')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Correct him with facts', 'You send three links. He replies with a six-minute voice note ending in "you young people".', 0, 0, 1, -4, 0),
    ('React 🙏 too', 'Peace in the family. A small piece of your soul leaves your body.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 98. "You're the One With a Job"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"You''re the One With a Job"', 'Your younger sibling needs $250 for fees. Your parents say "you''re the one with a job now".', 'challenge', 0, 0, 0, 0, 'Users', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"You''re the One With a Job"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it', 'Your sibling sends a crying voice note: "thank you". Your bank account sends one too.', 250, 0, 1, 5, 0),
    ('Send job links instead', 'You send three weekend job ads and your old CV template. They reply "ok". Just "ok".', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 99. Mum Found Instagram
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Mum Found Instagram', 'Your mum just followed you. She''s already commented "my baby 😍" on a photo of you at a club.', 'neutral', 0, 0, 0, 0, 'Smartphone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mum Found Instagram')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Archive the evidence', 'Two hours curating a wholesome feed. Your friends think you''ve been hacked.', 0, 0, 1, -2, 0),
    ('Embrace it', 'She comments on everything. Your followers adore her. She gets more likes than you now.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 100. Relatives Are Coming
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Relatives Are Coming', 'Relatives from out of town arrive tomorrow for an "indefinite" stay. Your fridge contains ketchup.', 'emergency', 0, 0, 0, 0, 'Home', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Relatives Are Coming')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Stock up and host', '$150 of groceries. They love you. They also love your Wi-Fi. They''re still here.', 150, 0, 1, 3, 0),
    ('Sudden "work trip"', 'You "travel" to a friend''s couch for four days. Your relatives rearrange your living room.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 101. The Ceiling Stain
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Ceiling Stain', 'A brown stain is growing on your ceiling. It''s shaped like your landlord''s face.', 'emergency', 0, 0, 0, 0, 'Droplets', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ceiling Stain')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fix it yourself', '$60 of supplies and a video tutorial later, it''s worse, but now it''s shaped like a duck.', 60, 0, 1, -2, 0),
    ('Call the landlord again', 'A plumber turns up three weeks later and fixes it for free. It only cost your patience.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 102. "Impossible to Kill"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"Impossible to Kill"', 'Your plant is dying. You''ve had it three weeks. The shop said it was "impossible to kill".', 'neutral', 0, 0, 0, 0, 'Leaf', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"Impossible to Kill"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a $30 grow lamp', 'It thrives. You talk to it now. It''s the best listener you know.', 30, 0, 1, 4, 0),
    ('Let nature decide', 'It dies. You keep the pot as a memorial and a warning.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 103. Wi-Fi Hostage
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Wi-Fi Hostage', 'Your brother renamed your Wi-Fi "FBI Surveillance Van 4" and changed the password.', 'neutral', 0, 0, 0, 0, 'Wifi', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Wi-Fi Hostage')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Reset the router yourself', 'Two hours on hold with your provider. It''s now called "Mine. Not Yours."', 0, 0, 1, -3, 0),
    ('Bribe him with $10 of airtime', 'He hands over the password. It was "password". You''re furious.', 10, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 104. Moving-Out Sale
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Moving-Out Sale', 'You''re moving and have four years of stuff you never use. A neighbour offers $100 for all of it.', 'opportunity', 0, 0, 0, 0, 'Package', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Moving-Out Sale')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the $100', 'Easy money. Two days later you realise your favourite hoodie was in there.', 0, 100, 1, 1, 0),
    ('Sell it piece by piece', '$260 over three weeks, and 94 messages asking "is this still available?"', 0, 260, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 105. Moving Day
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Moving Day', 'Your friends promised to help you move. Two showed up. One brought a dog.', 'challenge', 0, 0, 0, 0, 'Truck', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Moving Day')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hire movers', '$180 and done in two hours. They dropped one box. It was the plates.', 180, 0, 1, 3, 0),
    ('Make it work', 'Eight hours and a sofa stuck in the stairwell. The dog had a great time.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 106. A Gift for Mum
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'A Gift for Mum', 'Your siblings want to split a nice gift for Mum. Your share is $60.', 'opportunity', 0, 0, 0, 0, 'Cake', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A Gift for Mum')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay your share', 'She cries, hugs everyone and says you''re her favourite. She says it to all of you.', 60, 0, 1, 6, 0),
    ('Make her a card', 'She frames it. You are an adult. She frames it.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 107. New Year, New Gym
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'New Year, New Gym', 'A gym offers a "New You" annual membership for $240. The old you is sceptical.', 'neutral', 0, 0, 0, 0, 'Dumbbell', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'New Year, New Gym')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sign up', 'You go nine times in January. You are now the gym''s most generous donor.', 240, 0, 1, 5, 0),
    ('Run in the park for free', 'You run twice. The third time you sit on a bench and eat crisps. Progress is progress.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 108. 3am Symptom Search
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '3am Symptom Search', 'You looked up a headache at 3am. The internet says you have two weeks to live.', 'challenge', 0, 0, 0, 0, 'Search', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '3am Symptom Search')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('See a doctor', '"Drink water and stop googling." Best $45 you ever spent.', 45, 0, 1, 6, 0),
    ('Keep searching', 'Now you also have a rare tropical disease. You fall asleep at 5am, alive and anxious.', 0, 0, 2, -7, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 109. 25 Going on 75
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '25 Going on 75', 'You sneezed and pulled a muscle in your back. You''re 25. Your back is 75.', 'challenge', 0, 0, 0, 0, 'Activity', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '25 Going on 75')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('See a physio', '$90 and a stern warning about your posture. You sit up straight for nearly a whole day.', 90, 0, 1, 5, 0),
    ('Lie on the floor', 'Three hours on the floor. It helps, and you reconsider most of your choices.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 110. Phone-Free Weekend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Phone-Free Weekend', 'You read that a weekend without your phone changes your life. Your first try lasted four hours.', 'opportunity', 0, 0, 0, 0, 'Smartphone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Phone-Free Weekend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Try again properly', '48 hours. You read a book, notice birds and miss three memes. Surprisingly lovely.', 0, 0, 1, 8, 0),
    ('Doomscroll instead', 'You watch 500 videos and remember none. Your thumb is in excellent shape.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 111. The Spoon Documentary
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Spoon Documentary', 'It''s 2am and you''re watching a documentary about a man who collects spoons. Work starts in six hours.', 'neutral', 0, 0, 0, 0, 'Moon', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Spoon Documentary')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to bed', 'You wake up rested and only slightly curious about spoons.', 0, 0, 1, 4, 0),
    ('One more episode', 'You now know everything about spoons and nothing about the 9am meeting.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 112. "Just a Trim"
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT '"Just a Trim"', 'You said "just a trim". The barber heard "start a new chapter".', 'emergency', 0, 0, 0, 0, 'Scissors', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '"Just a Trim"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fix it at a fancy salon', '$55 later you look good. Different. But good.', 55, 0, 1, 3, 0),
    ('Hats for a month', 'You become "the hat person". Some people think it''s a style. You let them.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 113. Free Sample Festival
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Free Sample Festival', 'A food festival near work is handing out free samples. Your lunch break is 30 minutes.', 'opportunity', 0, 0, 0, 0, 'Utensils', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Free Sample Festival')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Speedrun the samples', 'Fourteen samples in 28 minutes. Free lunch, and a legend is born.', 0, 15, 1, 5, 0),
    ('Stay at your desk', 'Sad desk salad. Four different people tell you about the samples.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 114. The 12-Step Skincare
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The 12-Step Skincare', 'A video says you need a 12-step skincare routine. The products come to $180.', 'neutral', 0, 0, 0, 0, 'Sparkles', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The 12-Step Skincare')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy it all', 'Your bathroom looks like a lab. Your skin looks the same. You feel incredibly fancy.', 180, 0, 1, 4, 0),
    ('Water and sleep', 'Cheap, effective, boring. Your skin says thanks.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 115. Wrong Ride
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Wrong Ride', 'You jumped in a car you thought was your ride-hail. It''s a stranger who just let you in. You''ve been chatting for five minutes.', 'emergency', 0, 0, 0, 0, 'Car', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Wrong Ride')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask him to drop you anyway', 'He''s going your way and refuses money. You''re invited to his kid''s birthday now.', 0, 0, 1, 6, 0),
    ('Jump out at the lights', 'You run. Your real ride cancelled and charged you a $5 fee.', 5, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 116. A Bird's Blessing
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'A Bird''s Blessing', 'A bird left a "gift" on your shoulder right before an important meeting. People say it''s good luck.', 'neutral', 0, 0, 0, 0, 'Bird', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A Bird''s Blessing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Walk in confidently', 'They notice. You make a joke. They laugh. It goes better than any meeting you''ve had.', 0, 0, 1, 5, 0),
    ('Buy a new shirt nearby', '$30 shirt, two minutes late, meeting fine. The bird got away with it.', 30, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 117. The Office Jackpot Pool
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Office Jackpot Pool', 'Your office is pooling $10 each for the jackpot. If they win and you''re not in, you''ll be the only one still at work.', 'opportunity', 0, 0, 0, 0, 'Ticket', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Office Jackpot Pool')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Put in $10', 'You win! $46 each. Not life-changing, but lunch is on you and everyone remembers it.', 0, 36, 1, 5, 0),
    ('Skip it', 'They don''t win. You feel smug for exactly one afternoon.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 118. Gridlock
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Gridlock', 'The highway is a car park. A vendor walks past selling phone chargers, peanuts and a live chicken.', 'challenge', 0, 0, 0, 0, 'Car', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Gridlock')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the peanuts', 'Best $2 of your week. The chicken guy makes his sale to the car behind you.', 2, 0, 1, 4, 0),
    ('Scream in your sleeve', 'You arrive 90 minutes late and slightly hoarse.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 119. Lost Wallet
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Lost Wallet', 'You lost your wallet: ID, cards, $40 and a coffee card one stamp from a free coffee.', 'emergency', 0, 0, 0, 0, 'Wallet', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Lost Wallet')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Retrace your steps', 'A kind lady at the bus stop had it. All there except the coffee card. She needed that coffee.', 0, 0, 1, 5, 0),
    ('Replace everything', '$35 in fees and three queues. Then the wallet turns up in your other jacket.', 35, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 120. Accidentally Viral
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Accidentally Viral', 'You posted a video of your cat falling off the fridge. It has two million views.', 'opportunity', 0, 0, 0, 0, 'Video', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Accidentally Viral')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do a sponsored post', 'A pet food brand pays $250. Your cat demands a cut, in treats.', 0, 250, 1, 6, 0),
    ('Stay humble', 'You do nothing and the video fades. Your cat looks disappointed in you.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);


-- ---------------------------------------------------------------------------
-- Fixes for events 1-60 (also migration 20261128000000): each choice gets its
-- real cash effect, its own sanity effect and a proper outcome line. Before,
-- sanity sat in `benefit`, which the game pays out as cash.
-- ---------------------------------------------------------------------------

update life_event_choices set outcome_description = 'You turn the music up to drown out the molar. The molar turns it up too.', cost = 0, benefit = 0, impact_sanity = -8, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Dental Gamble');
update life_event_choices set outcome_description = '$200 and a lecture about flossing later, the pain is gone. Worth every cent.', cost = 200, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Dental Gamble');
update life_event_choices set outcome_description = 'You cancel the gym and four streaming apps you forgot about. Your bank statement is suddenly short and beautiful.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Subscription Vampire');
update life_event_choices set outcome_description = 'You keep paying. One day you will go. Probably. Maybe.', cost = 45, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Subscription Vampire');
update life_event_choices set outcome_description = 'You cry for 50 minutes. It helps more than you expected.', cost = 150, benefit = 0, impact_sanity = 10, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Therapy vs. Savings');
update life_event_choices set outcome_description = 'You bottle it up. It''s free, but it''s heavy.', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Therapy vs. Savings');
update life_event_choices set outcome_description = 'Great photos, a tan and an empty wallet. The bride cried when she saw you.', cost = 2000, benefit = 0, impact_sanity = 12, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Destination Wedding');
update life_event_choices set outcome_description = 'You send a toaster and watch the whole thing on stories from your couch.', cost = 50, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Destination Wedding');
update life_event_choices set outcome_description = 'Four easy payments! Future you will meet the other three.', cost = 50, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The "Buy Now Pay Later" Trap');
update life_event_choices set outcome_description = 'You wait a week and realise you didn''t need it. Boring. Correct.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The "Buy Now Pay Later" Trap');
update life_event_choices set outcome_description = 'Three hours of forms later, you''re on a cheaper repayment plan: $40 a month less.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 40
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Student Loan Email');
update life_event_choices set outcome_description = 'You archive it. It will be back, with friends.', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Student Loan Email');
update life_event_choices set outcome_description = 'Mediocre toast, top-tier gossip.', cost = 50, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Avocado Toast Moment');
update life_event_choices set outcome_description = 'Responsible, and a little lonely.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Avocado Toast Moment');
update life_event_choices set outcome_description = 'You turn up the radio. The light is still on, and now there''s a new noise.', cost = 0, benefit = 0, impact_sanity = -8, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Check Engine Light');
update life_event_choices set outcome_description = 'A loose sensor and a $400 "while we were in there". Safe, at least.', cost = 400, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Check Engine Light');
update life_event_choices set outcome_description = 'You reply on Monday. Nothing caught fire. It never does.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The 9 PM "Urgent" Email');
update life_event_choices set outcome_description = 'You work until midnight. Nobody says thank you. There is no bonus.', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The 9 PM "Urgent" Email');
update life_event_choices set outcome_description = 'You''re on the Fun Committee now. It is not fun. It is five hours a week.', cost = 0, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The "Voluntold" Committee');
update life_event_choices set outcome_description = 'You study the carpet so hard you could draw it from memory. They pick someone else. Freedom.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The "Voluntold" Committee');
update life_event_choices set outcome_description = 'The commute is brutal, but the office has free coffee. Bad coffee.', cost = 100, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Return to Office Mandate');
update life_event_choices set outcome_description = 'You write a passionate email. HR says they will "take it on board".', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Return to Office Mandate');
update life_event_choices set outcome_description = 'You type "Congrats!!" with a smile that doesn''t reach your eyes.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The LinkedIn Gloat Post');
update life_event_choices set outcome_description = 'You mute them and keep scrolling. Inner peace, one tap away.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The LinkedIn Gloat Post');
update life_event_choices set outcome_description = 'Free pizza. It''s not a raise, but it is cheese.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Pizza Party');
update life_event_choices set outcome_description = 'You protest with a sad desk salad. Nobody notices the protest.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Pizza Party');
update life_event_choices set outcome_description = 'You cook it. You are a health god for one evening.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Spinach Standoff');
update life_event_choices set outcome_description = 'Pad thai arrives. The spinach dies in the fridge, as was always its destiny.', cost = 40, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Spinach Standoff');
update life_event_choices set outcome_description = 'A $15 drain snake and a nine-minute video later, the sink drains. You feel unstoppable.', cost = 15, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The YouTube Ph.D.');
update life_event_choices set outcome_description = 'A plumber fixes it in ten minutes. You pay for the ten years he spent learning how.', cost = 150, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The YouTube Ph.D.');
update life_event_choices set choice_label = 'Hire a handyman', outcome_description = 'Someone builds it in 40 minutes while you hold one screw.', cost = 100, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The IKEA Meltdown');
update life_event_choices set outcome_description = 'Six hours, one leftover screw, and it leans to the left. Forever.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The IKEA Meltdown');
update life_event_choices set outcome_description = 'Clean sheets, clean socks. You are a functioning adult.', cost = 5, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Laundry Mountain');
update life_event_choices set outcome_description = 'You buy new underwear instead of washing the old. The mountain grows.', cost = 20, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Laundry Mountain');
update life_event_choices set outcome_description = 'A plastic plant. It will outlive you.', cost = 20, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Plant Parent');
update life_event_choices set outcome_description = 'An hour of research: you were overwatering it. It might live.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Plant Parent');
update life_event_choices set outcome_description = 'Ninety minutes of hold music, then: "Have you tried turning it off and on?"', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Internet Outage');
update life_event_choices set outcome_description = 'Your phone becomes the Wi-Fi. Your data plan becomes a memory.', cost = 20, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Internet Outage');
update life_event_choices set outcome_description = 'Fifteen bags, one trip, two dead fingers. Heroic.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Grocery Tetris');
update life_event_choices set outcome_description = 'Two trips. The neighbours saw. Shame.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Grocery Tetris');
update life_event_choices set outcome_description = 'You present the quarterly numbers as a cat. Your boss calls it "refreshing".', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Zoom Cat Filter');
update life_event_choices set outcome_description = 'You fake a connection error. The meeting recording says otherwise.', cost = 0, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Zoom Cat Filter');
update life_event_choices set outcome_description = 'You claim it was satire. Nobody believes you, but some people respect it.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Reply All Apocalypse');
update life_event_choices set outcome_description = 'You turn your phone off for a day. It''s all still there when you turn it back on.', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Reply All Apocalypse');
update life_event_choices set outcome_description = 'You gaslight an entire meeting. It almost works.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Forgot to Mute');
update life_event_choices set outcome_description = 'Awkward silence, then someone laughs. You survive.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Forgot to Mute');
update life_event_choices set outcome_description = 'Percussive maintenance. It works. You tell no one.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Printer Jam');
update life_event_choices set outcome_description = 'Ticket #48213 submitted. Estimated response: next quarter.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Printer Jam');
update life_event_choices set outcome_description = 'You are now Dave''s unpaid therapist. Sessions are Tuesdays, apparently.', cost = 0, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Coworker Oversharing');
update life_event_choices set outcome_description = 'Your "mum" calls at the perfect moment. Escape!', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Coworker Oversharing');
update life_event_choices set outcome_description = 'You list your wins with confidence. They give you a small raise: +$60 a month.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 60
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Performance Review');
update life_event_choices set outcome_description = 'You sweat through your shirt and agree that you "could communicate more".', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Performance Review');
update life_event_choices set outcome_description = 'Your bag is full of client sandwiches. Lunch is sorted for the week.', cost = 0, benefit = 10, impact_sanity = 2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Free Snacks');
update life_event_choices set outcome_description = 'You keep your pride. Someone else takes the good sandwiches.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Free Snacks');
update life_event_choices set outcome_description = 'You rehearse a resignation speech. It was about a calendar invite.', cost = 0, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The "Quick Sync"');
update life_event_choices set outcome_description = 'It was fine. Ignorance is bliss.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The "Quick Sync"');
update life_event_choices set outcome_description = 'You dissociate through "synergising our deliverables".', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Jargon Overload');
update life_event_choices set outcome_description = 'You say "let''s circle back on bandwidth". You have become the problem. It feels great.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Jargon Overload');
update life_event_choices set outcome_description = 'An hour that could have been an email. It wasn''t even an email.', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Friday 4PM Meeting');
update life_event_choices set outcome_description = 'You decline. Nothing happens. You are free at 4pm.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Friday 4PM Meeting');
update life_event_choices set outcome_description = '45 minutes on hold, but they refund the $99. Persistence pays.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Forgot Free Trial');
update life_event_choices set outcome_description = '$99 for an app you opened once. Expensive lesson.', cost = 99, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Forgot Free Trial');
update life_event_choices set outcome_description = 'You pay $20 more than you ate. Peace has a price.', cost = 20, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Splitting the Bill');
update life_event_choices set outcome_description = 'You split it to the cent. You''re "that guy" now, but a richer one.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Splitting the Bill');
update life_event_choices set outcome_description = 'Forty minutes in the returns queue holding a kayak, but your $300 comes back.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Impulse Buy Regret');
update life_event_choices set outcome_description = 'It''s a beautiful kayak. You live in a desert. It''s decor now.', cost = 300, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Impulse Buy Regret');
update life_event_choices set outcome_description = 'Two painful hours, then done. You feel like a CEO.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Tax Season Panic');
update life_event_choices set outcome_description = 'You file late and pay a $25 penalty. The panic was free, though.', cost = 25, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Tax Season Panic');
update life_event_choices set outcome_description = 'You plead poverty and they waive the fee. First time lucky.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Overdraft Fee');
update life_event_choices set outcome_description = 'The $35 fee stays. So do the tears.', cost = 35, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Overdraft Fee');
update life_event_choices set outcome_description = 'It''s on the registry. They''ll use it twice a year.', cost = 150, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Wedding Gift Inflation');
update life_event_choices set outcome_description = 'Simple, appreciated, still $100.', cost = 100, benefit = 0, impact_sanity = 1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Wedding Gift Inflation');
update life_event_choices set outcome_description = 'A form, a manager and a sigh, but you''re out. Freedom.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Gym Cancellation');
update life_event_choices set outcome_description = 'Another $30 for a gym you mostly see from the bus.', cost = 30, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Gym Cancellation');
update life_event_choices set outcome_description = 'You buy $100 right at the top. It''s down 40% by Tuesday.', cost = 100, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Crypto FOMO');
update life_event_choices set outcome_description = 'You miss nothing. It crashes on Tuesday.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Crypto FOMO');
update life_event_choices set outcome_description = 'You pay the extra $200. Your landlord posts a photo of his new car.', cost = 200, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Rent Increase');
update life_event_choices set choice_label = 'Negotiate', outcome_description = 'You show him three cheaper listings nearby. He agrees to no increase this year. Grumpily.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Rent Increase');
update life_event_choices set outcome_description = 'Sad, slightly soggy breakfast.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Generic Brand Fail');
update life_event_choices set choice_label = 'Buy the real ones', outcome_description = 'You bin them and buy the proper brand. A $5 lesson.', cost = 5, benefit = 0, impact_sanity = 1, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Generic Brand Fail');
update life_event_choices set outcome_description = 'They''re at brunch, smiling. You''re fine. Totally fine.', cost = 0, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Ghosted');
update life_event_choices set outcome_description = 'You delete the chat and go for a walk. Healthy. Annoyingly healthy.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Ghosted');
update life_event_choices set outcome_description = 'Your friend "urgently needs you" before the food arrives. Classic exit.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Awkward Date');
update life_event_choices set outcome_description = 'Two hours about their crypto portfolio, and you pay half.', cost = 50, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Awkward Date');
update life_event_choices set outcome_description = 'You vanish without a goodbye. Nobody notices until Tuesday.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Social Battery Dead');
update life_event_choices set outcome_description = 'Three more hours of small talk. Your soul leaves before you do.', cost = 0, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Social Battery Dead');
update life_event_choices set outcome_description = '"Heyyy you!" They know. They always know.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Forgot Name');
update life_event_choices set outcome_description = 'You admit it. They forgot yours too. Instant friends.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Forgot Name');
update life_event_choices set outcome_description = 'You hide behind the cereal for nine minutes. Dignity: lost.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'The Ex Sighting');
update life_event_choices set outcome_description = 'Painful, polite and over in a minute. Growth.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'The Ex Sighting');
update life_event_choices set outcome_description = 'You delete the app for a week. The world keeps spinning.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Everyone is Engaged');
update life_event_choices set outcome_description = 'You compare your life to strangers'' best days until 2am.', cost = 0, benefit = 0, impact_sanity = -8, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Everyone is Engaged');
update life_event_choices set outcome_description = 'Pizza, pyjamas, no plans. A celebration.', cost = 20, benefit = 0, impact_sanity = 6, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Cancelled Plans');
update life_event_choices set outcome_description = 'You sleep eleven hours. Best night of the year.', cost = 0, benefit = 0, impact_sanity = 8, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Cancelled Plans');
update life_event_choices set outcome_description = 'You unlike it in 0.3 seconds. They saw. They always see.', cost = 0, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Accidental Like');
update life_event_choices set outcome_description = 'You plan a new life in the mountains, then settle for muting them.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Accidental Like');
update life_event_choices set outcome_description = 'You wear a hat for three months. People think it''s a look.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Bad Haircut');
update life_event_choices set choice_label = 'Pay to fix it', outcome_description = 'A real salon fixes it for $50. You look good. Different, but good.', cost = 50, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Bad Haircut');
update life_event_choices set outcome_description = 'You take a photo together. It gets more likes than either of you ever has.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Same Outfit');
update life_event_choices set outcome_description = 'You change and come back late. Nobody would have cared.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Same Outfit');
update life_event_choices set outcome_description = 'You close the tab and drink some water. Probably fine.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'WebMD Doom');
update life_event_choices set outcome_description = 'Forty tabs later, you have six rare diseases and no sleep.', cost = 0, benefit = 0, impact_sanity = -6, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'WebMD Doom');
update life_event_choices set outcome_description = 'Twenty minutes of stretching. Your back pops loud enough for the neighbours.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Mystery Ailment');
update life_event_choices set outcome_description = 'You tell everyone about your back. They tell you about theirs.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Mystery Ailment');
update life_event_choices set outcome_description = '"I floss daily!" The dentist looks at your gums and says nothing. Loudly.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Dentist Shame');
update life_event_choices set outcome_description = 'You promise to floss. You might even do it.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Dentist Shame');
update life_event_choices set outcome_description = 'Fries, a burger and a nap. Medicine.', cost = 20, benefit = 0, impact_sanity = 5, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Hangover at 30');
update life_event_choices set outcome_description = 'You swear you''ll never drink again. Your liver has heard this before.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Hangover at 30');
update life_event_choices set outcome_description = 'A big glass of water. You feel like a plant that got rained on.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Dehydration');
update life_event_choices set outcome_description = 'A fourth coffee. You can hear colours.', cost = 5, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Dehydration');
update life_event_choices set outcome_description = 'Two calls and a form later, the shop sends a replacement.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Package Stolen');
update life_event_choices set outcome_description = 'You rage at the doorbell footage. The package is gone, and so is your $50.', cost = 50, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Package Stolen');
update life_event_choices set outcome_description = 'Pizza saves the night. The smoke alarm gets a rest.', cost = 30, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Burnt Dinner');
update life_event_choices set outcome_description = 'You eat it anyway. It tastes like regret and carbon.', cost = 0, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Burnt Dinner');
update life_event_choices set outcome_description = 'You bang on the ceiling. They bang back. It is war now.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Noisy Neighbours');
update life_event_choices set outcome_description = 'Foam earplugs. Silence. Bliss.', cost = 5, benefit = 0, impact_sanity = 3, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Noisy Neighbours');
update life_event_choices set outcome_description = 'You don''t burn the house down. You do sleep on the sofa.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Spider Disappearance');
update life_event_choices set outcome_description = 'You sleep with one eye open. The spider sleeps soundly.', cost = 0, benefit = 0, impact_sanity = -5, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Spider Disappearance');
update life_event_choices set outcome_description = 'You plan the week and lay out your clothes. Monday you is grateful.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0
  where choice_order = 1 and life_event_id in (select id from life_events where title = 'Sunday Scaries');
update life_event_choices set outcome_description = 'You stay up until 2am. Monday arrives anyway.', cost = 0, benefit = 0, impact_sanity = -4, impact_income = 0
  where choice_order = 2 and life_event_id in (select id from life_events where title = 'Sunday Scaries');
-- Each choice now carries its own sanity, so the event-level fallback is off.
update life_events set impact_sanity = 0 where title in (
  'The Dental Gamble',
  'The Subscription Vampire',
  'Therapy vs. Savings',
  'The Destination Wedding',
  'The "Buy Now Pay Later" Trap',
  'The Student Loan Email',
  'The Avocado Toast Moment',
  'The Check Engine Light',
  'The 9 PM "Urgent" Email',
  'The "Voluntold" Committee',
  'Return to Office Mandate',
  'The LinkedIn Gloat Post',
  'Pizza Party',
  'Spinach Standoff',
  'The YouTube Ph.D.',
  'The IKEA Meltdown',
  'The Laundry Mountain',
  'The Plant Parent',
  'The Internet Outage',
  'The Grocery Tetris',
  'Zoom Cat Filter',
  'Reply All Apocalypse',
  'Forgot to Mute',
  'Printer Jam',
  'Coworker Oversharing',
  'Performance Review',
  'Free Snacks',
  'The "Quick Sync"',
  'Jargon Overload',
  'Friday 4PM Meeting',
  'Forgot Free Trial',
  'Splitting the Bill',
  'Impulse Buy Regret',
  'Tax Season Panic',
  'Overdraft Fee',
  'Wedding Gift Inflation',
  'Gym Cancellation',
  'Crypto FOMO',
  'Rent Increase',
  'Generic Brand Fail',
  'Ghosted',
  'Awkward Date',
  'Social Battery Dead',
  'Forgot Name',
  'The Ex Sighting',
  'Everyone is Engaged',
  'Cancelled Plans',
  'Accidental Like',
  'Bad Haircut',
  'Same Outfit',
  'WebMD Doom',
  'Mystery Ailment',
  'Dentist Shame',
  'Hangover at 30',
  'Dehydration',
  'Package Stolen',
  'Burnt Dinner',
  'Noisy Neighbours',
  'Spider Disappearance',
  'Sunday Scaries'
);


-- ---------------------------------------------------------------------------
-- Seasonal events and weekly drops (also migration 20261202000000). Needs the
-- released_at / season columns from schema.sql.
-- ---------------------------------------------------------------------------

-- 1. Doorbuster Deal (season: Black Friday (11-20 to 12-02))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Doorbuster Deal', 'A TV is 60% off for the first 20 people in the queue. The doors open at 6am, and people have been queuing since 2am. It is 3:50am and you are, for some reason, awake.', 'challenge', 0, 0, 0, 0, 'ShoppingBag', true, '11-20', '12-02', 'Black Friday', '🛍️', 'Black Friday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Doorbuster Deal')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join the queue', 'You''re person nineteen. You carry a 65-inch TV home on the bus. Your arms will never forgive you.', 350, 0, 1, 3, 0),
    ('Go back to sleep', 'You sleep until 10. The doorbuster TVs sold out by 6:02, and the website''s "deal" is $20 off. You''re rested, which is worth more.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 2. Abandoned Cart (season: Black Friday (11-20 to 12-02))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Abandoned Cart', 'You left $180 of things in your cart. The shop emails: "Still thinking? Here''s 10% off ❤️".', 'neutral', 0, 0, 0, 0, 'ShoppingCart', true, '11-20', '12-02', 'Black Friday', '🛍️', 'Black Friday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Abandoned Cart')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fine. Check out.', 'It arrives in four boxes, one of them for a single candle. You feel seen, and slightly manipulated.', 162, 0, 1, 2, 0),
    ('Delete the email', 'Three more emails follow, each sadder. By Friday they offer 25% off and a short poem.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 3. Cyber Monday Laptop (season: Black Friday (11-20 to 12-02))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Cyber Monday Laptop', 'Your laptop is held together with tape. A good one is $300 off today only.', 'opportunity', 0, 0, 0, 0, 'Laptop', true, '11-20', '12-02', 'Black Friday', '🛍️', 'Black Friday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Cyber Monday Laptop')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Upgrade', 'Everything opens instantly. You finish freelance work faster: about $40 more a month.', 600, 0, 1, 5, 40),
    ('Tape it again', 'The hinge squeaks like a haunted door. It is fine. It is fine.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 4. End-of-Year Party (season: Festive season (12-10 to 12-30))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'End-of-Year Party', 'Open bar, karaoke, and your manager has the microphone.', 'neutral', 0, 0, 0, 0, 'PartyPopper', true, '12-10', '12-30', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'End-of-Year Party')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Duet with your boss', 'You crush a power ballad together. Your next review already feels warmer.', 0, 0, 1, 6, 0),
    ('Leave after one drink', 'You miss the moment accounting did the worm. People talk about it until March.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 5. Gift List Spiral (season: Festive season (12-10 to 12-30))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Gift List Spiral', 'The family gift list is now 14 people, including a cousin''s new partner you''ve met once.', 'challenge', 0, 0, 0, 0, 'Gift', true, '12-10', '12-30', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Gift List Spiral')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy for everyone', 'Fourteen gifts and one wiped-out weekend. The new partner gets you nothing. Noted.', 280, 0, 1, 4, 0),
    ('Propose a name draw', 'Everyone buys one gift. Your aunt calls it "cold". Everyone else calls it genius.', 40, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 6. Flights Home (season: Festive season (12-10 to 12-30))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Flights Home', 'Flights home cost three times the usual price this month. Your mum texts: "so when do you land?"', 'challenge', 0, 0, 0, 0, 'Plane', true, '12-10', '12-30', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Flights Home')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book it', 'Expensive, crowded, delayed, and worth every minute when you see the food.', 450, 0, 1, 8, 0),
    ('Video call instead', 'You watch the family dinner on a phone propped against the salad. Someone forgets to unmute.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 7. Eleven Resolutions (season: New Year (12-31 to 01-10))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Eleven Resolutions', 'New year, new you. You''ve written eleven resolutions. It''s January 1st and you''re eating cold pizza.', 'neutral', 0, 0, 0, 0, 'Target', true, '12-31', '01-10', 'New Year', '🎆', 'New Year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Eleven Resolutions')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pick one and keep it', 'Just one: save a little every week. Weirdly, it sticks.', 0, 0, 1, 5, 0),
    ('Keep all eleven', 'By January 4th you have broken nine. Two survive: "drink water" and "be mysterious".', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 8. New Year's Eve (season: New Year (12-31 to 01-10))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'New Year''s Eve', 'Tickets to the big countdown party cost $90. Your friends are staying in with board games.', 'challenge', 0, 0, 0, 0, 'Sparkles', true, '12-31', '01-10', 'New Year', '🎆', 'New Year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'New Year''s Eve')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Party', 'Fireworks, strangers hugging, a shoe lost somewhere. Iconic.', 90, 0, 1, 6, 0),
    ('Board games', 'Someone flips the board at 11:58pm. Best New Year in ages.', 15, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 9. The Longest Month (season: New Year (12-31 to 01-10))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Longest Month', 'December''s payday came early. January''s comes late. This month has 47 days.', 'challenge', 0, 0, 0, 0, 'CalendarClock', true, '12-31', '01-10', 'New Year', '🎆', 'New Year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Longest Month')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Live on pantry food', 'Rice, a tin of beans and heroic creativity. You invent three dishes. None of them are good.', 0, 0, 1, -4, 0),
    ('Pick up an extra shift', 'Long shift, sore feet, full fridge. January blinks first.', 0, 120, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 10. Valentine's Set Menu (season: Valentine's (02-07 to 02-15))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Valentine''s Set Menu', 'Every restaurant has a "special set menu" at double the price. Your date wants something romantic.', 'neutral', 0, 0, 0, 0, 'Heart', true, '02-07', '02-15', 'Valentine''s', '💘', 'Valentine''s'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Valentine''s Set Menu')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book the set menu', 'Seven tiny courses and a violinist who will not leave. Very romantic. You are still hungry.', 160, 0, 1, 5, 0),
    ('Cook at home', 'You burn the first attempt and nail the second. Candles hide everything.', 30, 0, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 11. Anti-Valentine Party (season: Valentine's (02-07 to 02-15))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Anti-Valentine Party', 'Your single friends are throwing an anti-Valentine party. Dress code: "emotionally available".', 'neutral', 0, 0, 0, 0, 'Users', true, '02-07', '02-15', 'Valentine''s', '💘', 'Valentine''s'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Anti-Valentine Party')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go', 'Breakup-song karaoke until 2am. The healthiest thing you have done all year.', 20, 0, 1, 6, 0),
    ('Judge couples online', 'You scroll past 300 couple photos. You are fine. Totally fine.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 12. February 15th (season: Valentine's (02-07 to 02-15))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'February 15th', 'All the chocolate is 70% off today.', 'opportunity', 0, 0, 0, 0, 'Candy', true, '02-07', '02-15', 'Valentine''s', '💘', 'Valentine''s'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'February 15th')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a year''s supply', 'You now own nine heart-shaped boxes. They last eleven days.', 25, 0, 1, 5, 0),
    ('Walk past', 'Your dentist would be proud. Your heart is a little sad.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 13. Keyboard Prank (season: April Fools (03-30 to 04-02))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Keyboard Prank', 'A colleague swapped every keyboard''s Y and Z keys. Today is deadline day.', 'neutral', 0, 0, 0, 0, 'Keyboard', true, '03-30', '04-02', 'April Fools', '🃏', 'April Fools'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Keyboard Prank')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Laugh and fix it', 'You type "zes" in a client email. The client thinks it is charming.', 0, 0, 1, 3, 0),
    ('Plot revenge', 'You wrap their whole desk in foil. HR sends a memo called "Fun Within Reason".', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 14. Too Good to Be True (season: April Fools (03-30 to 04-02))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Too Good to Be True', 'An email says you''ve won a $1,000 gift card. You never entered anything. It is April 1st.', 'emergency', 0, 0, 0, 0, 'Mail', true, '03-30', '04-02', 'April Fools', '🃏', 'April Fools'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Too Good to Be True')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Click the link', 'It was not a gift card. Your bank calls about a $60 charge from a "premium fan club".', 60, 0, 1, -6, 0),
    ('Delete and report it', 'IT thanks you personally. You feel like a cybersecurity expert.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 15. Fake Engagement (season: April Fools (03-30 to 04-02))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Fake Engagement', 'Your best friend posts a fake engagement announcement as a joke. Your mum has already called their mum.', 'neutral', 0, 0, 0, 0, 'Smartphone', true, '03-30', '04-02', 'April Fools', '🃏', 'April Fools'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Fake Engagement')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Play along', 'The comments become legendary. Two aunties have already booked flights.', 0, 0, 1, 4, 0),
    ('Expose the prank', 'Correct, but boring. The aunties are disappointed. They wanted a wedding.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 16. Mid-Year Review (season: Halfway through the year (06-20 to 07-10))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Mid-Year Review', 'Your manager asks you to "reflect on your growth". You have reflected on nothing.', 'challenge', 0, 0, 0, 0, 'ClipboardCheck', true, '06-20', '07-10', 'Halfway through the year', '☀️', 'Halfway through the year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mid-Year Review')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Prepare properly', 'Three pages of wins. They give you a small raise: $60 more a month.', 0, 0, 1, 2, 60),
    ('Wing it', 'You describe your growth as "vibes". Your manager writes something down.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 17. Halfway Check (season: Halfway through the year (06-20 to 07-10))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Halfway Check', 'Six months gone. Your savings goal for the year is at 23%.', 'neutral', 0, 0, 0, 0, 'PiggyBank', true, '06-20', '07-10', 'Halfway through the year', '☀️', 'Halfway through the year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Halfway Check')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Automate it', 'An automatic transfer every payday. Future you sends a thank-you note.', 0, 0, 1, 4, 0),
    ('"Next half will be different"', 'It will not be different. It will be the same, with more optimism.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 18. Long Weekend (season: Halfway through the year (06-20 to 07-10))
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Long Weekend', 'A long weekend is coming. A cheap trip costs $220. Your couch is free.', 'opportunity', 0, 0, 0, 0, 'Sun', true, '06-20', '07-10', 'Halfway through the year', '☀️', 'Halfway through the year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Long Weekend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go away', 'Sun, sea or snow: you come back feeling human again.', 220, 0, 1, 9, 0),
    ('Staycation', 'You sleep, read and discover your own city has a museum. Who knew.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 19. The Fourteenth Revision (drop: Side hustle chaos, live from 2026-11-30)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Fourteenth Revision', 'Your freelance client wants "just a few small changes". It is revision number fourteen.', 'challenge', 0, 0, 0, 0, 'Briefcase', true, '2026-11-30T00:00:00+00:00', 'Side hustle chaos'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Fourteenth Revision')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Charge for extra revisions', 'They grumble, then pay $120. You learn the most important word in freelancing: "scope".', 0, 120, 1, -2, 0),
    ('Do it for free', 'Revision fifteen arrives at midnight. It is the first version, but "bolder".', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 20. The Lowballer (drop: Side hustle chaos, live from 2026-11-30)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Lowballer', 'You listed a chair for $80. Someone offers $12 and asks if you can deliver.', 'neutral', 0, 0, 0, 0, 'Tag', true, '2026-11-30T00:00:00+00:00', 'Side hustle chaos'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Lowballer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Counter at $70', 'They accept and bring their own van. Faith in humanity: slightly restored.', 0, 70, 1, 3, 0),
    ('Block them', 'Peace. The chair stays. You sit in it, angrily.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 21. Your Candles Went Viral (drop: Side hustle chaos, live from 2026-11-30)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Your Candles Went Viral', 'A video of your homemade candles has 800,000 views. You have nine candles.', 'opportunity', 0, 0, 0, 0, 'Flame', true, '2026-11-30T00:00:00+00:00', 'Side hustle chaos'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Candles Went Viral')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take pre-orders', 'Two hundred orders. You pour wax until 3am for two weeks. Your flat smells incredible.', 0, 400, 1, -5, 0),
    ('Post "sold out"', 'Scarcity makes you look fancy. The nine candles sell for double.', 0, 90, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 22. The Building Group Chat (drop: Neighbours, live from 2026-12-07)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Building Group Chat', 'Your building''s group chat is 300 messages deep in an argument about who keeps taking parcels.', 'neutral', 0, 0, 0, 0, 'MessageCircle', true, '2026-12-07T00:00:00+00:00', 'Neighbours'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Building Group Chat')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Stay silent and read', 'You read every single message. Better than television.', 0, 0, 1, 1, 0),
    ('Post the culprit: a cat', 'It is the neighbour''s cat. The whole building unites. You are a hero.', 0, 0, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 23. The Ladder (drop: Neighbours, live from 2026-12-07)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Ladder', 'Your neighbour borrowed your ladder in March. It is now December.', 'challenge', 0, 0, 0, 0, 'Package', true, '2026-12-07T00:00:00+00:00', 'Neighbours'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ladder')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Knock and ask', 'They return it with a jar of homemade jam and an apology. Excellent trade.', 0, 0, 1, 3, 0),
    ('Buy a new ladder', 'Two days later the old ladder appears outside your door. You now own two ladders.', 60, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 24. The Mystery Smell (drop: Neighbours, live from 2026-12-07)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Mystery Smell', 'Something in your flat smells terrible and you cannot find it.', 'emergency', 0, 0, 0, 0, 'Wind', true, '2026-12-07T00:00:00+00:00', 'Neighbours'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Mystery Smell')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Deep clean everything', 'Behind the fridge: a potato from another era. You light a candle in its memory.', 25, 0, 1, 4, 0),
    ('Open the windows and hope', 'The smell wins. You start spending a lot of evenings at friends'' places.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 25. Office Plant Politics (drop: Office life, live from 2026-12-14)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Office Plant Politics', 'The office plant is dying. Nobody waters it. Everybody has a theory.', 'neutral', 0, 0, 0, 0, 'Leaf', true, '2026-12-14T00:00:00+00:00', 'Office life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Office Plant Politics')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Adopt it', 'New pot, some sunlight, and it thrives. People start calling you "the plant whisperer".', 10, 0, 1, 4, 0),
    ('Let a meeting decide', 'There is now a watering rota. The plant dies during the meeting about the rota.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 26. Coffee Machine Down (drop: Office life, live from 2026-12-14)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Coffee Machine Down', 'The office coffee machine broke. The café downstairs charges $6 a cup.', 'challenge', 0, 0, 0, 0, 'Coffee', true, '2026-12-14T00:00:00+00:00', 'Office life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Coffee Machine Down')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Café every day', 'A month of excellent coffee and a month of $6 receipts.', 60, 0, 1, 3, 0),
    ('Bring a flask', 'Your flask becomes a personality trait. Colleagues ask for refills.', 15, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 27. Project Phoenix (drop: Office life, live from 2026-12-14)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Project Phoenix', 'You were added to a project called "Phoenix" by mistake. Nobody knows what Phoenix is.', 'neutral', 0, 0, 0, 0, 'UserPlus', true, '2026-12-14T00:00:00+00:00', 'Office life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Project Phoenix')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to the meetings', 'Three weeks in, you discover Phoenix is a rebrand of the stapler policy.', 0, 0, 1, -3, 0),
    ('Quietly leave the chat', 'Nobody notices. Phoenix rises without you.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 28. The Sneaky Fee (drop: Money moves, live from 2026-12-21)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Sneaky Fee', 'You notice your bank charges $12 a month for an account you thought was free.', 'challenge', 0, 0, 0, 0, 'Landmark', true, '2026-12-21T00:00:00+00:00', 'Money moves'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Sneaky Fee')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Switch banks', 'An hour of forms, and now it really is free. That is $144 a year back.', 0, 0, 1, 3, 12),
    ('Complain online', 'The bank replies with a sad emoji and a link to its fees page.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 29. Round-Up Savings (drop: Money moves, live from 2026-12-21)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Round-Up Savings', 'Your banking app offers to round up every purchase and save the spare change.', 'opportunity', 0, 0, 0, 0, 'Coins', true, '2026-12-21T00:00:00+00:00', 'Money moves'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Round-Up Savings')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Turn it on', 'Coffee for $3.40? Sixty cents to savings. Painless and strangely satisfying.', 0, 0, 1, 4, 0),
    ('Maybe next month', 'You will not do it next month.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 30. A Friend's Hot Tip (drop: Money moves, live from 2026-12-21)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'A Friend''s Hot Tip', 'A friend swears a company is about to "moon". He has a spreadsheet and a lot of emojis.', 'neutral', 0, 0, 0, 0, 'TrendingUp', true, '2026-12-21T00:00:00+00:00', 'Money moves'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A Friend''s Hot Tip')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Invest $200', 'It drops 30% by Friday. The spreadsheet had a typo.', 200, 0, 1, -3, 0),
    ('Stick with an index fund', 'Boring, sensible, growing. Your friend calls you a coward. Your friend is now very quiet.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 31. Only Calls When Moving (drop: Love and friends, live from 2026-12-28)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Only Calls When Moving', 'A friend calls for the first time in a year. They are moving house on Saturday.', 'challenge', 0, 0, 0, 0, 'Phone', true, '2026-12-28T00:00:00+00:00', 'Love and friends'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Only Calls When Moving')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Help them move', 'Eight hours, four flights of stairs, one pizza. "I owe you," they say. Neither of you believes it.', 0, 0, 1, -4, 0),
    ('Say you''re busy', 'You''re busy doing nothing. It''s glorious.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 32. Meet the Parents (drop: Love and friends, live from 2026-12-28)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Meet the Parents', 'Your partner''s parents invite you to dinner. Their family group chat has already studied your photos.', 'challenge', 0, 0, 0, 0, 'Users', true, '2026-12-28T00:00:00+00:00', 'Love and friends'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Meet the Parents')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bring a nice gift', 'Flowers for one, good coffee for the other. You are invited to the next family holiday.', 45, 0, 1, 5, 0),
    ('Rely on charm', 'Your charm works on the dog. The parents are reserving judgement.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 33. The Reunion (drop: Love and friends, live from 2026-12-28)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Reunion', 'Your old class is having a reunion. Everyone will ask what you do now.', 'neutral', 0, 0, 0, 0, 'Users', true, '2026-12-28T00:00:00+00:00', 'Love and friends'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Reunion')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go, confidently', 'Half the class is still figuring it out too. You leave feeling surprisingly normal.', 40, 0, 1, 4, 0),
    ('Watch the photos online', 'Everyone looks successful in photos. Nobody looks like that in real life.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 34. The Therapy Waitlist (drop: Look after yourself, live from 2027-01-04)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Therapy Waitlist', 'You finally book therapy. The free waitlist is six weeks; a private session is $90.', 'neutral', 0, 0, 0, 0, 'HeartHandshake', true, '2027-01-04T00:00:00+00:00', 'Look after yourself'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Therapy Waitlist')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay for a private session', 'You talk for an hour and leave lighter than you arrived.', 90, 0, 1, 8, 0),
    ('Waitlist and journal', 'Six weeks of journalling. You fill a notebook with things you did not know you felt.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 35. Saturday Run Club (drop: Look after yourself, live from 2027-01-04)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Saturday Run Club', 'A free run club meets every Saturday at 7am. It is cold. It is very early.', 'opportunity', 0, 0, 0, 0, 'Footprints', true, '2027-01-04T00:00:00+00:00', 'Look after yourself'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Saturday Run Club')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go', 'You run 5k, get a free banana and make three friends. Saturdays feel different now.', 0, 0, 1, 6, 0),
    ('Stay in bed', 'You hear them run past your window. Smug, but also jealous.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 36. Screen Time Report (drop: Look after yourself, live from 2027-01-04)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Screen Time Report', 'Your phone says you averaged nine hours of screen time a day last week.', 'neutral', 0, 0, 0, 0, 'Smartphone', true, '2027-01-04T00:00:00+00:00', 'Look after yourself'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Screen Time Report')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Set app limits', 'Day one is awful. By day four you have read a whole book. Who are you?', 0, 0, 1, 4, 0),
    ('Turn off the report', 'Problem solved: you can no longer see the problem.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- ===== 157-236: migration 20261212000000 (40 live now, 40 in weekly drops from 11 Jan 2027) =====

-- 1. The Tipping Screen
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Tipping Screen', 'The café card machine swivels round: 18%, 22% or 25%. For a bottle of water from the fridge. The barista is watching.', 'neutral', 0, 0, 0, 0, 'CreditCard', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Tipping Screen')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Tap 25% and die inside', 'The barista says "have a great day!" with real warmth. You paid $1.25 for warmth.', 4, 0, 1, -1, 0),
    ('Press "No tip"', 'The screen goes silent. The barista goes silent. The music somehow goes silent.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 2. Self-Checkout Showdown
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Self-Checkout Showdown', '"Unexpected item in the bagging area." There is nothing in the bagging area. There has never been anything in the bagging area.', 'neutral', 0, 0, 0, 0, 'ShoppingCart', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Self-Checkout Showdown')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Wave for help', 'A teenager types a six-digit code without looking. You feel like a medieval peasant meeting electricity.', 0, 0, 1, -1, 0),
    ('Abandon the shopping', 'You walk out with nothing but your dignity. Dinner is crackers and resentment.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 3. The 7-Minute Voice Note
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The 7-Minute Voice Note', 'Your friend sent a 7-minute voice note. The first 40 seconds are wind.', 'neutral', 0, 0, 0, 0, 'MessageCircle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The 7-Minute Voice Note')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Listen at 2x speed', 'They sound like a chipmunk confessing a crime. The actual news: they cut their fringe.', 0, 0, 1, 2, 0),
    ('Reply "omg 😭"', 'It works for everything. They reply "RIGHT??". You will never know what happened.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 4. Phone at 1%
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Phone at 1%', 'Your phone is on 1%. Your ride is 3 minutes away. Your charger is at home, smugly charging nothing.', 'challenge', 0, 0, 0, 0, 'Battery', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Phone at 1%')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a $25 power bank', 'Overpriced, ugly, and your best friend now. You name it Gerald.', 25, 0, 1, 3, 0),
    ('Screenshot the map and pray', 'The phone dies at the roundabout. You navigate by vibes and arrive 20 minutes late, reborn.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 5. Autocorrect Betrayal
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Autocorrect Betrayal', 'You texted your manager "Sorry, running late, see you shirtly." It was not "shortly".', 'neutral', 0, 0, 0, 0, 'Smartphone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Autocorrect Betrayal')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send a correction', '"*shortly". Your manager replies "👀". The whole office knows by lunch.', 0, 0, 1, -2, 0),
    ('Commit to the bit', 'You arrive in your best shirt. Your manager laughs so hard they forget you were late.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 6. The Sneaker Drop
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Sneaker Drop', 'Limited trainers drop at 10am. 400 pairs. 80,000 people. Your thumb is ready.', 'challenge', 0, 0, 0, 0, 'ShoppingBag', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Sneaker Drop')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Enter the raffle', 'You lose to a bot named "xX_kicks_Xx". The bot has 400 pairs. Capitalism is undefeated.', 0, 0, 1, -2, 0),
    ('Buy from a reseller', 'You pay $380 for $120 shoes. You will never wear them in rain, which means you will never wear them.', 380, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 7. Concert Ticket Queue
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Concert Ticket Queue', 'You are number 48,213 in the ticket queue. The progress bar has not moved since Tuesday.', 'challenge', 0, 0, 0, 0, 'Ticket', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Concert Ticket Queue')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Wait it out', 'You get in at last. Only "obstructed view, behind pillar" is left. You buy it. You see one-third of the singer. Iconic third.', 140, 0, 1, 5, 0),
    ('Close the tab', 'Your friends send 90 videos from the concert. You watch all of them. Free, and painful.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 8. Brunch Queue
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Brunch Queue', 'The brunch place everyone posts about has a 70-minute queue. The menu has a $19 slice of toast.', 'neutral', 0, 0, 0, 0, 'Utensils', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Brunch Queue')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Queue for the toast', 'It is genuinely incredible toast. You post it. 4 likes. One of them is your mum.', 38, 0, 1, 3, 0),
    ('Make eggs at home', 'Your eggs are rubbery but free. You take an aesthetic photo anyway. 6 likes. Mum again.', 6, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 9. The Free Gym Session
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Free Gym Session', 'The gym offers a free session with a personal trainer. His name is Blaze. He has never had a carb.', 'opportunity', 0, 0, 0, 0, 'Dumbbell', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Free Gym Session')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do the session', 'Blaze shouts "ONE MORE" eleven times. You cannot sit down for three days. You feel amazing, eventually.', 0, 0, 1, 3, 0),
    ('Sign up for 12 sessions', 'Blaze becomes your hype man. You can now carry all the shopping in one trip. Worth it.', 360, 0, 2, 7, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 10. Smartwatch Judgement
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Smartwatch Judgement', 'Your smartwatch says "You have been sitting for 6 hours. Time to stand!" It is 11pm. You are in bed.', 'neutral', 0, 0, 0, 0, 'Activity', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Smartwatch Judgement')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Stand up, out of guilt', 'You stand in the dark like a lighthouse. The watch gives you a tiny trophy. Pathetically, it works.', 0, 0, 1, 2, 0),
    ('Turn off notifications', 'The watch is now a very expensive clock. Peace returns to the kingdom.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 11. The Sourdough Phase
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Sourdough Phase', 'A friend gives you a sourdough starter called "Doug". It needs feeding twice a day. It is basically a pet.', 'neutral', 0, 0, 0, 0, 'Flame', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Sourdough Phase')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Raise Doug', 'Your first loaf could stop a door. Your fifth could win awards. You stop buying bread.', 15, 0, 1, 5, 8),
    ('Let Doug go', 'Doug passes quietly at the back of the fridge. Your friend asks after him weekly.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 12. Air Fryer Evangelist
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Air Fryer Evangelist', 'Your coworker has mentioned their air fryer 31 times this week. Today they brought a printed brochure.', 'neutral', 0, 0, 0, 0, 'Zap', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Air Fryer Evangelist')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy one', 'It is, annoyingly, life-changing. You become the person who mentions their air fryer.', 90, 0, 1, 4, 0),
    ('Resist', 'You stay strong. They send you a recipe every morning at 6:14am.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 13. Your Friend Started a Podcast
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Your Friend Started a Podcast', 'Your friend started a podcast about "mindset". Episode 1 is 3 hours long. They want honest feedback.', 'neutral', 0, 0, 0, 0, 'Music', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Friend Started a Podcast')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Give honest feedback', '"Maybe a bit shorter?" Episode 2 is 4 hours. It is about feedback.', 0, 0, 1, -2, 0),
    ('Leave a 5-star review', 'You are thanked by name in Episode 3. Your mum hears it. She is so proud of you, somehow.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 14. The Business Opportunity
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Business Opportunity', 'An old school friend you haven''t spoken to in 6 years messages: "Hey hun!! Have you ever thought about being your own boss? 💕"', 'challenge', 0, 0, 0, 0, 'Rocket', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Business Opportunity')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hear them out', 'It is a $500 starter kit of shakes. You are now "building an empire" from a garage full of powder.', 500, 0, 1, -6, 0),
    ('"No thanks, hun 💕"', 'They reply "no worries! the offer stands 💕💕". The offer will stand forever.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 15. The AI Wrote It
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The AI Wrote It', 'You asked an AI to write your out-of-office. It wrote a 400-word poem about rest.', 'neutral', 0, 0, 0, 0, 'Laptop', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The AI Wrote It')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Use the poem', 'Clients love it. One replies with their own poem. You have accidentally started a movement.', 0, 0, 1, 4, 0),
    ('Write "Back Monday"', 'Efficient. Cold. Correct. Your inbox respects you.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 16. Gym Mirror Incident
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Gym Mirror Incident', 'You waved at someone in the gym mirror. They were waving at someone behind you. You both saw it happen.', 'neutral', 0, 0, 0, 0, 'Eye', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Gym Mirror Incident')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pretend it was a stretch', 'Smooth arm stretch, then the other arm. Nobody is fooled. You do 4 extra sets out of shame.', 0, 0, 1, 1, 0),
    ('Change gyms', 'New gym, $10 more a month, zero witnesses.', 0, 0, 2, 2, -10)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 17. The Haunted Printer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Haunted Printer', 'The office printer has started printing pages nobody sent. Today it printed a lasagne recipe.', 'neutral', 0, 0, 0, 0, 'Printer', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Haunted Printer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Make the lasagne', 'It is the best lasagne of your life. The printer is now considered a colleague.', 22, 0, 1, 5, 0),
    ('Report it to IT', 'IT says "have you tried turning it off and on again". The printer prints "no".', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 18. Reply Guy Manager
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Reply Guy Manager', 'Your manager now replies to every message with just "?". Even "good morning" got a "?".', 'challenge', 0, 0, 0, 0, 'MessageSquare', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Reply Guy Manager')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask what "?" means', 'Turns out they think it''s a friendly wave. You teach them emojis. Morale up 40%.', 0, 0, 1, 4, 0),
    ('Reply with "?" too', 'A war of question marks begins. HR is cc''d. HR replies "?".', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 19. Camera On, Unexpectedly
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Camera On, Unexpectedly', 'The meeting says "cameras on today!" You are in a hoodie with a face mask on. The green kind.', 'neutral', 0, 0, 0, 0, 'Video', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Camera On, Unexpectedly')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Turn it on anyway', 'You look like a swamp creature in finance. Your boss laughs. Your bond is permanent now.', 0, 0, 1, 3, 0),
    ('"My camera is broken"', 'Third time this month. IT sends you a $70 webcam. You are now trapped.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 20. The Salary Negotiation
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Salary Negotiation', 'You got a job offer elsewhere. Your manager says "let''s talk about what would make you stay".', 'opportunity', 0, 0, 0, 0, 'Briefcase', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Salary Negotiation')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask for 10% more', 'Long pause. "We can do 7." You say "8 and a better chair." You get both.', 0, 0, 1, 6, 160),
    ('Panic and say "it''s fine"', 'You walk out with nothing but a "we value you" and a branded water bottle.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 21. Open-Plan Microwave
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Open-Plan Microwave', 'Someone microwaved fish in the open-plan office. The smell has reached the third floor.', 'neutral', 0, 0, 0, 0, 'Wind', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Open-Plan Microwave')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Investigate', 'It was the CEO. You say nothing. You know too much now.', 0, 0, 1, 1, 0),
    ('Work from a café', 'Fish-free and productive, but the café coffees add up.', 18, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 22. Jury Duty Letter
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Jury Duty Letter', 'You have been called for jury duty. The letter says it could take "one to six weeks".', 'neutral', 0, 0, 0, 0, 'Mail', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Jury Duty Letter')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Serve', 'Week one: a stolen garden gnome. You take it very seriously. Justice is served. The gnome is returned.', 0, 0, 1, 3, 0),
    ('Ask to postpone', 'Granted, for six months. Future you will deal with the gnome.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 23. Locked Out
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Locked Out', 'The door shuts. Your keys are inside, on the counter, mocking you.', 'emergency', 0, 0, 0, 0, 'Home', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Locked Out')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call a locksmith', '$140 and 9 seconds of work. You ask how. He says "experience". You''ll never sleep again.', 140, 0, 1, -3, 0),
    ('Wait for your flatmate', 'Three hours on the stairs. You learn the life story of a neighbour''s cat.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 24. Phone Screen Crack
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Phone Screen Crack', 'You dropped your phone. Face down. On concrete. You lift it slowly, like an archaeologist.', 'emergency', 0, 0, 0, 0, 'Smartphone', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Phone Screen Crack')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get the screen fixed', 'Good as new, $180 lighter. You buy a case that looks like a brick.', 180, 0, 1, 2, 0),
    ('Live with the spiderweb', 'Every text now looks threatening. You cut your thumb on a meme.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 25. Coffee on the Laptop
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Coffee on the Laptop', 'You knocked a full coffee over your laptop. It made a noise like a sad robot.', 'emergency', 0, 0, 0, 0, 'Laptop', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Coffee on the Laptop')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Repair shop', 'They save it, and your files. The technician asks if you take sugar. Not funny. Very funny.', 260, 0, 1, -2, 0),
    ('Rice and prayer', 'Two days in rice. It turns on, but the "E" key is gone. You now write lik this.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 26. The Parking Ticket
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Parking Ticket', 'You parked for "two minutes". You came back to a $65 ticket and a warden still writing.', 'challenge', 0, 0, 0, 0, 'Car', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Parking Ticket')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it', 'Paid on time, so it''s only $65. Your wallet sighs.', 65, 0, 1, -2, 0),
    ('Appeal with a 3-page letter', 'Your letter includes a diagram. They cancel the ticket, possibly out of respect.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 27. Fridge Dies
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Fridge Dies', 'Your fridge died in the night. Everything inside is now "room-temperature food".', 'emergency', 0, 0, 0, 0, 'Box', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Fridge Dies')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a new fridge', 'It hums, it lights up, it has an egg tray you''ll never use. Worth it.', 480, 0, 1, 2, 0),
    ('Second-hand from a neighbour', '$60 and slightly loud. You call it "The Generator". It keeps milk cold.', 60, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 28. Heatwave
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Heatwave', 'It is 38°C. Your fan is just blowing hot air in a circle like a little hairdryer.', 'challenge', 0, 0, 0, 0, 'Sun', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Heatwave')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy an air conditioner', 'Bliss. Then the power bill comes: about $25 more a month all summer.', 320, 0, 1, 6, -25),
    ('Wet towels and suffering', 'You sleep under a damp towel like a burrito. You survive. Barely.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 29. Mystery Charge
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Mystery Charge', 'Your bank statement has a $49.99 charge from "BRX*SERV 7741". You have no idea what that is.', 'challenge', 0, 0, 0, 0, 'Receipt', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mystery Charge')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Dispute it', 'It was a fake charge. The bank refunds it and sends you a new card. You feel like a detective.', 0, 50, 1, 4, 0),
    ('Assume you bought something', 'It renews every month. You never find out what it is.', 0, 0, 2, -2, -50)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 30. The Phishing Text
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Phishing Text', '"Your parcel could not be delivered. Pay $1.99 here: rnail-p0st.co." You are expecting a parcel.', 'emergency', 0, 0, 0, 0, 'AlertTriangle', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Phishing Text')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Report and delete', 'You forward it to your bank''s fraud team. Your parcel arrives the next day like nothing happened.', 0, 0, 1, 3, 0),
    ('Click the link', 'It wanted your card details. You cancel the card in time, but it costs a weekend of phone calls.', 30, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 31. Credit Limit Raised
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Credit Limit Raised', 'Your bank says "Great news! We''ve raised your credit limit to $8,000!" It was not great news.', 'neutral', 0, 0, 0, 0, 'CreditCard', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Credit Limit Raised')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask them to lower it', 'The person on the phone has never been asked this. They need a manager. Respect.', 0, 0, 1, 3, 0),
    ('"Just for emergencies"', 'A sale is an emergency. A holiday is an emergency. You now pay $40 a month in interest.', 0, 0, 2, -3, -40)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 32. Extended Warranty
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Extended Warranty', 'You bought a $40 kettle. The cashier offers a 3-year warranty for $15. "Kettles fail all the time."', 'neutral', 0, 0, 0, 0, 'Receipt', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Extended Warranty')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the warranty', 'The kettle outlives the warranty, the cashier and possibly you.', 15, 0, 1, -1, 0),
    ('Live dangerously', 'Three years, zero problems. You boil water like a rebel.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 33. The Retirement Email
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Retirement Email', 'HR emails: "Your employer matches pension contributions up to 5%." You have been ignoring this for a year.', 'opportunity', 0, 0, 0, 0, 'PiggyBank', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Retirement Email')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sign up', 'Your take-home drops a bit, but free money appears in your pension. Future you does a little dance.', 0, 0, 1, 4, -60),
    ('"Retirement is ages away"', 'You just turned down free money. Somewhere, an economist faints.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 34. Payday Treat Logic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Payday Treat Logic', 'It''s payday. You "deserve a treat". You also deserved one yesterday, and the day before.', 'challenge', 0, 0, 0, 0, 'Gift', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Treat Logic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('One small treat', 'A nice coffee and a pastry. Joy, contained.', 9, 0, 1, 3, 0),
    ('Treat yourself, properly', 'New trainers, takeaway, a candle called "Velvet Midnight". You need a treat to recover from the treat.', 220, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 35. Insurance Renewal
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Insurance Renewal', 'Your renewal quote went up 40%. Nothing changed. You are older. Apparently that''s a crime now.', 'challenge', 0, 0, 0, 0, 'FileText', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Insurance Renewal')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Shop around', 'An hour on comparison sites. Same cover, $18 a month cheaper. You''re basically a hedge fund.', 0, 0, 1, 2, 18),
    ('Auto-renew', 'You pay the "loyalty" price. Loyalty is expensive.', 0, 0, 2, -2, -18)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 36. The Group Gift
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'The Group Gift', 'Someone in the office is leaving. A card is going round with a "suggested $20" for a gift. You''ve never met them.', 'neutral', 0, 0, 0, 0, 'Gift', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Group Gift')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Chip in $20', 'You write "Good luck with everything!!" Classic. Timeless. Meaningless.', 20, 0, 1, 1, 0),
    ('Sign without paying', 'Your name sits alone, uncovered by money. Everyone can see. Everyone.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 37. Stag & Hen Season
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Stag & Hen Season', 'Your friend''s bachelor weekend is abroad: flights, villa, matching T-shirts. Total: $900.', 'challenge', 0, 0, 0, 0, 'PartyPopper', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Stag & Hen Season')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go', 'Three days, zero sleep, one ruined T-shirt. Legendary memories you can''t fully remember.', 900, 0, 1, 6, 0),
    ('Join for one night only', 'You fly in for the dinner. Cheaper, still fun, and you miss the incident at the go-karts.', 300, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 38. Friend's Baby Shows Up
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Friend''s Baby Shows Up', 'A friend visits with their baby. The baby looks at you like it knows your bank balance.', 'neutral', 0, 0, 0, 0, 'Baby', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Friend''s Baby Shows Up')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hold the baby', 'It falls asleep on you. You understand everything now. You also have a wet shoulder.', 0, 0, 1, 5, 0),
    ('Give a respectful wave', 'The baby cries. Message received. You were judged and found wanting.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 39. Sibling Borrowed Your Jacket
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Sibling Borrowed Your Jacket', 'Your sibling "borrowed" your favourite jacket. You just saw it on their Instagram. At a festival.', 'neutral', 0, 0, 0, 0, 'Shirt', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sibling Borrowed Your Jacket')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Demand it back', 'It comes back smelling of festival. You will never know what happened to the pocket.', 0, 0, 1, -1, 0),
    ('Let it go, ask for a favour later', 'You now own a sibling IOU. Valuable currency in any family.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 40. Grandma's Envelope
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active)
    SELECT 'Grandma''s Envelope', 'Grandma slips you an envelope. "Don''t tell your mother." It feels thick.', 'opportunity', 0, 0, 0, 0, 'Gift', true
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Grandma''s Envelope')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Accept it graciously', '$100 in crisp notes and a handwritten "buy something sensible". You buy something sensible. Mostly.', 0, 100, 1, 5, 0),
    ('Refuse politely', 'She puts it in your coat pocket when you aren''t looking. Grandmas always win.', 0, 100, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 41. Train Strike (drop: Getting around, live from 2027-01-11)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Train Strike', 'Trains are on strike tomorrow. Your meeting is not on strike.', 'challenge', 0, 0, 0, 0, 'Clock', true, '2027-01-11T00:00:00+00:00', 'Getting around'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Train Strike')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get a rideshare', 'Surge pricing: $58. The driver plays whale sounds. You arrive calm and broke.', 58, 0, 1, 1, 0),
    ('Ask to work from home', 'Granted. You attend in pyjama bottoms and a very serious shirt.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 42. The E-Scooter (drop: Getting around, live from 2027-01-11)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The E-Scooter', 'An e-scooter is parked outside. $1 to unlock, 30 cents a minute. You''ve never ridden one.', 'neutral', 0, 0, 0, 0, 'Zap', true, '2027-01-11T00:00:00+00:00', 'Getting around'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The E-Scooter')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ride it', 'You go 4 metres, wobble, and scream. Then you get it. You arrive grinning and windswept.', 6, 0, 1, 4, 0),
    ('Walk like a normal person', 'A scooter overtakes you with someone screaming on it. You feel wise.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 43. Bike Stolen (drop: Getting around, live from 2027-01-11)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Bike Stolen', 'Your bike is gone. Only the lock remains, cut cleanly, like a message.', 'emergency', 0, 0, 0, 0, 'AlertTriangle', true, '2027-01-11T00:00:00+00:00', 'Getting around'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Bike Stolen')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a second-hand bike', 'It''s a bit rusty but loyal. You buy a lock that weighs more than the bike.', 160, 0, 1, 1, 0),
    ('Take the bus', 'The bus is fine. The bus is fine. It''s $45 a month more, but the bus is fine.', 0, 0, 2, -3, -45)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 44. Missed the Last Bus (drop: Getting around, live from 2027-01-11)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Missed the Last Bus', 'The last bus leaves as you round the corner. The driver sees you. The driver does not stop.', 'challenge', 0, 0, 0, 0, 'Moon', true, '2027-01-11T00:00:00+00:00', 'Getting around'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Missed the Last Bus')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Taxi home', '$42. The driver tells you about his three ex-wives. You learn a lot.', 42, 0, 1, -1, 0),
    ('Walk the hour home', 'You discover a 24-hour bakery on the way. Life-changing croissant at 2am.', 3, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 45. Flat Tyre (drop: Getting around, live from 2027-01-11)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Flat Tyre', 'Your tyre is flat. Completely flat. Like your energy on a Monday.', 'emergency', 0, 0, 0, 0, 'Car', true, '2027-01-11T00:00:00+00:00', 'Getting around'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Flat Tyre')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Change it yourself', 'One video tutorial, two hours and one injured knuckle. You did it. You are unstoppable.', 0, 0, 1, 3, 0),
    ('Call roadside help', 'They arrive in 90 minutes and fix it in 4. $85. You watch respectfully.', 85, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 46. Adopt a Cat? (drop: Pet life, live from 2027-01-18)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Adopt a Cat?', 'The shelter posted a one-eyed cat called Admiral Whiskers. He has been there 200 days.', 'opportunity', 0, 0, 0, 0, 'Heart', true, '2027-01-18T00:00:00+00:00', 'Pet life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Adopt a Cat?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Adopt the Admiral', 'He sleeps on your keyboard and judges your choices. Food and litter: about $40 a month. Your heart: full.', 120, 0, 1, 8, -40),
    ('Share the post instead', 'Someone else adopts him. You see photos. He looks happy. You are happy. Mostly.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 47. The Vet Bill (drop: Pet life, live from 2027-01-18)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Vet Bill', 'Your dog ate a sock. A whole sock. He looks proud.', 'emergency', 0, 0, 0, 0, 'Activity', true, '2027-01-18T00:00:00+00:00', 'Pet life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Vet Bill')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Rush to the vet', 'The sock is retrieved. The bill is $420. The dog wags like he''s won.', 420, 0, 1, -2, 0),
    ('Wait and watch', 'The sock reappears two days later, in the garden. You do not talk about it.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 48. Cat vs. Glass (drop: Pet life, live from 2027-01-18)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Cat vs. Glass', 'Your cat is slowly pushing a full glass of water towards the edge of the table, looking at you.', 'neutral', 0, 0, 0, 0, 'Eye', true, '2027-01-18T00:00:00+00:00', 'Pet life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Cat vs. Glass')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Save the glass', 'You lunge. The cat waits until you sit down, then does it again. You have lost.', 0, 0, 1, -1, 0),
    ('Let it happen', 'Crash. The cat walks away, satisfied. You both know who runs this house.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 49. Pet-Sitting a Friend's Parrot (drop: Pet life, live from 2027-01-18)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Pet-Sitting a Friend''s Parrot', 'Your friend asks you to watch their parrot for a week. It knows four swear words and your name now.', 'neutral', 0, 0, 0, 0, 'Bird', true, '2027-01-18T00:00:00+00:00', 'Pet life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Pet-Sitting a Friend''s Parrot')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say yes', 'The parrot learns your ringtone. Your friend pays you $80 and a bottle of wine.', 0, 80, 1, 2, 0),
    ('Politely decline', 'Your friend finds someone else. The parrot apparently says your name anyway.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 50. Dog Walking Side Gig (drop: Pet life, live from 2027-01-18)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Dog Walking Side Gig', 'A neighbour asks if you could walk their two huskies every evening. They pay $15 a walk.', 'opportunity', 0, 0, 0, 0, 'Footprints', true, '2027-01-18T00:00:00+00:00', 'Pet life'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dog Walking Side Gig')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the job', 'The huskies walk you, mostly. You get fit, and about $120 more a month.', 0, 0, 1, 3, 120),
    ('Keep your evenings', 'The huskies howl when you pass. It feels personal.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 51. Payday Fake-Out (drop: Payday, live from 2027-01-25)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Payday Fake-Out', 'You checked your account at midnight. Payday hasn''t landed. You checked again at 12:01.', 'neutral', 0, 0, 0, 0, 'Clock', true, '2027-01-25T00:00:00+00:00', 'Payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Fake-Out')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Refresh until it lands', 'It lands at 6:43am. You saw every minute of the night. You feel rich and terrible.', 0, 0, 1, -3, 0),
    ('Go to sleep like an adult', 'You wake up and it''s there. Like magic. Like Christmas. Like a functioning adult.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 52. The Budget Spreadsheet (drop: Payday, live from 2027-01-25)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Budget Spreadsheet', 'You made a budget spreadsheet with colours and formulas. It looks like a work of art.', 'opportunity', 0, 0, 0, 0, 'FileText', true, '2027-01-25T00:00:00+00:00', 'Payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Budget Spreadsheet')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Actually follow it', 'Month one: you find $70 of subscriptions you forgot. The spreadsheet pays for itself.', 0, 0, 1, 3, 70),
    ('Admire it and close it', 'You open it once a month to change the colours. It is a beautiful lie.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 53. The Emergency Fund (drop: Payday, live from 2027-01-25)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Emergency Fund', 'A money video says you should have 3 months of costs saved "for emergencies". You have enough for three sandwiches.', 'challenge', 0, 0, 0, 0, 'PiggyBank', true, '2027-01-25T00:00:00+00:00', 'Payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Emergency Fund')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Start with $5 a week', 'It''s not much. Next week it''ll be $5 more. Your shoulders already feel lighter. Interesting.', 0, 0, 1, 5, 0),
    ('Watch another money video', 'This one says to buy a yacht and rent it out. You don''t have a yacht. Or a plan.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 54. Payday Group Dinner (drop: Payday, live from 2027-01-25)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Payday Group Dinner', 'It''s payday, so the group chat wants dinner at the new steakhouse. Mains start at $48.', 'neutral', 0, 0, 0, 0, 'Utensils', true, '2027-01-25T00:00:00+00:00', 'Payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Group Dinner')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go big', 'Steak, dessert, a cocktail with smoke coming out of it. You leave a different person, but poorer.', 110, 0, 1, 5, 0),
    ('Suggest the noodle place', 'Everyone pretends to be annoyed, then has the best night. Noodle place forever.', 25, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 55. Split the Bill Evenly? (drop: Payday, live from 2027-01-25)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Split the Bill Evenly?', 'You had a salad and tap water. Someone across from you ordered lobster. "Let''s just split it evenly!"', 'challenge', 0, 0, 0, 0, 'Divide', true, '2027-01-25T00:00:00+00:00', 'Payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Split the Bill Evenly?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Split it', '$74 for a salad. Your lettuce now has a mortgage.', 74, 0, 1, -3, 0),
    ('Pay for what you had', 'Awkward pause, then two others do the same. You started a revolution.', 18, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 56. The Cleaning Fee (drop: Holiday mode, live from 2027-02-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Cleaning Fee', 'The holiday flat is $80 a night. Then a $90 cleaning fee. Then a $40 service fee. Then a "vibes" fee.', 'challenge', 0, 0, 0, 0, 'Home', true, '2027-02-01T00:00:00+00:00', 'Holiday mode'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Cleaning Fee')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book it anyway', 'Lovely flat. The checkout list asks you to clean, strip the beds and take the bins out. For the cleaning fee.', 410, 0, 1, 4, 0),
    ('Book a hotel', 'Slightly smaller, but breakfast is included and nobody asks you to vacuum.', 360, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 57. Lost Luggage (drop: Holiday mode, live from 2027-02-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Lost Luggage', 'You arrive. Your suitcase does not. The screen says it is "in transit", which means nobody knows.', 'emergency', 0, 0, 0, 0, 'Package', true, '2027-02-01T00:00:00+00:00', 'Holiday mode'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Lost Luggage')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy emergency clothes', 'Your holiday photos are all in one souvenir T-shirt. Committed to the theme.', 120, 0, 1, -2, 0),
    ('Wait at the airport', 'It arrives on the last day. It went on holiday without you. It looks rested.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 58. Timeshare Pitch (drop: Holiday mode, live from 2027-02-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Timeshare Pitch', 'A smiling man offers a "free" breakfast and boat trip. You just need to listen to a "quick presentation".', 'neutral', 0, 0, 0, 0, 'Ticket', true, '2027-02-01T00:00:00+00:00', 'Holiday mode'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Timeshare Pitch')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go for the free breakfast', 'Four hours in a windowless room. You leave with a croissant and no timeshare. Undefeated.', 0, 0, 1, -3, 0),
    ('Keep walking', 'He follows you for two streets, then gives up. You eat breakfast in peace, and you pay for it.', 14, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 59. Sunburn (drop: Holiday mode, live from 2027-02-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Sunburn', 'You fell asleep on the beach. You are now two colours. Your back looks like a strawberry.', 'neutral', 0, 0, 0, 0, 'Sun', true, '2027-02-01T00:00:00+00:00', 'Holiday mode'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sunburn')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy aloe gel', 'Sticky but cool. You walk like a robot for two days.', 12, 0, 1, 0, 0),
    ('Tough it out', 'You sleep standing up like a horse. You learn about suncream the hard way.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 60. Airport Snacks (drop: Holiday mode, live from 2027-02-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Airport Snacks', 'At the airport, a bottle of water costs $6 and a sandwich costs $14. The sandwich is mostly bread.', 'neutral', 0, 0, 0, 0, 'Plane', true, '2027-02-01T00:00:00+00:00', 'Holiday mode'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Airport Snacks')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the sandwich', 'Three slices of tomato, emotional damage. You eat it slowly to make it last.', 20, 0, 1, -1, 0),
    ('Bring snacks from home next time', 'You arrive with a backpack full of crackers. Other travellers look at you with envy.', 4, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 61. The Cold Plunge (drop: Wellness era, live from 2027-02-08)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Cold Plunge', 'Everyone online is doing cold plunges. Your friend invites you to try one. It''s 3°C.', 'neutral', 0, 0, 0, 0, 'Droplets', true, '2027-02-08T00:00:00+00:00', 'Wellness era'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Cold Plunge')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get in', 'You make a sound that only dolphins can hear. You feel incredible. You never do it again.', 20, 0, 1, 5, 0),
    ('Hold their towel', 'You watch them scream. You feel incredible without getting wet.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 62. The Meditation App (drop: Wellness era, live from 2027-02-08)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Meditation App', 'Your meditation app says "Day 1 of 365". The voice is so calm it''s slightly sinister.', 'opportunity', 0, 0, 0, 0, 'Moon', true, '2027-02-08T00:00:00+00:00', 'Wellness era'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Meditation App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay for the year', '$70. You use it 9 times. Those 9 times were very calm.', 70, 0, 1, 4, 0),
    ('Free version only', 'Ten minutes a day, plus adverts for the full version. Still calmer.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 63. Running Club Speed (drop: Wellness era, live from 2027-02-08)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Running Club Speed', 'You joined a "social, all-levels" running club. Everyone is running at the speed of a motorbike.', 'challenge', 0, 0, 0, 0, 'Footprints', true, '2027-02-08T00:00:00+00:00', 'Wellness era'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Running Club Speed')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep up', 'You keep up for 600 metres, then see your ancestors. You''re fitter by the month''s end.', 0, 0, 1, 3, 0),
    ('Join the walking group', 'They are hilarious and also bring cake. The best mistake of your life.', 5, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 64. The Dentist Floss Question (drop: Wellness era, live from 2027-02-08)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Dentist Floss Question', 'The dentist asks how often you floss. You both know. You both know.', 'neutral', 0, 0, 0, 0, 'Smile', true, '2027-02-08T00:00:00+00:00', 'Wellness era'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Dentist Floss Question')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Tell the truth', '"Twice. This year." The dentist nods sadly. Somehow it''s therapeutic.', 0, 0, 1, 2, 0),
    ('Lie confidently', '"Every day." Your gums bleed in protest. The dentist writes something down.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 65. Sleep Tracker Data (drop: Wellness era, live from 2027-02-08)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Sleep Tracker Data', 'Your sleep tracker says you got "4 hours of poor-quality sleep" and recommends "rest".', 'neutral', 0, 0, 0, 0, 'Activity', true, '2027-02-08T00:00:00+00:00', 'Wellness era'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sleep Tracker Data')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to bed at 10', 'You lie awake thinking about going to bed at 10. Eventually it works. You feel human.', 0, 0, 1, 5, 0),
    ('Scroll at 1am again', 'The tracker gives you a red sad face. You screenshot it and post it. 12 likes.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 66. Sell Old Clothes Online (drop: Side hustle, live from 2027-02-15)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Sell Old Clothes Online', 'Your wardrobe is overflowing. An app says people will pay for your old stuff.', 'opportunity', 0, 0, 0, 0, 'Shirt', true, '2027-02-15T00:00:00+00:00', 'Side hustle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sell Old Clothes Online')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('List 20 items', 'You sell 14 things. The 15th buyer sends a 2,000-word message about a stain. Still, $210.', 0, 210, 1, 3, 0),
    ('Keep everything "just in case"', 'The case never comes. The wardrobe door now needs a shoulder.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 67. Weekend Market Stall (drop: Side hustle, live from 2027-02-15)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Weekend Market Stall', 'A friend says you should sell your homemade candles at the weekend market. The stall costs $50.', 'opportunity', 0, 0, 0, 0, 'Flame', true, '2027-02-15T00:00:00+00:00', 'Side hustle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Weekend Market Stall')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book the stall', 'Slow morning, then a rush. You sell out. A small business is born: about $90 a month.', 50, 0, 1, 4, 90),
    ('Stick to giving them as gifts', 'Your friends now own 11 of your candles each. They smell of love and slight panic.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 68. Rideshare Rating (drop: Side hustle, live from 2027-02-15)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Rideshare Rating', 'You drove for a rideshare app this weekend. A passenger gave you 3 stars for "music choice".', 'neutral', 0, 0, 0, 0, 'Car', true, '2027-02-15T00:00:00+00:00', 'Side hustle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Rideshare Rating')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Change the playlist', 'You switch to calm piano. Ratings rise to 4.9. You now hate calm piano.', 0, 0, 1, -1, 0),
    ('Stay true to your music', 'Two passengers ask for the playlist. One dances. Art always finds its audience.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 69. The Viral Recipe (drop: Side hustle, live from 2027-02-15)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Viral Recipe', 'You posted a 20-second recipe video. It has 400,000 views. Brands are emailing.', 'opportunity', 0, 0, 0, 0, 'Video', true, '2027-02-15T00:00:00+00:00', 'Side hustle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Viral Recipe')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do a paid post', '$300 to hold a spatula and smile. You smile so hard your face hurts.', 0, 300, 1, 3, 0),
    ('Post another recipe', 'It gets 41 views. The internet is a fickle god.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 70. Freelance Scope Creep (drop: Side hustle, live from 2027-02-15)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Freelance Scope Creep', 'A client paid you for "one quick logo". This is now revision 17. They want it to feel "more purple, but not purple".', 'challenge', 0, 0, 0, 0, 'Hammer', true, '2027-02-15T00:00:00+00:00', 'Side hustle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Freelance Scope Creep')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Charge for extra revisions', 'They say "of course!" immediately. You should have done this 16 revisions ago.', 0, 180, 1, 4, 0),
    ('Keep going for free', 'Revision 24: they pick revision 1. You stare at a wall for some time.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 71. Landlord Inspection (drop: Home admin, live from 2027-02-22)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Landlord Inspection', 'Your landlord is coming tomorrow for an "inspection". Your flat looks like a crime scene with candles.', 'challenge', 0, 0, 0, 0, 'ClipboardCheck', true, '2027-02-22T00:00:00+00:00', 'Home admin'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Landlord Inspection')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Clean all night', 'The landlord says "lovely" and leaves after 4 minutes. You cleaned behind the oven for 4 minutes.', 15, 0, 1, -3, 0),
    ('Hide everything in the wardrobe', 'He opens the wardrobe. Of course he does. He says nothing. He doesn''t need to.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 72. Washing Machine Flood (drop: Home admin, live from 2027-02-22)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Washing Machine Flood', 'The washing machine started walking across the kitchen during the spin cycle. Then it leaked.', 'emergency', 0, 0, 0, 0, 'Droplets', true, '2027-02-22T00:00:00+00:00', 'Home admin'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Washing Machine Flood')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call a repair person', '$130 to replace a part the size of a coin. The machine stays where it is now.', 130, 0, 1, -1, 0),
    ('Hand-wash for a while', 'You wash jeans in the bath like a Victorian. You develop forearms of steel.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 73. The Deposit Return (drop: Home admin, live from 2027-02-22)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Deposit Return', 'You moved out. The old landlord kept $300 of your deposit for "general wear". The wear was general.', 'challenge', 0, 0, 0, 0, 'Wallet', true, '2027-02-22T00:00:00+00:00', 'Home admin'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Deposit Return')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Dispute it with photos', 'You sent move-in photos. The deposit scheme sides with you. Full refund. Justice.', 0, 300, 1, 5, 0),
    ('Let it go', 'You let it go. You do not let it go. You think about it in the shower for a year.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 74. Energy Bill Shock (drop: Home admin, live from 2027-02-22)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Energy Bill Shock', 'Your energy bill arrived. It''s double last month''s. Your flatmate has been running a heater in the bathroom 24/7.', 'challenge', 0, 0, 0, 0, 'Zap', true, '2027-02-22T00:00:00+00:00', 'Home admin'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Energy Bill Shock')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Have the talk', 'Uncomfortable, but the heater goes. Your bill drops back. You both survive the conversation.', 0, 0, 1, 2, 30),
    ('Pay and say nothing', 'Your bathroom is warm. Your bank is not.', 0, 0, 2, -3, -30)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 75. The Flat Viewing (drop: Home admin, live from 2027-02-22)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Flat Viewing', 'The listing said "cosy, characterful, two-bed". In person: the second bedroom is a cupboard with a window.', 'neutral', 0, 0, 0, 0, 'Home', true, '2027-02-22T00:00:00+00:00', 'Home admin'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Flat Viewing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask about the cupboard', 'The agent says "it''s a study". You say "it''s a cupboard". The agent says "it''s a study". You leave.', 0, 0, 1, 1, 0),
    ('Make an offer anyway', 'You now live in a cosy, characterful cupboard. Rent is lower at least.', 0, 0, 2, -2, 40)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 76. Mum's Password (drop: Family tech support, live from 2027-03-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Mum''s Password', 'Mum calls. She forgot her email password. Again. The new one was "Password2".', 'neutral', 0, 0, 0, 0, 'Phone', true, '2027-03-01T00:00:00+00:00', 'Family tech support'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mum''s Password')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Set up a password manager', 'Forty minutes, three cups of tea, and now she''s safer than you. She tells everyone.', 0, 0, 1, 3, 0),
    ('Write it on a sticky note', 'She sticks it on the screen. Her neighbour now knows her email password.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 77. Dad's Forwarded Messages (drop: Family tech support, live from 2027-03-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Dad''s Forwarded Messages', 'Dad forwarded you "URGENT: share with 10 people or lose your WhatsApp". It''s his ninth one today.', 'neutral', 0, 0, 0, 0, 'MessageSquare', true, '2027-03-01T00:00:00+00:00', 'Family tech support'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dad''s Forwarded Messages')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Explain it''s fake', 'He says "better safe than sorry" and forwards it to you again.', 0, 0, 1, -2, 0),
    ('Send him a funny dog video', 'He forwards that to 40 people. You are now responsible for the family''s mood.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 78. The Family TV (drop: Family tech support, live from 2027-03-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'The Family TV', 'Your parents bought a new smart TV. The remote has 74 buttons. They have called you 6 times.', 'challenge', 0, 0, 0, 0, 'Video', true, '2027-03-01T00:00:00+00:00', 'Family tech support'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Family TV')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Drive over and set it up', 'Two hours, one tank of petrol, and you get fed like royalty. Fair trade.', 25, 0, 1, 5, 0),
    ('Talk them through it by phone', '"Press the home button." "Which one is home?" "The house." "There''s no house." Three hours.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 79. Grandpa Discovered Emoji (drop: Family tech support, live from 2027-03-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Grandpa Discovered Emoji', 'Grandpa learned emoji. He now ends every message with 🍆 because he thinks it''s a "nice purple vegetable".', 'neutral', 0, 0, 0, 0, 'Smile', true, '2027-03-01T00:00:00+00:00', 'Family tech support'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Grandpa Discovered Emoji')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Explain gently', 'There is a long silence on the phone. Then he laughs for 10 minutes. Best call of your year.', 0, 0, 1, 5, 0),
    ('Let him keep going', 'He sends it to the vicar. The family group chat explodes.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 80. Cousin Wants to "Pick Your Brain" (drop: Family tech support, live from 2027-03-01)
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, released_at, pack)
    SELECT 'Cousin Wants to "Pick Your Brain"', 'Your cousin wants to "pick your brain" about starting a business. It''s the third time. They never start the business.', 'neutral', 0, 0, 0, 0, 'HelpCircle', true, '2027-03-01T00:00:00+00:00', 'Family tech support'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Cousin Wants to "Pick Your Brain"')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Charge for a coffee', '"Brain-picking costs a flat white." They agree. You have the same chat. At least you got coffee.', 0, 6, 1, 2, 0),
    ('Pick their brain back', 'You ask about their budget. They change the subject. Peace achieved.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

COMMIT;

-- ===========================================================================
-- Life event review (same as migration 20261220000000_life_event_review.sql)
-- ===========================================================================
-- Life event review: fixes to wording, money that contradicted the text, events shown to
-- players they don't fit, duplicates and year-round events that belong to a season.
-- Safe to re-run. Also appended to seed_life_events.sql, so a fresh database gets it too.

-- ---------------------------------------------------------------------------
-- 1. Who an event fits. The weekly deck only deals an event to players it fits
--    (week_service._event_fits): job = has a main job or gig, rental = rents or
--    lives with a roommate, vehicle = owns a car or motorbike, student_loan = owes
--    a student loan, payday = only in a payday week.
-- ---------------------------------------------------------------------------
alter table public.life_events add column if not exists requires text;
alter table public.life_events drop constraint if exists life_events_requires_check;
alter table public.life_events add constraint life_events_requires_check
  check (requires is null or requires in ('job', 'rental', 'vehicle', 'student_loan', 'payday'));

update public.life_events set requires = 'job' where title in (
  '"Quick call?"', '"You''re the One With a Job"', 'Air Fryer Evangelist', 'Autocorrect Betrayal',
  'Camera On, Unexpectedly', 'Coffee Machine Down', 'Coworker Oversharing', 'End-of-Year Party',
  'Forgot to Mute', 'Free Pizza (Terms Apply)', 'Free Sample Festival', 'Free Snacks', 'Friday 4PM Meeting',
  'Headhunted', 'Jargon Overload', 'Keyboard Prank', 'Mid-Year Review', 'Office Plant Politics',
  'Open-Plan Microwave', 'Paid Twice', 'Performance Review', 'Pizza Party', 'Printer Jam', 'Project Phoenix',
  'Promotion, No Raise', 'Snarky Reply-All', 'Reply All Apocalypse', 'Reply Guy Manager', 'Reply-All Apocalypse',
  'Return to Office Mandate', 'Same Outfit', 'Secret Santa', 'Team-Building Weekend', 'The "Quick Sync"',
  'The "Voluntold" Committee', 'The 9 PM "Urgent" Email', 'The AI Wrote It', 'The Group Gift',
  'The Haunted Printer', 'The Office Fridge', 'The Office Jackpot Pool', 'The Retirement Email',
  'The Salary Negotiation', 'The Spoon Documentary', 'Train Strike', 'Work Bestie Is Leaving',
  'Wrong Group Chat', 'Zoom Cat Filter');
update public.life_events set requires = 'rental'
  where title in ('Rent Increase', 'Landlord Inspection', 'The Ceiling Stain', 'Energy Bill Shock', 'The Flat Viewing');
update public.life_events set requires = 'vehicle'
  where title in ('The Check Engine Light', 'Flat Tyre', 'The Parking Ticket', 'Gridlock');
update public.life_events set requires = 'student_loan' where title = 'The Student Loan Email';
update public.life_events set requires = 'payday'
  where title in ('Payday Treat Logic', 'Payday Fake-Out', 'Payday Group Dinner');

-- ---------------------------------------------------------------------------
-- 2. Year-round events that only make sense at one time of year.
-- ---------------------------------------------------------------------------
update public.life_events set season_start = '11-20', season_end = '12-02', season_label = 'Black Friday', season_emoji = '🛍️', pack = 'Black Friday'
  where title = 'Black Friday';
update public.life_events set season_start = '12-01', season_end = '12-24', season_label = 'Festive season', season_emoji = '🎄', pack = 'Festive season'
  where title = 'Secret Santa';
update public.life_events set season_start = '12-26', season_end = '01-31', season_label = 'New Year', season_emoji = '🎆', pack = 'New Year'
  where title = 'New Year, New Gym';

-- ---------------------------------------------------------------------------
-- 3. Near-duplicates: the same story told twice. The better-written one stays.
--    (Retired, not deleted: players' past answers still point at them.)
-- ---------------------------------------------------------------------------
update public.life_events set is_active = false where title in (
  'Bad Haircut',              -- same as "Just a Trim"
  'Splitting the Bill',       -- same as "Let's Just Split It"
  'Split the Bill Evenly?',   -- same as "Let's Just Split It"
  'WebMD Doom',               -- same as "3am Symptom Search"
  'Dentist Shame',            -- same as "The Dentist Floss Question"
  'The Fourteenth Revision',  -- same as "Freelance Scope Creep"
  'Gym Cancellation',         -- same as "The Subscription Vampire"
  'Therapy vs. Savings'       -- same as "The Therapy Waitlist"
);
-- Two different events had almost the same title.
update public.life_events set title = 'Snarky Reply-All' where title = 'Reply All Apocalypse';

-- ---------------------------------------------------------------------------
-- 4. Wording that didn't add up.
-- ---------------------------------------------------------------------------
update public.life_events set description = 'Three great dates, then silence.' where title = 'Ghosted';
update public.life_events set description = 'You sneezed and pulled a muscle in your back. You''re in your twenties. Your back is 75.' where title = '25 Going on 75';
update public.life_events set description = 'An email says you''ve won a $1,000 gift card. You never entered anything. It is April Fools'' week.' where title = 'Too Good to Be True';
update public.life_events set description = 'New year, new you. You''ve written eleven resolutions, and you''re eating cold pizza.' where title = 'Eleven Resolutions';
update public.life_events set description = 'Your neighbour borrowed your ladder nine months ago. You have needed it twice since.' where title = 'The Ladder';
update public.life_events set description = 'A neighbour asks if you could walk their two huskies a couple of evenings a week. They pay $15 a walk.' where title = 'Dog Walking Side Gig';
update public.life_events set description = 'Your landlord wants an extra $200 this month for "building improvements". The building looks the same.' where title = 'Rent Increase';
update public.life_events set description = 'You''re minding a friend''s cat. It is slowly pushing a full glass of water towards the edge of the table, looking at you.' where title = 'Cat vs. Glass';
update public.life_events set description = 'You''re dog-sitting for your parents and the dog ate a sock. A whole sock. He looks proud.' where title = 'The Vet Bill';

update public.life_event_choices c set outcome_description = v.outcome
from public.life_events e, (values
  ('Awkward Date', 'Endure', 'Two hours about their ex, and you pay half.'),
  ('Heatwave', 'Buy an air conditioner', 'Bliss. Then the power bill comes: about $25 more a month, for good.'),
  ('Coffee Machine Down', 'Café every day', 'Two weeks of excellent coffee and two weeks of $6 receipts. Then the machine is fixed.'),
  ('The Family TV', 'Drive over and set it up', 'Two hours, a $25 round trip, and you get fed like royalty. Fair trade.'),
  ('Rent Increase', 'Negotiate', 'You ask which improvements. He has no answer. The charge is quietly dropped.'),
  ('Mystery Charge', 'Dispute it', 'It was a fake charge. The bank refunds the $49.99 and sends you a new card. You feel like a detective.'),
  ('The Tipping Screen', 'Tap 25% and die inside', 'The barista says "have a great day!" with real warmth. You paid $1.25 for warmth.'),
  ('The "Buy Now Pay Later" Trap', 'Split it up!', 'Four easy payments of $50. They all arrive before the gadget stops being exciting.'),
  ('The Subscription Vampire', 'Keep ''em', 'You keep paying, $45 a month. One day you will go. Probably. Maybe.'),
  ('The Retirement Email', 'Sign up', 'Your employer matches every contribution, so your take-home barely moves and your pension quietly grows. Future you does a little dance.')
) as v(title, label, outcome)
where c.life_event_id = e.id and e.title = v.title and c.choice_label = v.label;

-- ---------------------------------------------------------------------------
-- 5. Money that contradicted the story.
-- ---------------------------------------------------------------------------
-- Disputing a charge the game never took paid you $50 out of thin air.
update public.life_event_choices c set cost = 0, benefit = 0
from public.life_events e where c.life_event_id = e.id and e.title = 'Mystery Charge' and c.choice_label = 'Dispute it';
-- A 25% tip on a bottle of water is $1.25, not $4.
update public.life_event_choices c set cost = 1.25
from public.life_events e where c.life_event_id = e.id and e.title = 'The Tipping Screen' and c.choice_label = 'Tap 25% and die inside';
-- Four payments of $50, but only the first was ever charged.
update public.life_event_choices c set cost = 200
from public.life_events e where c.life_event_id = e.id and e.title = 'The "Buy Now Pay Later" Trap' and c.choice_label = 'Split it up!';
-- "You keep paying" a monthly subscription: a monthly cost, not one payment.
update public.life_event_choices c set cost = 0, impact_income = -45
from public.life_events e where c.life_event_id = e.id and e.title = 'The Subscription Vampire' and c.choice_label = 'Keep ''em';
-- The sensible choice cost $60 a month forever, for a pension the game doesn't have.
update public.life_event_choices c set impact_income = 0
from public.life_events e where c.life_event_id = e.id and e.title = 'The Retirement Email' and c.choice_label = 'Sign up';

-- ===========================================================================
-- New life events (same as migration 20261221000000_new_life_events.sql)
-- ===========================================================================
-- =============================================================================
-- 228 new life events (written in scripts/events/new/*.txt; generated by
-- scripts/events/build_new_events.py). Live as soon as this runs.
-- Needs the "requires" column (migration 20261220000000_life_event_review.sql).
-- Safe to re-run: events are skipped by title.
-- =============================================================================

begin;

-- 1. Delulu Is the Solulu
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Delulu Is the Solulu', 'Your horoscope app says this is "your month for abundance". Your bank app disagrees.', 'neutral', 0, 0, 0, 0, 'Sparkles', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Delulu Is the Solulu')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Manifest harder', 'You write "I am a magnet for money" on a sticky note. A $2 coin falls out of your jacket. The universe heard you, a little.', 0, 0, 1, 3, 0),
    ('Make a budget instead', 'Less mystical, more maths. Abundance arrives at $40 a week.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 2. Situationship Status
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Situationship Status', 'Six months of "what are we?" They just called you "my friend" in an Instagram story.', 'challenge', 0, 0, 0, 0, 'Heart', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Situationship Status')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask for a label', 'They say they''re "not in a labels space right now". You are now in a no-them space. Healthy, eventually.', 0, 0, 1, -3, 0),
    ('Keep it vague', 'Another month of good mornings and no plans. Your group chat has stopped asking.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 3. Main Character Walk
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Main Character Walk', 'The sun is out, your playlist is perfect and you feel like the lead in a film nobody is watching.', 'opportunity', 0, 0, 0, 0, 'Headphones', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Main Character Walk')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the long way home', 'Forty minutes of slow-motion confidence. A stranger compliments your coat. Cinema.', 0, 0, 1, 6, 0),
    ('Stay in and scroll', 'You watch other people''s main-character walks. Supporting role energy.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 4. Girl Dinner
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Girl Dinner', 'Dinner tonight is three crackers, a pickle, half a cheese stick and "vibes".', 'neutral', 0, 0, 0, 0, 'Utensils', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Girl Dinner')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Commit to girl dinner', 'It is a charcuterie board of things that were about to expire. Iconic and slightly sad.', 0, 0, 1, 2, 0),
    ('Order a proper meal', '$24 of noodles. Your body says thank you in a language you''d forgotten.', 24, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 5. The Dupe
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Dupe', 'A creator found a $28 "dupe" of a $240 handbag. The comments say you can''t tell the difference.', 'opportunity', 0, 0, 0, 0, 'ShoppingBag', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Dupe')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the dupe', 'You can tell the difference. Nobody else can. You live in that gap now.', 28, 0, 1, 4, 0),
    ('Buy nothing', 'The cheapest bag is the one you don''t buy. A creator somewhere is crying.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 6. De-influenced
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'De-influenced', 'A creator spends ten minutes telling you NOT to buy things. You feel strangely seen.', 'opportunity', 0, 0, 0, 0, 'ThumbsDown', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'De-influenced')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Unfollow three shopping accounts', 'Your feed is quieter. Your cart is empty. Your soul is slightly richer.', 0, 0, 1, 4, 0),
    ('Buy what they de-influenced', 'They said it was overrated. You had to see. It was overrated.', 60, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 7. Stanley Cup Season
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Stanley Cup Season', 'Everyone at the gym has the same giant tumbler. It holds 1.2 litres and a personality.', 'neutral', 0, 0, 0, 0, 'Coffee', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Stanley Cup Season')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy one', 'You drink more water than ever. You also refill it like it''s a sport.', 45, 0, 1, 3, 0),
    ('Use your old bottle', 'It''s dented, has a festival sticker from 2019 and holds water just fine.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 8. Ring Light Rental
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Ring Light Rental', 'Your friend wants to borrow your ring light for "content". It''s the third time this month.', 'opportunity', 0, 0, 0, 0, 'Video', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Ring Light Rental')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Charge a small fee', '$15 and a shout-out in the caption. You''re basically a production company now.', 0, 15, 1, 2, 0),
    ('Lend it for free', 'It comes back with lip gloss on it. Friendship is maintained. The light is not.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 9. Wordle Streak Panic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Wordle Streak Panic', 'Your daily word game streak is at 211 days. It''s 11:56pm and you haven''t played.', 'neutral', 0, 0, 0, 0, 'Puzzle', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Wordle Streak Panic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Play it in four minutes', 'You get it in five guesses. Streak alive. You will tell people about this.', 0, 0, 1, 4, 0),
    ('Let it die', '211 days, gone. You consider writing a eulogy. You do write a eulogy.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 10. The Duolingo Owl
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Duolingo Owl', 'The language app owl has sent 14 notifications today. The last one just said "...".', 'neutral', 0, 0, 0, 0, 'Bird', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Duolingo Owl')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do a lesson', 'You learn how to say "the boy eats an apple". You will never need it. You feel cultured.', 0, 0, 1, 3, 0),
    ('Delete the app', 'The owl emails you instead. It''s very calm. That''s what scares you.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 11. Your Year in Review
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Your Year in Review', 'Your music app''s year in review says your top song was played 1,412 times. It''s a lullaby.', 'neutral', 0, 0, 0, 0, 'Music', true, null, '11-28', '12-10', 'Year in review', '🎧', 'Year in review'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Year in Review')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Post it proudly', 'Your friends call you "baby energy". Three of them admit the same song is in their top five.', 0, 0, 1, 5, 0),
    ('Hide it forever', 'You post a fake one with cooler songs. You get caught by a single screenshot.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 12. Hinge Prompt Crisis
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Hinge Prompt Crisis', 'Your dating profile asks: "A shower thought I recently had". You have never had a thought in the shower.', 'neutral', 0, 0, 0, 0, 'MessageCircle', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Hinge Prompt Crisis')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Write something honest', '"Is shampoo just soup for hair?" Four matches. One of them is a chef.', 0, 0, 1, 3, 0),
    ('Copy one off the internet', 'Three people message: "lol I''ve seen that one before". You delete the app for a day.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 13. AI Wrote Your Cover Letter
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'AI Wrote Your Cover Letter', 'You asked an AI to write your job application. It called you "a visionary synergist with a passion for excellence".', 'opportunity', 0, 0, 0, 0, 'Bot', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'AI Wrote Your Cover Letter')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send it as is', 'The recruiter replies "lol". You don''t know if that''s good.', 0, 0, 1, -2, 0),
    ('Rewrite it yourself', 'It sounds like you. You get an interview. You were the visionary all along.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 14. The Chatbot Therapist
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Chatbot Therapist', 'It''s 2am and you''re telling an AI about your feelings. It just said "that sounds really hard".', 'neutral', 0, 0, 0, 0, 'Bot', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Chatbot Therapist')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep talking', 'It''s surprisingly kind. You go to sleep feeling lighter and slightly worried about the future.', 0, 0, 1, 2, 0),
    ('Text a real friend', 'They''re awake too. Of course they are. You talk until the birds start.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 15. Screenshot Leak
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Screenshot Leak', 'You screenshotted a group chat to send to your friend. You sent it to the group chat.', 'emergency', 0, 0, 0, 0, 'Image', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Screenshot Leak')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Own it', '"Yes, I said that. And I stand by it." Two people agree. One leaves. The chat survives.', 0, 0, 1, -2, 0),
    ('Claim you were hacked', 'Nobody believes you. Your "hacker" uses your exact emoji style.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 16. The Unboxing
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Unboxing', 'You filmed yourself unboxing a parcel for "content". It was socks. Regular socks.', 'neutral', 0, 0, 0, 0, 'Package', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Unboxing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Post it anyway', '2,000 views. A sock brand comments "🔥". You are now a sock influencer.', 0, 0, 1, 3, 0),
    ('Delete it', 'The socks are lovely. The internet will never know.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 17. Comment Section War
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Comment Section War', 'A stranger on the internet says your favourite show "fell off after season two". You have typed four paragraphs.', 'challenge', 0, 0, 0, 0, 'MessageSquare', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Comment Section War')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send it', 'Forty replies, three insults, one block. You were right. It doesn''t matter.', 0, 0, 1, -4, 0),
    ('Close the app', 'You walk away. They are still wrong. You are at peace.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 18. Parasocial Breakup
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Parasocial Breakup', 'Your favourite creator just announced they''re "taking a break from the internet". You have never met them.', 'emergency', 0, 0, 0, 0, 'HeartCrack', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Parasocial Breakup')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Grieve openly', 'You tell your friends. They are worried, but mostly for you.', 0, 0, 1, -2, 0),
    ('Find a new creator', 'Within an hour you have a new favourite. Loyalty is dead. Content is forever.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 19. Your Phone Is Listening
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Phone Is Listening', 'You mentioned hiking boots once, out loud. Your feed is now 100% hiking boots.', 'neutral', 0, 0, 0, 0, 'Mic', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Phone Is Listening')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the boots', 'You hike once. The boots are great. The feed moves on to tents.', 110, 0, 1, 2, 0),
    ('Say "I love savings accounts" loudly', 'Your feed fills with high-interest savings ads. Your phone is now your financial adviser.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 20. Live Shopping Trap
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Live Shopping Trap', 'A live shopping stream says "only 3 left!" in a scary voice. You don''t even know what the item is.', 'challenge', 0, 0, 0, 0, 'ShoppingCart', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Live Shopping Trap')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy it', 'It''s a pillow that looks like bread. It arrives in six weeks. It is, honestly, a great pillow.', 35, 0, 1, -2, 0),
    ('Leave the stream', 'It''s still "only 3 left" three days later. It was never only 3.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 21. The Cheap Haul App
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Cheap Haul App', 'Your cart on a super-cheap shopping app has 47 items. The total is $63. Something is wrong.', 'challenge', 0, 0, 0, 0, 'Package', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Cheap Haul App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Check out', 'Half the clothes fit a doll. The phone case is great. The "gold" ring turns your finger green.', 63, 0, 1, 2, 0),
    ('Delete the cart', 'You save $63 and your finger stays its natural colour.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 22. Viral Recipe Fail
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Viral Recipe Fail', 'A viral recipe promises "the best pasta of your life in 5 minutes". It took 45 and set off the alarm.', 'neutral', 0, 0, 0, 0, 'ChefHat', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Viral Recipe Fail')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Post the fail', 'Your failure gets more likes than their success. You''ve found your niche.', 0, 0, 1, 4, 0),
    ('Order pizza and pretend', 'You plate the pizza nicely. Nobody needs to know.', 22, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 23. The Group Photo
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Group Photo', 'The group photo is great for everyone except you. You are mid-blink, mid-word, mid-sneeze.', 'neutral', 0, 0, 0, 0, 'Camera', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Group Photo')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask for a retake', 'Retake 14. Everyone hates you. Your face finally works.', 0, 0, 1, 2, 0),
    ('Let them post it', 'It becomes the group chat''s profile picture. Forever.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 24. Notification Avalanche
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Notification Avalanche', 'You turned your phone off for one hour. You have 312 notifications. Two are important.', 'neutral', 0, 0, 0, 0, 'Bell', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Notification Avalanche')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Read them all', 'Mostly a group chat deciding on a restaurant. They went without you.', 0, 0, 1, -3, 0),
    ('Clear all', 'You missed one important one. It wasn''t that important.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 25. The Algorithm Knows
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Algorithm Knows', 'Your video feed has served you 30 videos about people quitting their jobs to live in a van.', 'neutral', 0, 0, 0, 0, 'Brain', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Algorithm Knows')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Look at vans', 'A van costs $40,000. You close the tab. The feed respects your decision.', 0, 0, 1, 1, 0),
    ('Tell the app "not interested"', 'It now shows you people quitting their jobs to live on boats. Progress.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 26. Pickleball Invite
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Pickleball Invite', 'Your friends have discovered pickleball. They talk about it like a religion.', 'opportunity', 0, 0, 0, 0, 'Trophy', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Pickleball Invite')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join them', '$30 for a paddle. You lose 11-0 to a 70-year-old named Gloria. You''re hooked.', 30, 0, 1, 6, 0),
    ('Stay a non-believer', 'They pity you. Gloria would too.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 27. Run Club Dating Scene
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Run Club Dating Scene', 'Everyone says run clubs are the new dating apps. You can barely run to the bus.', 'opportunity', 0, 0, 0, 0, 'Activity', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Run Club Dating Scene')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join anyway', 'New trainers, $40. You run 3k and get a number. It''s for a physio.', 40, 0, 1, 5, 0),
    ('Stick to the apps', 'You swipe on someone in a run club T-shirt. They''re probably at run club.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 28. Matcha Era
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Matcha Era', 'Your café now has a $7 iced matcha with oat milk and "vanilla cold foam". Everyone is holding one.', 'neutral', 0, 0, 0, 0, 'Coffee', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Matcha Era')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Order one', 'It tastes like grass and money. You understand the hype, sort of.', 7, 0, 1, 3, 0),
    ('Stay loyal to coffee', 'You and your $2.50 filter coffee are the last of a dying breed.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 29. The Viral Dubai Chocolate
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Viral Dubai Chocolate', 'The shop has one bar left of the viral pistachio chocolate. It''s $18. For one bar.', 'neutral', 0, 0, 0, 0, 'Gift', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Viral Dubai Chocolate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy it', 'It crunches. It''s incredible. You share it with no one.', 18, 0, 1, 5, 0),
    ('Make a version at home', 'It looks like a crime scene. It tastes about 70% as good. That''s a win.', 9, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 30. Collectable Toy Hunt
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Collectable Toy Hunt', 'Everyone wants the little blind-box monster toy. You don''t know why. You need one anyway.', 'challenge', 0, 0, 0, 0, 'Box', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Collectable Toy Hunt')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy three blind boxes', 'You get the same one three times. You are now a trader on a forum.', 66, 0, 1, 3, 0),
    ('Admire it from afar', 'It''s ugly-cute. You''ll live without it. Probably.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 31. Sleepmaxxing
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Sleepmaxxing', 'The internet says you need mouth tape, a magnesium drink and a weighted blanket to sleep properly.', 'neutral', 0, 0, 0, 0, 'Moon', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sleepmaxxing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the starter kit', 'You sleep 8 hours. It might be the kit. It might be the fact that you went to bed at 10.', 85, 0, 1, 3, 0),
    ('Just go to bed earlier', 'Free and effective. The algorithm is furious.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 32. Protein Everything
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Protein Everything', 'The supermarket now sells protein crisps, protein water and protein ice cream. You just wanted bread.', 'neutral', 0, 0, 0, 0, 'Dumbbell', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Protein Everything')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join the protein era', '$20 of "high protein" snacks. You feel strong. You are not stronger.', 20, 0, 1, 2, 0),
    ('Buy the bread', 'Simple bread. No promises. A good sandwich.', 3, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 33. 75 Hard, Day 4
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT '75 Hard, Day 4', 'You started a 75-day fitness challenge. Two workouts a day, a gallon of water, no treats. It''s day 4.', 'challenge', 0, 0, 0, 0, 'Flame', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '75 Hard, Day 4')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep going', 'Day 9: you drink water in your sleep. Day 12: you are a different, damper person.', 0, 0, 1, -2, 0),
    ('Rebrand it as "75 Soft"', 'One walk a day, plenty of water, treats allowed. You finish all 75. Champion.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 34. Silent Walking Trend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Silent Walking Trend', 'The internet discovered walking without headphones. They''re calling it "silent walking".', 'opportunity', 0, 0, 0, 0, 'Footprints', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Silent Walking Trend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Try it', 'You hear birds. You have three thoughts. One of them is good.', 0, 0, 1, 5, 0),
    ('Walk with a podcast', 'You learn about a 1970s scandal. You also step in something.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 35. The Sunday Reset
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Sunday Reset', 'The internet''s "Sunday reset" means cleaning, meal prep, a face mask and journalling. It''s 6pm.', 'opportunity', 0, 0, 0, 0, 'Sparkles', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Sunday Reset')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do a mini reset', 'Clean sheets, a $15 food shop for the week and an early night. Monday doesn''t know what hit it.', 15, 0, 1, 5, 0),
    ('Watch reset videos instead', 'You watch other people reset for two hours. Your flat remains unreset.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 36. Dopamine Decor
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Dopamine Decor', 'Every flat online is suddenly bright pink and green with wavy mirrors. Yours is beige.', 'neutral', 0, 0, 0, 0, 'Palette', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dopamine Decor')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy one wavy mirror', 'One mirror. Your whole flat now has a personality. It''s slightly unhinged.', 75, 0, 1, 4, 0),
    ('Stay beige', 'Beige is timeless. Beige is calm. Beige is fine.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 37. Plant Shop Spiral
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Plant Shop Spiral', 'You went in for a $5 succulent. You came out holding a $65 "rare" plant called a "variegated monstera".', 'neutral', 0, 0, 0, 0, 'Leaf', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Plant Shop Spiral')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep it alive at all costs', '$20 of plant food and a humidity meter. It grows one leaf. You throw a party.', 20, 0, 1, 4, 0),
    ('Return it', 'The shop says no returns on "living art". You now own living art.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 38. The Influencer Restaurant
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Influencer Restaurant', 'The restaurant every creator posts about serves "deconstructed" pizza. It''s $32 and comes in a jar.', 'challenge', 0, 0, 0, 0, 'Utensils', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Influencer Restaurant')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go for the content', 'The jar is beautiful. The pizza is in a jar. You get one great photo and buy chips on the way home.', 32, 0, 1, 3, 0),
    ('Go to the normal pizza place', 'The pizza is round. It comes on a plate. It is perfect.', 14, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 39. Thrift Flip
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Thrift Flip', 'You found a $6 jacket at a charity shop. A video says you can "flip" it to look like designer streetwear.', 'opportunity', 0, 0, 0, 0, 'Scissors', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Thrift Flip')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Flip it', 'You add patches and sell it online for $45. You''re a fashion house now. A tiny one.', 6, 45, 1, 4, 0),
    ('Just wear it', 'It''s a great jacket. You get three compliments in one day.', 6, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 40. Aesthetic Desk Setup
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Aesthetic Desk Setup', 'Your feed is full of perfect desks: LED strips, a tiny plant and a $90 keyboard that sounds like rain.', 'neutral', 0, 0, 0, 0, 'Monitor', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Aesthetic Desk Setup')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the keyboard', 'Every email now sounds like ASMR. You type for fun. You''ve never been so productive at nothing.', 90, 0, 1, 4, 0),
    ('Clean your desk instead', 'You find three mugs, a lost earring and your sense of calm.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 41. Quiet Quitting Accusation
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Quiet Quitting Accusation', 'Your manager says your "energy has changed". You''ve just been doing exactly your job, no more.', 'challenge', 0, 0, 0, 0, 'Briefcase', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Quiet Quitting Accusation')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep doing exactly your job', 'You leave at 5pm on the dot. The building does not collapse. Your evenings are yours again.', 0, 0, 1, 3, 0),
    ('Volunteer for a new project', 'The project is "Rethinking Rethinking". You have three new meetings a week about it.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 42. The Mouse Jiggler
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Mouse Jiggler', 'IT announced they can now see when your laptop "goes idle". Your colleague bought a gadget that wiggles the mouse.', 'emergency', 0, 0, 0, 0, 'Mouse', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Mouse Jiggler')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy one too', 'It works until IT sends a memo titled "About Those Little Gadgets". Your name is not in it. Yet.', 12, 0, 1, -3, 0),
    ('Just do your work', 'Shockingly, this also keeps your laptop awake.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 43. Hot Desk Hunger Games
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Hot Desk Hunger Games', 'The office went "hot desk". There are 40 people and 26 desks. It''s 9:04am.', 'challenge', 0, 0, 0, 0, 'Monitor', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Hot Desk Hunger Games')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Arrive at 7:30 tomorrow', 'You get the window desk. You also see the cleaner''s private dance routine. Worth it, almost.', 0, 0, 1, -3, 0),
    ('Work from the kitchen', 'You sit next to the snack drawer all day. Productivity: low. Morale: high.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 44. The All-Hands Pizza
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The All-Hands Pizza', 'The CEO''s all-hands meeting has the slide "We''re a family". The next slide is "Restructuring".', 'neutral', 0, 0, 0, 0, 'Users', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The All-Hands Pizza')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask a brave question', 'You ask "what does restructuring mean for us?" The room goes silent. Three colleagues buy you coffee after.', 0, 0, 1, 3, 0),
    ('Eat the free pizza quietly', 'The pizza is cold. The vibes are colder. Family dinner, corporate style.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 45. AI Is Coming for Your Job
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'AI Is Coming for Your Job', 'Your company bought an AI tool. Your manager says it''ll "help you", while looking at you a bit too long.', 'challenge', 0, 0, 0, 0, 'Bot', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'AI Is Coming for Your Job')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Learn the tool properly', 'You become the office expert. You get a small bump: $25 more a month, and everyone asks you how to use it.', 0, 0, 1, 4, 25),
    ('Ignore it and hope', 'The AI now writes the reports you used to write. You''re in a meeting about "role evolution".', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 46. Corporate Wellness Week
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Corporate Wellness Week', 'HR''s wellness week includes a "mindful breathing" email and a 30-minute yoga session at your desk. Deadlines are unchanged.', 'neutral', 0, 0, 0, 0, 'HeartPulse', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Corporate Wellness Week')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join the desk yoga', 'You do one downward dog between two calls. It helps more than you''ll admit.', 0, 0, 1, 3, 0),
    ('Reply "I''m too busy to be well"', 'HR forwards your reply to your manager with the subject line "Concerning".', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 47. LinkedIn Thought Leader
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'LinkedIn Thought Leader', 'Your colleague posted on LinkedIn: "My toddler spilled juice today. Here''s what it taught me about B2B sales."', 'neutral', 0, 0, 0, 0, 'Briefcase', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'LinkedIn Thought Leader')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Like it, ironically', 'It goes viral. Your like is on it forever. Your name is now associated with juice.', 0, 0, 1, 2, 0),
    ('Write your own post', '"Here''s what my sandwich taught me about leadership." Four likes. Two are bots.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 48. The Unpaid Trial Task
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Unpaid Trial Task', 'A company asks you to complete a "small trial task" for an interview. It''s basically their whole marketing plan.', 'challenge', 0, 0, 0, 0, 'ClipboardList', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Unpaid Trial Task')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do it anyway', '14 hours of work. They "go another direction". Six weeks later your plan is on their website.', 0, 0, 1, -5, 0),
    ('Ask to be paid for it', 'They stop replying. You keep your 14 hours. Your plan stays yours.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 49. Bring Your Dog to Work Day
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Bring Your Dog to Work Day', 'It''s "bring your dog to work" day. You have no dog. Everyone else''s dog is in the meeting room.', 'neutral', 0, 0, 0, 0, 'Dog', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Bring Your Dog to Work Day')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Borrow a neighbour''s dog', 'The dog sleeps on your feet for six hours. It''s the best working day of your life.', 0, 0, 1, 6, 0),
    ('Work from home', 'You see the dog photos in the group chat. There''s one with a dog in a tie.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 50. The Camera-Off Meeting
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Camera-Off Meeting', 'Twelve people on a call, all cameras off. Someone has been talking for 40 minutes. Nobody knows who.', 'neutral', 0, 0, 0, 0, 'VideoOff', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Camera-Off Meeting')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Speak up', '"Sorry, who is this?" It''s the CEO. They laugh. The meeting ends early. Hero.', 0, 0, 1, 2, 0),
    ('Do your laundry', 'Two loads done. You say "great point" at the end. Everyone agrees with you.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 51. Promotion by Email
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Promotion by Email', 'You get an email: "Congratulations on your new role!" Nobody told you about a new role.', 'opportunity', 0, 0, 0, 0, 'Mail', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Promotion by Email')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Reply asking about pay', 'It was real. HR "forgot". You get the role and $80 more a month. You always read your emails now.', 0, 0, 1, 2, 80),
    ('Assume it''s spam', 'You delete it. Your colleague gets the role a week later. Read your emails.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 52. Fire Drill at 9am
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Fire Drill at 9am', 'The fire alarm goes off. It''s a drill. It''s raining. You''re in socks.', 'neutral', 0, 0, 0, 0, 'Siren', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Fire Drill at 9am')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Grab your shoes and coat', 'You stand in the car park for 25 minutes with a fire warden who loves his job.', 0, 0, 1, 1, 0),
    ('Stand outside in socks', 'Wet socks for the rest of the day. You become a cautionary tale.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 53. Teams Status Watcher
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Teams Status Watcher', 'Your manager asked why your status went "away" for 11 minutes yesterday. You were in the toilet.', 'challenge', 0, 0, 0, 0, 'Circle', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Teams Status Watcher')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Tell the truth', '"I was in the toilet." There''s a long pause. They never ask again.', 0, 0, 1, 2, 0),
    ('Leave a video playing', 'Your laptop stays green forever. You start feeling watched by your own screen.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 54. The Leaving Speech
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Leaving Speech', 'Your favourite colleague is leaving. They asked you to give a speech at the leaving drinks. Tomorrow.', 'neutral', 0, 0, 0, 0, 'Mic', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Leaving Speech')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Write a heartfelt speech', 'Two people cry. One of them is your manager. You''ve found your calling.', 0, 0, 1, 5, 0),
    ('Wing it', 'You tell a story that wasn''t for this audience. The leaving drinks become legendary for the wrong reasons.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 55. The Office Birthday Cake
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Office Birthday Cake', 'There is cake in the kitchen for someone''s birthday. You don''t know whose. You''ve never met them.', 'neutral', 0, 0, 0, 0, 'Cake', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Office Birthday Cake')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take a slice and sign the card', '"Happy birthday, legend!" You have no idea who they are. The cake is good.', 0, 0, 1, 3, 0),
    ('Leave it alone', 'By 3pm the cake is gone. Someone says "it was so moist". You''ll never know.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 56. Expense Report Hell
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Expense Report Hell', 'You need to file 23 receipts from a work trip. Six are lost. One is a napkin.', 'challenge', 0, 0, 0, 0, 'Receipt', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Expense Report Hell')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('File them properly', 'Two evenings of scanning, and $120 comes back. The napkin is rejected.', 0, 120, 1, -3, 0),
    ('Leave it till next quarter', 'The deadline passes. Your money is now a fun fact for the finance team.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 57. Coffee Chat With the CEO
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Coffee Chat With the CEO', 'You were picked at random for "coffee with the CEO". There are three of you and one CEO.', 'opportunity', 0, 0, 0, 0, 'Coffee', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Coffee Chat With the CEO')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pitch your idea', 'They love it. They say "let''s explore it". A month later it''s real, and you get $40 a month more.', 0, 0, 1, 5, 40),
    ('Nod and drink your coffee', 'The CEO talks about their marathon training for 40 minutes. The coffee is good.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 58. Return to Office Sandwich
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Return to Office Sandwich', 'The office has a new $11 "artisan" sandwich. Your sandwich from home is a slice of cheese and a promise.', 'neutral', 0, 0, 0, 0, 'Sandwich', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Return to Office Sandwich')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the artisan sandwich', 'It has seventeen ingredients, eight of them microgreens. Delicious, though.', 11, 0, 1, 3, 0),
    ('Eat your sad sandwich', 'It''s fine. It''s always fine. One day, you''ll pack a better lunch.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 59. The Bad Calendar Invite
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Bad Calendar Invite', 'You sent a 7am meeting invite to the whole department by mistake. 40 people have accepted.', 'emergency', 0, 0, 0, 0, 'Calendar', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Bad Calendar Invite')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Cancel with an apology', '"Sorry all! Wrong time zone." 22 people reply "no worries". Three reply "this is the second time".', 0, 0, 1, -2, 0),
    ('Host the meeting', 'You make it a 7am "breakfast catch-up". People bring pastries. It''s weirdly lovely.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 60. Imposter Syndrome Monday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Imposter Syndrome Monday', 'You''re in a meeting with people who use "leverage" as a verb. You''re sure everyone can tell you don''t belong.', 'challenge', 0, 0, 0, 0, 'Brain', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Imposter Syndrome Monday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Speak up anyway', 'You make one good point. Someone says "great insight". You were never an imposter.', 0, 0, 1, 4, 0),
    ('Stay quiet for a year', 'You realise 80% of the room also felt like imposters. You all wasted a year.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 61. Overemployed
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Overemployed', 'A colleague confesses they secretly work two full-time remote jobs at once. They want you to try it.', 'challenge', 0, 0, 0, 0, 'Laptop', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Overemployed')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get a second job', 'Two laptops, two managers, two stand-ups at 9:30. You make $150 more a month and sleep in fragments.', 0, 0, 1, -8, 150),
    ('Stick with one job', 'You have one manager. One is plenty.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 62. The Work Trip
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Work Trip', 'Your company is sending you to a conference in another city. Flights and hotel paid. Lanyards included.', 'opportunity', 0, 0, 0, 0, 'Plane', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Work Trip')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go and network', 'You collect 40 business cards and one real friend. The hotel breakfast was incredible.', 0, 0, 1, 6, 0),
    ('Skip it, too busy', 'Your colleague goes, meets the CEO in the lift and gets your next promotion.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 63. The Ergonomic Chair
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Ergonomic Chair', 'Your back hurts from working at the kitchen table. A proper chair costs $250. Your company might pay for it.', 'neutral', 0, 0, 0, 0, 'Armchair', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ergonomic Chair')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask your manager', 'They say yes immediately. You learn that asking is free and wildly underrated.', 0, 0, 1, 4, 0),
    ('Buy a cushion', 'The cushion helps for two days. Then it becomes a fancy pancake.', 15, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 64. Pay Transparency
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Pay Transparency', 'Your new colleague, in the same role, accidentally mentions their salary. It''s a lot more than yours.', 'challenge', 0, 0, 0, 0, 'Scale', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Pay Transparency')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask for a raise', 'You bring the numbers. Your manager says "let me see". Two weeks later, $100 more a month.', 0, 0, 1, 3, 100),
    ('Stay angry in silence', 'You glare at the printer for two weeks. The printer doesn''t get you a raise.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 65. Team Lunch Order
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Team Lunch Order', 'You''re in charge of the team lunch order. There are 12 people and 14 dietary requirements.', 'neutral', 0, 0, 0, 0, 'Pizza', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Team Lunch Order')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Order a bit of everything', 'Someone still gets the wrong thing. It''s always the same person. It''s always Brian.', 0, 0, 1, -2, 0),
    ('Let everyone order themselves', 'Chaos, but nobody blames you. Delegation is a superpower.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 66. Burnout Warning
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Burnout Warning', 'You cried in the work toilet at 2pm on a Tuesday. You''re not sure why. You''re not sure about anything.', 'emergency', 0, 0, 0, 0, 'BatteryLow', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Burnout Warning')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take a day off', 'You sleep 11 hours and walk in the park. Work survives. You might, too.', 0, 0, 1, 8, 0),
    ('Push through', 'You finish the task. You also cry on the bus. It''s adding up.', 0, 0, 2, -8, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 67. The Secret Salary Spreadsheet
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Secret Salary Spreadsheet', 'Someone started an anonymous spreadsheet where employees share their salaries. It''s going round the office.', 'neutral', 0, 0, 0, 0, 'Sheet', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Secret Salary Spreadsheet')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Add yours', 'You discover you''re paid fairly. You also discover what the manager earns. Food for thought.', 0, 0, 1, 3, 0),
    ('Read it but don''t add', 'You read it 40 times. You feel informed and slightly guilty.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 68. The Holiday Rota
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Holiday Rota', 'Everyone wants the same two weeks off. Your manager says "sort it out between you".', 'challenge', 0, 0, 0, 0, 'Calendar', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Holiday Rota')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the less popular week', 'You go when it''s cheaper. You come back to a team that owes you.', 0, 0, 1, 2, 0),
    ('Fight for the good week', 'You win. Three colleagues stop sharing their snacks with you.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 69. Sandwich Thief
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Sandwich Thief', 'Someone ate your lunch from the office fridge. Your name was on it. In capital letters.', 'emergency', 0, 0, 0, 0, 'AlertTriangle', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sandwich Thief')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Leave a passive-aggressive note', '"TO WHOEVER ATE MY SANDWICH: I HOPE IT WAS WORTH IT." It''s a meme by lunchtime.', 0, 0, 1, 2, 0),
    ('Buy another lunch and sulk', '$12 and a lingering suspicion of everyone in Accounts.', 12, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 70. Work Anniversary Post
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Work Anniversary Post', 'Your work app reminds everyone that it''s your two-year anniversary. 40 people say "congrats!". You got nothing else.', 'neutral', 0, 0, 0, 0, 'Award', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Work Anniversary Post')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask what two years means', 'HR "has a look". A small loyalty raise: $30 more a month. Squeaky wheels.', 0, 0, 1, 2, 30),
    ('Accept the emojis', 'Forty party poppers. You can''t spend them, but they''re nice.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 71. The Long Commute
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Long Commute', 'Your commute is 75 minutes each way. You''ve listened to every true crime podcast in existence.', 'challenge', 0, 0, 0, 0, 'Bus', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Long Commute')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Learn a language on the way', 'Six months later, you can order coffee in Italian. You have never been to Italy.', 0, 0, 1, 4, 0),
    ('Doomscroll the whole way', 'You know every celebrity scandal. You''ve forgotten your own name.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 72. The Desk Plant Gift
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Desk Plant Gift', 'Your new manager gave everyone a desk plant "to boost morale". Yours is already brown.', 'neutral', 0, 0, 0, 0, 'Leaf', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Desk Plant Gift')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Nurse it back to health', '$5 of plant food. It thrives. Your manager calls you "nurturing" in your review.', 5, 0, 1, 3, 0),
    ('Swap it with a colleague''s', 'Your plant is green now. Their plant is brown. You''ll take this to the grave.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 73. The Interview Outfit
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Interview Outfit', 'You have a job interview tomorrow. Your only blazer has a mystery stain from 2022.', 'challenge', 0, 0, 0, 0, 'Shirt', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Interview Outfit')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a new outfit', '$80 and you look like someone who has their life together. You almost believe it.', 80, 0, 1, 4, 0),
    ('Hide the stain with a scarf', 'You wear a scarf in July. Nobody asks. Everybody wonders.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 74. The Recruiter's Message
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Recruiter''s Message', 'A recruiter messages: "I came across your profile and think you''d be perfect for a role." It''s a job you did five years ago.', 'opportunity', 0, 0, 0, 0, 'Mail', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Recruiter''s Message')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Reply anyway', 'You end up on a 20-minute call where they say "synergy" seven times. No job, but a great story.', 0, 0, 1, 1, 0),
    ('Ignore it', 'They send it three more times. They are very sure about you.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 75. Ghosted by an Employer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Ghosted by an Employer', 'You had three interviews with a company. They said "we''ll be in touch". That was five weeks ago.', 'challenge', 0, 0, 0, 0, 'Ghost', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Ghosted by an Employer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send a polite follow-up', 'They reply: "the role was filled internally". At least you know.', 0, 0, 1, 2, 0),
    ('Refresh your inbox forever', 'You check 30 times a day. The only email is a newsletter you never subscribed to.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 76. The Landlord's Group Chat
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Landlord''s Group Chat', 'Your landlord added all tenants to a WhatsApp group called "Happy Home Family 🏡". The first message is about bins.', 'neutral', 0, 0, 0, 0, 'Home', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Landlord''s Group Chat')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Mute it forever', 'You miss 400 messages about bins. You also miss the one about the water being off. Shower surprise.', 0, 0, 1, 3, 0),
    ('Become the group''s voice of reason', 'You are now the unpaid building manager. Neighbours knock on your door about parcels.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 77. Mould Season
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Mould Season', 'There''s black mould in the bathroom corner. Your landlord calls it "a bit of character".', 'emergency', 0, 0, 0, 0, 'Droplets', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mould Season')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Report it properly, with photos', 'Three emails, one inspection and they fix it. Your lungs send a thank-you note.', 0, 0, 1, 3, 0),
    ('Spray it yourself', '$15 of spray. It vanishes. It returns in two weeks with friends.', 15, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 78. The Rental Bidding War
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Rental Bidding War', 'The flat you love has 30 applicants. The agent hints that "offering a bit over the asking rent helps".', 'challenge', 0, 0, 0, 0, 'Key', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Rental Bidding War')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Offer $50 a month over', 'You get it. Lovely flat, $50 more a month, forever. The agent winks. You hate the wink.', 0, 0, 1, 4, -50),
    ('Walk away on principle', 'Someone else gets it. You stay where you are. The principle keeps you warm, sort of.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 79. Your Flatmate's Partner Moved In
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Flatmate''s Partner Moved In', 'Your flatmate''s partner has slept over for 23 nights in a row. They now have a toothbrush and opinions about the thermostat.', 'challenge', 0, 0, 0, 0, 'Users', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Flatmate''s Partner Moved In')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Have the "rent" talk', 'Awkward for ten minutes. Then they chip in $60 a month for bills. Everyone''s happier.', 0, 0, 1, 2, 60),
    ('Say nothing', 'They''ve started rearranging the kitchen. You live with a stranger who loves spice racks.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 80. The Broken Boiler
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Broken Boiler', 'No hot water. The landlord says the plumber can come "in the next ten working days".', 'emergency', 0, 0, 0, 0, 'Flame', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Broken Boiler')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Shower at the gym', 'Ten days of gym showers. You finally use your gym membership. Silver linings.', 0, 0, 1, -2, 0),
    ('Pay a plumber yourself', '$140, fixed in an hour. The landlord says "you should have waited". You did not want to wait.', 140, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 81. The Noise Complaint
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Noise Complaint', 'Your downstairs neighbour left a note: "Please stop walking so loudly." You weigh 60kg and wear socks.', 'challenge', 0, 0, 0, 0, 'Volume2', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Noise Complaint')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a rug and turn it down', '$70 rug. The neighbour sends a smiley face note. Peace in the building.', 70, 0, 1, 2, 0),
    ('Keep the music going', 'You develop the calves of a ballet dancer and the anxiety of a burglar.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 82. Moving Boxes Everywhere
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Moving Boxes Everywhere', 'You moved in three months ago. There are still four boxes in the hallway, labelled "MISC".', 'neutral', 0, 0, 0, 0, 'Box', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Moving Boxes Everywhere')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Unpack them tonight', 'You find a charger, a single sock and the good scissors. Home, at last.', 0, 0, 1, 5, 0),
    ('Use them as a side table', 'They are furniture now. You put a candle on top. It''s a look.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 83. The Inventory Check
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Inventory Check', 'Your move-in inventory says "carpet: excellent condition". The carpet has a stain shaped like Australia.', 'challenge', 0, 0, 0, 0, 'ClipboardCheck', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Inventory Check')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Photograph everything now', 'Forty photos, all dated. When you move out, you''ll be ready. You are the detective now.', 0, 0, 1, 4, 0),
    ('Hope nobody notices', 'Someone will notice. Probably on the day you want your deposit back.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 84. The Spare Room Lodger
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Spare Room Lodger', 'Your friend needs a place for three months. Your sofa folds out. They offer $200 a month.', 'opportunity', 0, 0, 0, 0, 'BedDouble', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Spare Room Lodger')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say yes', '$600 for the three months, and you never cook alone. You also never shower first. A fair trade.', 0, 600, 1, -2, 0),
    ('Keep your space', 'Your flat stays quiet. Your friend finds another sofa and sends you memes about it.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 85. Bills Included?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Bills Included?', 'The listing said "bills included". The landlord now says Wi-Fi "doesn''t count as a bill".', 'neutral', 0, 0, 0, 0, 'Receipt', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Bills Included?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Argue with the contract', 'You quote clause 4b. The landlord pays for the Wi-Fi. You feel like a lawyer.', 0, 0, 1, 3, 0),
    ('Pay for your own', 'Another $30 a month. The Wi-Fi is fast. Your resentment is faster.', 0, 0, 2, -2, -30)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 86. The Petrol Price Jump
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Petrol Price Jump', 'Petrol went up again overnight. Filling the tank now costs as much as a nice dinner.', 'challenge', 0, 0, 0, 0, 'Fuel', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Petrol Price Jump')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fill up anyway', '$70. You drive very gently for the next week, like you''re carrying eggs.', 70, 0, 1, -2, 0),
    ('Drive less, walk more', 'You walk to the shops. You discover a bakery, a park and your own legs.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 87. Car Wash Guilt
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Car Wash Guilt', 'Someone wrote "WASH ME" in the dust on your car. Then someone else added a smiley face.', 'neutral', 0, 0, 0, 0, 'Car', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Car Wash Guilt')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get it washed', '$15 and your car looks new. You drive slower to show it off.', 15, 0, 1, 3, 0),
    ('Leave it as public art', 'By Friday it says "WASH ME PLEASE 🙏". The neighbourhood is invested.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 88. The Speed Camera
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Speed Camera', 'You got a letter. A speed camera caught you doing 58 in a 50 zone. The photo is not flattering.', 'emergency', 0, 0, 0, 0, 'Camera', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Speed Camera')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay the fine', '$90. You drive like a grandparent for a month. Your passengers are bored.', 90, 0, 1, -2, 0),
    ('Take the driving course instead', '$60 and a Saturday morning with eleven other people who also "weren''t going that fast".', 60, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 89. Parallel Parking Audience
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Parallel Parking Audience', 'There is one parking space on a busy street. Four people outside a café are watching you.', 'neutral', 0, 0, 0, 0, 'Car', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Parallel Parking Audience')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go for it', 'One smooth move. The café crowd claps. You''ve never felt so alive.', 0, 0, 1, 4, 0),
    ('Drive round the block', 'You park 15 minutes away. Nobody saw. Nobody will ever know.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 90. The Car Service
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Car Service', 'Your car is due its service. The garage quote has a line that just says "misc fluids: $85".', 'challenge', 0, 0, 0, 0, 'Wrench', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Car Service')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do the full service', '$210. The car purrs. The mechanic says it''ll "run forever now". He says that to everyone.', 210, 0, 1, 3, 0),
    ('Skip it this year', 'The car makes a new sound. You turn up the music. You''re becoming that person.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 91. Toll Road Shortcut
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Toll Road Shortcut', 'The toll road saves 25 minutes. It costs $6. You''re already late.', 'neutral', 0, 0, 0, 0, 'Route', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Toll Road Shortcut')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the toll', 'You arrive on time and smug. Best $6 of the week.', 6, 0, 1, 3, 0),
    ('Take the long way', 'You arrive late and broke in spirit, but not in money.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 92. The Car Freshener Crisis
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Car Freshener Crisis', 'You hung a "New Car Smell" air freshener. Your car now smells like a chemical factory having a party.', 'neutral', 0, 0, 0, 0, 'Wind', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Car Freshener Crisis')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Open all the windows', 'You drive with the windows down in the rain. Damp but breathing.', 0, 0, 1, 1, 0),
    ('Embrace the smell', 'Your passengers ask if you''re "okay". You get used to it. That''s the scary part.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 93. Payday Flex
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Payday Flex', 'It''s payday. Your group chat is already planning a "small" night out that has a dress code.', 'challenge', 0, 0, 0, 0, 'Wallet', true, 'payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Flex')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go out and enjoy it', '$85, one great night and a photo you''ll use as your profile picture for a year.', 85, 0, 1, 6, 0),
    ('Pay your bills first', 'Bills paid, savings moved, then a cheap pizza at home. Adulting achieved.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 94. The Payday Checklist
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Payday Checklist', 'Payday hit. Your banking app suggests "paying yourself first".', 'opportunity', 0, 0, 0, 0, 'ListChecks', true, 'payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Payday Checklist')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Save 10% straight away', 'You move it before you can spend it. The money is still yours. It''s just behind a door now.', 0, 0, 1, 5, 0),
    ('Spend first, save what''s left', 'There is nothing left. There is never anything left. That''s how this works.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 95. Payday Takeaway
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Payday Takeaway', 'Payday means one thing in your flat: the expensive takeaway, not the usual one.', 'neutral', 0, 0, 0, 0, 'Utensils', true, 'payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Takeaway')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Order the good stuff', 'Sushi for $38. You eat it on the sofa like royalty in sweatpants.', 38, 0, 1, 5, 0),
    ('Cook something special', '$12 of ingredients and a recipe you''ve been saving. It''s better than takeaway. Almost.', 12, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 96. Payday Loan Advert
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Payday Loan Advert', 'An app pops up: "Get paid early! Just a small fee!" The small fee is 20% of your pay.', 'challenge', 0, 0, 0, 0, 'AlertTriangle', true, 'payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Loan Advert')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Read the small print', 'You read it. You laugh. You delete the app. The app sends you a sad emoji.', 0, 0, 1, 4, 0),
    ('Try it once', '$60 to get your own money three days early. You will think about this $60 for a long time.', 60, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 97. The Bank Holiday Payday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Bank Holiday Payday', 'Payday falls on a bank holiday. Your money arrives late. Your rent is due today.', 'emergency', 0, 0, 0, 0, 'Calendar', true, 'payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Bank Holiday Payday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call your landlord', 'They say "no problem, tomorrow''s fine". You were stressed for nothing. As usual.', 0, 0, 1, 2, 0),
    ('Borrow from a friend', 'Your friend lends it without asking. You pay it back with interest: a coffee.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 98. The Student Loan Statement
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Student Loan Statement', 'Your student loan statement arrived. The interest this year is more than you paid. You''re paying the loan to stand still.', 'neutral', 0, 0, 0, 0, 'GraduationCap', true, 'student_loan'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Student Loan Statement')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay a little extra', '$50 extra. The number moves the right way for once. You screenshot it.', 50, 0, 1, 3, 0),
    ('Hide it in a drawer', 'The drawer now contains three statements, a takeaway menu and your fears.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 99. The Degree on the Wall
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Degree on the Wall', 'You finally framed your degree. Your mum says it was "the best investment you ever made". You check the loan balance.', 'neutral', 0, 0, 0, 0, 'GraduationCap', true, 'student_loan'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Degree on the Wall')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hang it proudly', '$25 frame. It looks great. You salute it every morning. It costs you $250 a payday to look at.', 25, 0, 1, 4, 0),
    ('Keep it in the tube', 'It lives under the bed. It''s a cardboard tube full of memories and debt.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 100. Loan Forgiveness Rumour
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Loan Forgiveness Rumour', 'A video says "student loans are being forgiven!" The comments are a war zone.', 'challenge', 0, 0, 0, 0, 'Megaphone', true, 'student_loan'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Loan Forgiveness Rumour')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Check the official site', 'It isn''t true for you. Disappointing, but you didn''t spend money you don''t have. Win.', 0, 0, 1, 2, 0),
    ('Celebrate early', 'You spend $60 on a "debt-free" dinner. Your loan is very much still there. It enjoyed the dinner.', 60, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 101. The Money Diary
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Money Diary', 'A trending video challenge: write down every single thing you spend for a week.', 'opportunity', 0, 0, 0, 0, 'Book', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Money Diary')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do it honestly', 'You spent $43 on "little treats". You see it now. You can never unsee it.', 0, 0, 1, 4, 0),
    ('Do it for content', 'You leave out the takeaways. Your followers think you''re amazing. You know the truth.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 102. Loud Budgeting
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Loud Budgeting', 'The new trend is "loud budgeting": saying out loud "I''m not spending money on that". Your friends invite you to a $70 tasting menu.', 'opportunity', 0, 0, 0, 0, 'Megaphone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Loud Budgeting')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say it loud', '"I''m loud budgeting!" Two friends say "same". You all go for $10 dumplings instead. Trendsetters.', 0, 0, 1, 5, 0),
    ('Go quietly and pay', 'Seven tiny courses. One was a foam. You don''t loud budget, you loud regret.', 70, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 103. The No-Spend Month
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The No-Spend Month', 'Your friend challenges you to a "no-spend month". No takeaways, no shopping, no fun.', 'challenge', 0, 0, 0, 0, 'Ban', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The No-Spend Month')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Accept the challenge', 'Day 12: you make bread from scratch out of boredom. Day 30: you''ve saved more than ever. Day 31: you buy a croissant and cry.', 0, 0, 1, -3, 0),
    ('Say "no-spend weekend" instead', 'You manage one weekend. It''s very peaceful. You''re proud of yourself, and you''ve earned brunch.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 104. The Cash Stuffing Envelopes
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Cash Stuffing Envelopes', 'A trend says you should put your cash in labelled envelopes: "Groceries", "Fun", "Rent", "Treats".', 'neutral', 0, 0, 0, 0, 'Mail', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Cash Stuffing Envelopes')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Try it', '$8 of cute envelopes. By week two, "Fun" has borrowed from "Groceries" twice.', 8, 0, 1, 3, 0),
    ('Keep it digital', 'Your banking app has pots. They''re envelopes, but you can''t lose them in the sofa.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 105. The Fractional Shares App
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Fractional Shares App', 'An app lets you buy a $5 slice of a famous company. Your friend owns "a tiny bit of a car company".', 'opportunity', 0, 0, 0, 0, 'TrendingUp', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Fractional Shares App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a $5 slice', 'You now own 0.02% of a share. You check it 40 times a day. It moves 3 cents.', 5, 0, 1, 3, 0),
    ('Keep your $5', 'Your $5 stays $5. Safe, if a little boring.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 106. The Meme Coin Group Chat
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Meme Coin Group Chat', 'Your cousin''s group chat is all about a new meme coin with a frog on it. "It''s going to the moon 🚀🐸".', 'challenge', 0, 0, 0, 0, 'Coins', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Meme Coin Group Chat')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Throw in $50', 'It goes up 300% by lunch. It''s worth $3 by dinner. The frog is crying now. So are you.', 47, 0, 1, -3, 0),
    ('Mute the chat', 'You hear about the crash from a news alert. You feel sorry for the frog. And your cousin.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 107. The Credit Score Glow-Up
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Credit Score Glow-Up', 'Your banking app says you can "boost your credit score" by setting up your bills to pay automatically.', 'opportunity', 0, 0, 0, 0, 'TrendingUp', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Credit Score Glow-Up')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Set it up', 'Ten minutes of setup. No more late bills. Your future landlord will love you.', 0, 0, 1, 4, 0),
    ('Do it later', 'Later becomes never. Never becomes a $25 late fee next month. Classic.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 108. Splitting a Subscription
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Splitting a Subscription', 'Four friends want to share one streaming account. One of them changed the password without telling anyone.', 'neutral', 0, 0, 0, 0, 'Tv', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Splitting a Subscription')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Start your own account', '$12 a month more, but you control the password and your watch history. Freedom.', 0, 0, 1, 1, -12),
    ('Wait for the new password', 'Two weeks of asking. You watch the trailer for the show you wanted 30 times.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 109. The Price Is Up Again
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Price Is Up Again', 'Your usual groceries now cost $14 more than last month. The bag of crisps is bigger, but there are fewer crisps inside.', 'challenge', 0, 0, 0, 0, 'ShoppingCart', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Price Is Up Again')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Switch to own-brand', 'Own-brand everything. You can''t taste the difference, and you save about $20 a month.', 0, 0, 1, 2, 20),
    ('Keep your favourites', 'Your brands, your rules, your shrinking wallet.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 110. Emergency Fund Test
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Emergency Fund Test', 'Your phone, laptop and headphones all broke in the same week. The universe is testing you.', 'emergency', 0, 0, 0, 0, 'ShieldAlert', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Emergency Fund Test')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fix only the phone', '$120 for the phone. The laptop works if you hold it at an angle. The headphones are now one headphone.', 120, 0, 1, -2, 0),
    ('Panic buy all new things', '$900 later, everything is shiny. Your bank balance is not.', 900, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 111. The Banking App Notification
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Banking App Notification', 'Your banking app says "You spent 40% more on food deliveries this month". It sounds disappointed in you.', 'neutral', 0, 0, 0, 0, 'Bell', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Banking App Notification')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Delete the delivery app', 'You cook for three weeks. Then you reinstall it on a rainy Tuesday. Progress, not perfection.', 0, 0, 1, 3, 0),
    ('Turn off the notifications', 'Ignorance is bliss. Until your statement arrives.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 112. Hidden Fees Festival
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Hidden Fees Festival', 'A festival ticket says $80. At checkout it''s $112: a booking fee, a service fee and a "fee fee".', 'challenge', 0, 0, 0, 0, 'Ticket', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Hidden Fees Festival')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it anyway', '$112. The festival is incredible. You don''t think about the fees until you see the $9 beer.', 112, 0, 1, 5, 0),
    ('Close the tab in protest', 'You miss the festival. You write a strongly worded review of fees. It gets three likes.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 113. The Chama Meeting
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Chama Meeting', 'Your friends started a savings group: everyone puts in $50 a month, and each month one person takes the whole pot.', 'opportunity', 0, 0, 0, 0, 'Users', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Chama Meeting')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join it', 'You''re in. Twelve friends now check that you''re saving, and when your turn comes the pot is yours.', 0, 0, 1, 4, 0),
    ('Save on your own', 'You save alone. Some months you don''t. Nobody calls you about it, which is the problem.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 114. Insurance Cold Call
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Insurance Cold Call', '"Have you been in an accident that wasn''t your fault?" No. "Are you sure?" Yes.', 'neutral', 0, 0, 0, 0, 'Phone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Insurance Cold Call')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hang up', 'They call back four times. You block the number. They call from another one.', 0, 0, 1, 2, 0),
    ('Ask them deep questions', 'You ask if they''re happy in their job. They hang up on you. You win.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 115. The Pension Tracker
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Pension Tracker', 'You found an old workplace pension from a summer job. It has $340 in it. It''s been forgotten for years.', 'opportunity', 0, 0, 0, 0, 'PiggyBank', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Pension Tracker')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Combine it with your current pension', 'Your pension pot grows by $340 and one admin email. You feel like a real grown-up.', 0, 0, 1, 4, 0),
    ('Forget it again', 'It sits there, alone, waiting for you. Like a dog at the window.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 116. The Bank Freezes Your Card
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Bank Freezes Your Card', 'Your card got blocked for "unusual activity". The unusual activity was you buying a coffee in a new café.', 'emergency', 0, 0, 0, 0, 'Lock', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Bank Freezes Your Card')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call the bank', '20 minutes on hold, three security questions and "your mother''s maiden name". Card back.', 0, 0, 1, -2, 0),
    ('Pay with your phone instead', 'The phone works. You feel like you live in the future. Then the phone dies.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 117. The Phantom Subscription
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Phantom Subscription', 'You find a $9.99 monthly payment for a photo editing app you used once in 2023.', 'neutral', 0, 0, 0, 0, 'Repeat', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Phantom Subscription')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Cancel it', 'Gone. $10 a month back in your life. You check for others. You find two.', 0, 0, 1, 3, 10),
    ('Keep it "just in case"', 'Just in case you need to edit one photo, very occasionally, for $120 a year.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 118. The Bulk Buy
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Bulk Buy', 'The warehouse store sells 48 toilet rolls for the price of 20. You live alone in a tiny flat.', 'neutral', 0, 0, 0, 0, 'Package', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Bulk Buy')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the 48', '$22. You''re set until next summer. The rolls live under your bed, in your wardrobe and in your heart.', 22, 0, 1, 2, 0),
    ('Buy a normal pack', 'Six rolls. You have space for your clothes. A reasonable life.', 6, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 119. The Shrinking Chocolate Bar
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Shrinking Chocolate Bar', 'Your favourite chocolate bar is now smaller, the same price and "new improved recipe". It tastes like candles.', 'neutral', 0, 0, 0, 0, 'Candy', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Shrinking Chocolate Bar')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Find a new favourite', 'You try twelve bars for science. The winner is a supermarket brand. Loyalty is earned.', 0, 0, 1, 2, 0),
    ('Write to the company', 'You get a reply and a coupon for the same bar. You use it. It still tastes like candles.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 120. The Fintech Cashback Card
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Fintech Cashback Card', 'A new card offers 5% cashback on everything for three months. It''s bright purple.', 'opportunity', 0, 0, 0, 0, 'CreditCard', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Fintech Cashback Card')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get the card', '$30 back in three months. You show the purple card to everyone. Nobody asked.', 0, 30, 1, 3, 0),
    ('Ignore it', 'Your old card is fine. It''s dull grey. It''s never let you down.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 121. The Group Chat Poll
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Group Chat Poll', 'Your group chat made a poll for a dinner date. 11 people voted "maybe". Nobody voted "yes".', 'neutral', 0, 0, 0, 0, 'BarChart', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Group Chat Poll')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book anyway', 'You book for six. Four come. It''s the best dinner of the year. Polls are dead to you.', 0, 0, 1, 4, 0),
    ('Vote "maybe" too', 'The dinner never happens. The poll is still open. It will be open forever.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 122. Engagement Season
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Engagement Season', 'Three friends got engaged this month. Each one wants you to "help plan the hen party".', 'neutral', 0, 0, 0, 0, 'Gem', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Engagement Season')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say yes to all three', 'You now run three group chats called "HENS 🐔". You dream in spreadsheets of prosecco.', 0, 0, 1, -5, 0),
    ('Pick one and be honest', 'The other two understand. One sends a passive-aggressive heart. That''s fair.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 123. The Gender Reveal
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Gender Reveal', 'Your cousin''s gender reveal involves a smoke cannon, a drone and a 20-minute speech.', 'neutral', 0, 0, 0, 0, 'Baby', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Gender Reveal')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go and cheer', '$25 gift. The smoke is pink. The drone crashes in a hedge. Best party of the year.', 25, 0, 1, 3, 0),
    ('Watch the livestream', 'You watch from bed. Someone''s uncle livestreams the hedge incident in 4K.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 124. Your Ex Got a Glow-Up
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Ex Got a Glow-Up', 'Your ex is thriving: new job, new haircut, new person, new dog. You found out at 1am.', 'challenge', 0, 0, 0, 0, 'Sparkles', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Ex Got a Glow-Up')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Close the app and sleep', 'You sleep. You wake up. You realise you''re also thriving, just quieter.', 0, 0, 1, 3, 0),
    ('Investigate further', 'You end up on the new person''s cousin''s holiday photos from 2019. It''s 3am. You hate this.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 125. Too Many Birthday Dinners
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Too Many Birthday Dinners', 'Four friends have birthdays this month. Each one booked a different expensive restaurant.', 'challenge', 0, 0, 0, 0, 'Cake', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Too Many Birthday Dinners')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to all four', '$240 of birthday dinners. You love your friends. Your bank account is reconsidering.', 240, 0, 1, 4, 0),
    ('Do a joint birthday picnic', 'You suggest one big picnic. $30 of snacks. Everyone loves it. You are a genius of friendship.', 30, 0, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 126. Friend Group Breakup
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Friend Group Breakup', 'Two friends in your group had a fight. Now there are two group chats. You''re in both.', 'emergency', 0, 0, 0, 0, 'Users', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Friend Group Breakup')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Stay neutral', 'You say "I love you both" in both chats. Everyone thinks you''re on the other side.', 0, 0, 1, -3, 0),
    ('Organise a peace dinner', '$40 of pizza. They argue for an hour, then laugh about it. The original chat is back.', 40, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 127. The Plus-One Request
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Plus-One Request', 'A friend asks if they can bring "a few people" to your birthday drinks. The few people are eleven.', 'neutral', 0, 0, 0, 0, 'UserPlus', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Plus-One Request')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say the more the merrier', 'You make three new friends. One of them knows a good mechanic. Life is networking.', 0, 0, 1, 4, 0),
    ('Keep it small', 'Small and cosy. You can hear each other talk. Nobody fights over the last chair.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 128. The Dinner Party
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Dinner Party', 'You want to host your first proper dinner party. You own four plates and one good pan.', 'opportunity', 0, 0, 0, 0, 'ChefHat', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Dinner Party')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Host it properly', '$70 of food. The pasta is perfect. People stay until 1am. You''re a host now.', 70, 0, 1, 6, 0),
    ('Make it a potluck', 'Everyone brings something. There are three lasagnes. Perfect, honestly.', 10, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 129. Godparent Duties
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Godparent Duties', 'Your best friend asked you to be their baby''s godparent. You cried. Now there''s a christening outfit to buy.', 'neutral', 0, 0, 0, 0, 'Baby', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Godparent Duties')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the outfit and a gift', '$90. The baby wears it for 12 minutes before covering it in milk. You hold the baby. Worth it.', 90, 0, 1, 6, 0),
    ('Promise to be there in spirit', 'They say "of course!" Your name is in the speech. You were there in spirit and not in photos.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 130. The Family Group Chat Typo
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Family Group Chat Typo', 'You meant to send "love you all" to the family chat. You sent "love you all, except Uncle Ray".', 'emergency', 0, 0, 0, 0, 'MessageCircle', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Family Group Chat Typo')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Apologise to Uncle Ray', 'Uncle Ray says "I always knew." He sends a thumbs up. Family is weird.', 0, 0, 1, -2, 0),
    ('Double down', 'Your cousins agree with you. Uncle Ray leaves the chat. The chat is calmer.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 131. Sunday Dinner at Mum's
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Sunday Dinner at Mum''s', 'Your mum is making your favourite dinner on Sunday. She expects you there, and she''s made extra to take home.', 'opportunity', 0, 0, 0, 0, 'Home', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sunday Dinner at Mum''s')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go', 'Three plates, two containers to take home and an hour of gossip. You eat well all week.', 0, 0, 1, 6, 0),
    ('Say you''re busy', 'She sends a photo of the food. Then a photo of your empty chair. Mums are artists.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 132. The Family Reunion
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Family Reunion', 'The family reunion is in another town. The bus costs $45 and everyone will ask about your love life.', 'challenge', 0, 0, 0, 0, 'Users', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Family Reunion')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go and face them', 'Seven aunties, three questions about marriage and so much good food. You leave with leftovers.', 45, 0, 1, 4, 0),
    ('Send a video message', 'They play it on a TV in the hall. It freezes on your worst face. It stays there all night.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 133. Little Cousin Wants Advice
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Little Cousin Wants Advice', 'Your little cousin just started university and wants your advice. They think you''re very wise.', 'neutral', 0, 0, 0, 0, 'GraduationCap', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Little Cousin Wants Advice')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Give honest advice', '"Don''t use credit cards. Call your mum. Eat something green." They write it down. You feel ancient.', 0, 0, 1, 4, 0),
    ('Tell them to "live a little"', 'They live a little too much. Your aunt calls you to ask what you said.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 134. The Group Holiday Spreadsheet
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Group Holiday Spreadsheet', 'Your friend made a spreadsheet for the group holiday. It has 14 tabs and a "vibe score" column.', 'challenge', 0, 0, 0, 0, 'Sheet', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Group Holiday Spreadsheet')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Commit and pay the deposit', '$150 deposit. You''re going. The spreadsheet says the vibe score is 9.2. Accurate.', 150, 0, 1, 5, 0),
    ('Say "next year"', 'Next year comes. You say it again. The spreadsheet remembers.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 135. Matching Tattoos?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Matching Tattoos?', 'Your best friend wants matching tattoos. They''re thinking "a little cartoon sandwich".', 'challenge', 0, 0, 0, 0, 'PenTool', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Matching Tattoos?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Get the sandwich', '$80. It''s tiny and perfect. You both laugh every time you see it. No regrets, yet.', 80, 0, 1, 5, 0),
    ('Suggest matching bracelets', '$15 bracelets. Less permanent, still cute. The sandwich idea lives on in your hearts.', 15, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 136. Your Parents Joined Social Media
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Parents Joined Social Media', 'Your dad posted his first video: 45 seconds of his thumb and a voiceover saying "is this on?".', 'neutral', 0, 0, 0, 0, 'Smartphone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Parents Joined Social Media')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Teach him', 'He now posts daily. His videos about his garden have more views than yours. You''re proud and jealous.', 0, 0, 1, 5, 0),
    ('Pretend you didn''t see', 'He sends it to you directly. Twelve times. With the caption "did you see this?".', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 137. Friend Asks for a Reference
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Friend Asks for a Reference', 'A friend asks you to be a reference for a job. You worked together for one week, five years ago.', 'neutral', 0, 0, 0, 0, 'FileText', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Friend Asks for a Reference')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say yes, enthusiastically', 'The recruiter calls. You say lovely things. They get the job. They owe you a dinner.', 0, 0, 1, 3, 0),
    ('Say you can''t really judge', 'They understand. They still don''t invite you to their birthday.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 138. The Wedding Speech
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Wedding Speech', 'You''re the best person at a wedding. You have to give a speech in front of 150 people and the bride''s very strict father.', 'challenge', 0, 0, 0, 0, 'Mic', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Wedding Speech')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Practise for a week', 'You nail it. A grandma asks for your number to book you for her own birthday.', 0, 0, 1, 6, 0),
    ('Improvise', 'You mention "the Vegas incident" by mistake. The strict father now knows about the Vegas incident.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 139. Baby Names Debate
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Baby Names Debate', 'Your sister wants to name her baby "Nevaeh-Skye". She''s asking for your "honest opinion".', 'neutral', 0, 0, 0, 0, 'Baby', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Baby Names Debate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Give your honest opinion', 'She names the baby Nevaeh-Skye anyway. She now calls you "the critic".', 0, 0, 1, -2, 0),
    ('Say it''s beautiful', 'She''s thrilled. The baby is lovely. The name is... a name.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 140. Dog Sitting for a Weekend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Dog Sitting for a Weekend', 'Your neighbour needs someone to look after their golden retriever for the weekend. They''ll pay $60.', 'opportunity', 0, 0, 0, 0, 'Dog', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dog Sitting for a Weekend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say yes', '$60 and a dog who follows you to the toilet. Best weekend in months.', 0, 60, 1, 6, 0),
    ('Say no', 'You hear the dog crying through the wall. You feel guilty all weekend.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 141. The Joke You Missed
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Joke You Missed', 'Your friend''s partner tells a long joke at dinner. You missed the punchline. Everyone''s laughing.', 'neutral', 0, 0, 0, 0, 'Laugh', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Joke You Missed')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Laugh along', 'You laugh a beat too late. They notice. They tell the joke again just for you.', 0, 0, 1, 1, 0),
    ('Ask them to repeat it', 'They repeat it slowly. It''s actually funny. You laugh for real. Everyone''s happy.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 142. The Long-Distance Friend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Long-Distance Friend', 'Your best friend moved abroad. It''s 3am their time when it''s 6pm yours. Your calls are getting shorter.', 'neutral', 0, 0, 0, 0, 'Globe', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Long-Distance Friend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Schedule a weekly call', 'Sunday 10am your time, 7pm theirs. You have breakfast, they have dinner. It''s the best hour of the week.', 0, 0, 1, 5, 0),
    ('Just send memes', 'The memes are good. You miss their voice. You''ll call. Probably.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 143. The Neighbour Wants to Chat
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Neighbour Wants to Chat', 'Your elderly neighbour always catches you in the hallway for "a quick chat". It''s never quick.', 'neutral', 0, 0, 0, 0, 'DoorOpen', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Neighbour Wants to Chat')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Have a proper chat', '40 minutes. She tells you about the 1970s and gives you a jar of jam. Best part of your week.', 0, 0, 1, 5, 0),
    ('Pretend you''re on a call', 'You talk to nobody about nothing until she goes in. You feel like a terrible person.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 144. The Ex's Mum Says Hi
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Ex''s Mum Says Hi', 'Your ex''s mum spotted you at the supermarket. She''s coming over. She has a trolley and determination.', 'emergency', 0, 0, 0, 0, 'Hand', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ex''s Mum Says Hi')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say hi warmly', 'She hugs you, says "we miss you" and asks if you''re eating. You leave with a hug and a cabbage.', 0, 0, 1, 2, 0),
    ('Hide behind the cereal', 'She finds you. She always finds you. She saw everything.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 145. A Friend Needs a Lift
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'A Friend Needs a Lift', 'Your friend needs a lift to the airport. Their flight is at 6am. You''d need to leave at 3:45am.', 'neutral', 0, 0, 0, 0, 'Car', true, 'vehicle'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A Friend Needs a Lift')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Drive them', '$12 of petrol. They buy you breakfast. You see a sunrise. You don''t regret it.', 12, 0, 1, 4, 0),
    ('Book them a taxi', 'They say "no worries". Their tone says "worries". Their holiday photos don''t include you.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 146. The Birthday Present Budget
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Birthday Present Budget', 'Your partner''s birthday is next week. They said "don''t get me anything". You know that''s a test.', 'challenge', 0, 0, 0, 0, 'Gift', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Birthday Present Budget')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Plan something thoughtful', '$60 and a handwritten card. {He} cries. You win. Never believe "don''t get me anything".', 60, 0, 1, 6, 0),
    ('Believe {him}', 'You get nothing. {He} gets you a present on your birthday. You''ll be paying for this one for years.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 147. The Third Wheel
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Third Wheel', 'Your two best friends started dating each other. You''re now invited to "couple things" as the plus one.', 'neutral', 0, 0, 0, 0, 'Bike', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Third Wheel')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go and be fun', 'You''re the best part of their dates now. They argue about who loves you more.', 0, 0, 1, 3, 0),
    ('Find your own plans', 'You join a book club. You find two new friends and a crush. Balance.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 148. The Housewarming
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Housewarming', 'Your friend''s housewarming invite says "bring a plant or a bottle". Everyone brings a plant. The flat is a jungle.', 'neutral', 0, 0, 0, 0, 'Home', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Housewarming')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bring a fancy candle', '$20. Yours is the only candle. They light it immediately. You''re the favourite guest.', 20, 0, 1, 3, 0),
    ('Bring nothing and help clean up', 'You wash 40 glasses. They say "you''re a legend". The plants watch silently.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 149. Social Media Detox Announcement
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Social Media Detox Announcement', 'Your friend posted "Taking a break from social media! 🌿" They''ve posted four times since.', 'neutral', 0, 0, 0, 0, 'PowerOff', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Social Media Detox Announcement')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Comment "welcome back 😂"', 'They laugh. They also delete the comment. Respect.', 0, 0, 1, 2, 0),
    ('Stay quiet', 'You say nothing. You screenshot everything for the group chat. That''s love.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 150. The Friend Who Is Always Late
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Friend Who Is Always Late', 'Your friend said they''re "five minutes away". You can see on the map they''re still at home.', 'challenge', 0, 0, 0, 0, 'Clock', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Friend Who Is Always Late')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Order without them', 'You start dinner. They arrive 40 minutes later and say "you didn''t wait?". You didn''t wait.', 0, 0, 1, 3, 0),
    ('Wait patiently', 'You read the whole menu four times. You know the wine list better than the waiter.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 151. Karaoke Night
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Karaoke Night', 'The group chat says karaoke tonight. Last time you sang, a stranger filmed it.', 'opportunity', 0, 0, 0, 0, 'Mic', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Karaoke Night')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sing a power ballad', '$15 entry. You hit the high note. Maybe. A stranger buys you a drink. Legend.', 15, 0, 1, 6, 0),
    ('Just hold the tambourine', 'You support from the back. Every great band needs a tambourine.', 15, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 152. The Book Club
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Book Club', 'You joined a book club. The book is 700 pages. The meeting is in a week. You''ve read the back.', 'neutral', 0, 0, 0, 0, 'Book', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Book Club')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Read it in one week', 'You finish at 4am the night before. You have opinions. You fight about the ending. Great night.', 0, 0, 1, -2, 0),
    ('Watch a video summary', 'You nod confidently. Someone asks about chapter 12. You say "very powerful". It works.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 153. Your Friend's Gig
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Friend''s Gig', 'Your friend''s band is playing a gig. Tickets are $15. The band is called "Lukewarm Tuesday".', 'neutral', 0, 0, 0, 0, 'Music', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Friend''s Gig')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go and support', 'They''re... loud. You scream for an encore. They play the same song again. You love them.', 15, 0, 1, 4, 0),
    ('Say you have plans', 'They post a photo of the crowd. There are seven people. You can tell they counted.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 154. The Ancestry Test
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Ancestry Test', 'Your aunt bought everyone DNA tests for Christmas. Yours says you''re 4% "unknown".', 'neutral', 0, 0, 0, 0, 'Dna', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ancestry Test')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the results seriously', 'You find a distant cousin in another country. They send you a photo of their goat. You''re family now.', 0, 0, 1, 3, 0),
    ('Make it a family joke', 'The family now calls you "the 4%". It''s on a mug. You have the mug.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 155. The Lost Phone at a Party
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Lost Phone at a Party', 'You lost your phone at a party. It''s somewhere in a house full of 40 people and a cat.', 'emergency', 0, 0, 0, 0, 'Smartphone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Lost Phone at a Party')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call it from a friend''s phone', 'It''s in the fridge. Nobody knows why. The cat knows why.', 0, 0, 1, 3, 0),
    ('Leave and buy a new one', '$300 for a new phone. The host finds the old one in the fridge the next morning.', 300, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 156. Dating App Fatigue
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Dating App Fatigue', 'You''ve swiped for an hour. You matched with your dentist, your cousin''s ex and a man holding a fish.', 'challenge', 0, 0, 0, 0, 'HeartOff', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dating App Fatigue')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Delete the app for a month', 'You meet someone in a queue at the bakery. Old-fashioned. Slightly terrifying. Lovely.', 0, 0, 1, 5, 0),
    ('Pay for the premium version', '$30 to see who liked you. It''s the fish man. It''s always the fish man.', 30, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 157. The Wedding RSVP
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Wedding RSVP', 'A friend''s wedding invite asks for your "meal choice: chicken, fish or vegan". The wedding is in 11 months.', 'neutral', 0, 0, 0, 0, 'Mail', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Wedding RSVP')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Reply now', 'Chicken. Done. You feel organised for once.', 0, 0, 1, 2, 0),
    ('Leave it for later', 'The bride calls you personally. You choose fish by panic. You don''t like fish.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 158. The Couples Costume
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Couples Costume', 'Your friends are doing a group costume: "the cast of a reality dating show". You''ve been assigned "the villain".', 'neutral', 0, 0, 0, 0, 'Ghost', true, null, '10-24', '11-01', 'Halloween', '🎃', 'Halloween'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Couples Costume')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Commit to the villain', '$35 of fake tan and a dramatic sunglasses moment. You win best costume. You stay in character too long.', 35, 0, 1, 6, 0),
    ('Wear cat ears', '$5 cat ears. You''re the fourth cat at the party. The cats form an alliance.', 5, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 159. The Pumpkin Spice Return
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Pumpkin Spice Return', 'The pumpkin spice latte is back. It costs $6.50 and it''s 30°C outside.', 'neutral', 0, 0, 0, 0, 'Coffee', true, null, '09-15', '10-31', 'Spooky season', '🎃', 'Spooky season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Pumpkin Spice Return')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Order one', 'It tastes like autumn and sugar. You take a photo next to some leaves. Basic and proud.', 6.5, 0, 1, 4, 0),
    ('Wait until it''s cold', 'You wait for the right moment. The moment never comes. It''s still warm in November.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 160. The Haunted House Date
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Haunted House Date', 'Your date suggests a haunted house attraction. You''re scared of hallways, never mind haunted ones.', 'challenge', 0, 0, 0, 0, 'Skull', true, null, '10-24', '11-01', 'Halloween', '🎃', 'Halloween'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Haunted House Date')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go in brave', '$28. You scream louder than anyone in history. Your date can''t stop laughing. Second date booked.', 28, 0, 1, 4, 0),
    ('Suggest a scary film instead', 'Scary film at home. You hide behind a cushion. Your date pretends not to notice. It''s cute.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 161. Trick or Treaters
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Trick or Treaters', 'Twelve kids knocked on your door. You have one cereal bar and a lemon.', 'neutral', 0, 0, 0, 0, 'Candy', true, null, '10-28', '11-01', 'Halloween', '🎃', 'Halloween'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Trick or Treaters')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Run to the shop for sweets', '$15 of sweets. A tiny dinosaur says "thank you" and roars. Your heart melts.', 15, 0, 1, 4, 0),
    ('Turn the lights off', 'You sit in the dark like a ghost. Which is, technically, on theme.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 162. The Costume Shop Panic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Costume Shop Panic', 'It''s the day before the Halloween party. The costume shop has two costumes left: a giant hot dog and a sexy tax form.', 'emergency', 0, 0, 0, 0, 'Shirt', true, null, '10-29', '11-01', 'Halloween', '🎃', 'Halloween'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Costume Shop Panic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Be the hot dog', '$30. You can''t sit down all night. Everyone wants a photo with the hot dog. You''re a star.', 30, 0, 1, 5, 0),
    ('Wear a sheet with eye holes', 'A classic ghost. Three doors defeat you. Spooky in an unexpected way.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 163. Festival Ticket Panic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Festival Ticket Panic', 'Festival tickets go on sale at 9am. Your friends want to go. Tickets are $180 and you''re 4,000th in the queue.', 'challenge', 0, 0, 0, 0, 'Ticket', true, null, '05-01', '07-31', 'Festival season', '🎪', 'Festival season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Festival Ticket Panic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the ticket', '$180. Three days of music, mud and a tent that leaks. You''ll remember it forever. Mostly.', 180, 0, 1, 7, 0),
    ('Watch the livestream', 'You watch the headliner from your sofa with crisps. Better toilets. Worse vibes.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 164. The Festival Outfit
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Festival Outfit', 'Everyone at the festival will be wearing glitter, cowboy boots and "boho vibes". You own trainers and a hoodie.', 'neutral', 0, 0, 0, 0, 'Shirt', true, null, '05-01', '07-31', 'Festival season', '🎪', 'Festival season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Festival Outfit')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a festival outfit', '$60 of glitter and fringe. You look amazing for three hours. Then it rains.', 60, 0, 1, 4, 0),
    ('Go as yourself', 'Hoodie and trainers. You''re warm and dry when the rain starts. Everyone wants to be you.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 165. Summer Body Panic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Summer Body Panic', 'It''s May. Your phone says "Summer body in 30 days!" Your body is currently a winter body.', 'challenge', 0, 0, 0, 0, 'Sun', true, null, '05-15', '06-30', 'Summer is coming', '☀️', 'Summer is coming'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Summer Body Panic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sign up for a summer bootcamp', '$90. You run up a hill at 6am with strangers. Your summer body is a tired body. Still a body.', 90, 0, 1, 2, 0),
    ('Decide every body is a summer body', 'You put on your swimsuit and go to the beach. It''s lovely. The sea doesn''t judge.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 166. The Heatwave Picnic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Heatwave Picnic', 'It''s the hottest day of the year. Your friends want a picnic in the park.', 'opportunity', 0, 0, 0, 0, 'Sun', true, null, '06-01', '08-31', 'Summer', '☀️', 'Summer'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Heatwave Picnic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bring the snacks', '$25 of snacks. Watermelon, crisps and an ice lolly emergency. Perfect afternoon.', 25, 0, 1, 6, 0),
    ('Stay inside with a fan', 'You and the fan have a quiet day. You see the picnic photos. You feel the sunburn you didn''t get.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 167. Summer Holiday Dupe
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Summer Holiday Dupe', 'A video says you can go to "a dupe destination": the same beaches as the famous island but half the price.', 'neutral', 0, 0, 0, 0, 'Plane', true, null, '06-01', '08-31', 'Summer', '☀️', 'Summer'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Summer Holiday Dupe')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book the dupe holiday', '$450. Same sea, same sand, fewer influencers. You come back relaxed and smug.', 450, 0, 1, 8, 0),
    ('Staycation in the garden', 'You put up a paddling pool and call it "the resort". Five stars, one guest.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 168. The Beach Day Sunburn
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Beach Day Sunburn', 'You forgot sun cream. You now have a white stripe where your watch was. It''s in the shape of a frown.', 'emergency', 0, 0, 0, 0, 'Sun', true, null, '06-01', '08-31', 'Summer', '☀️', 'Summer'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Beach Day Sunburn')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy aloe and stay in', '$10 of aloe. You''re a cold, sticky person for three days.', 10, 0, 1, 0, 0),
    ('Wear it proudly', 'You tell everyone it''s a "fashion tan line". Nobody believes you. Your skin peels in public.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 169. Back to School Shopping
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Back to School Shopping', 'The shops are full of back-to-school stuff. You''re an adult, but the stationery is calling to you.', 'neutral', 0, 0, 0, 0, 'Backpack', true, null, '08-15', '09-15', 'Back to school', '🎒', 'Back to school'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Back to School Shopping')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy fancy notebooks', '$25 of notebooks and pens. You write one to-do list. It''s the most beautiful to-do list ever.', 25, 0, 1, 5, 0),
    ('Use the free pens from the bank', 'They write. They mostly write. You are a mature adult who doesn''t need stationery.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 170. The September Reset
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The September Reset', 'September feels like a new year. You want a new routine, a new hobby and a new you.', 'opportunity', 0, 0, 0, 0, 'Calendar', true, null, '09-01', '09-20', 'Back to school', '🎒', 'Back to school'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The September Reset')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sign up for an evening class', '$120 pottery class. Your first bowl is a plate. Your fourth is a bowl. You''re an artist.', 120, 0, 1, 6, 0),
    ('Make a free plan', 'You write down three goals. You keep one. That''s better than last year.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 171. The Little Sibling's First Day
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Little Sibling''s First Day', 'Your little sibling starts secondary school. Your parents want you to give them "a pep talk".', 'neutral', 0, 0, 0, 0, 'School', true, null, '08-25', '09-15', 'Back to school', '🎒', 'Back to school'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Little Sibling''s First Day')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Give a real pep talk', '"Be kind, eat lunch, don''t do anything for likes." They roll their eyes. They''ll remember.', 0, 0, 1, 5, 0),
    ('Buy them a cool backpack', '$40. They''re the coolest kid on day one. They text you a thank-you with too many emojis.', 40, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 172. Dry January
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Dry January', 'You''ve signed up for Dry January. It''s January 3rd. Your friends booked a cocktail night.', 'challenge', 0, 0, 0, 0, 'GlassWater', true, null, '01-01', '01-31', 'Dry January', '🥤', 'Dry January'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Dry January')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Order mocktails all night', '$24 of fancy mocktails. You remember everything. That''s both good and bad.', 24, 0, 1, 5, 0),
    ('Rebrand it "Damp January"', '$30 and one cocktail "for the vibe". By Friday you''re on "Moist January".', 30, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 173. Blue Monday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Blue Monday', 'It''s apparently the most depressing day of the year. It''s raining. Your toast fell butter side down.', 'neutral', 0, 0, 0, 0, 'CloudRain', true, null, '01-14', '01-24', 'Winter blues', '🌧️', 'Winter blues'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Blue Monday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Plan something to look forward to', 'You plan a weekend away for March. Just planning it feels like sunshine.', 0, 0, 1, 5, 0),
    ('Go back to bed', 'You hide under the blanket until noon. Blue Monday wins this round.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 174. The January Gym Rush
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The January Gym Rush', 'The gym is full of people with brand-new trainers and resolutions. You''ve been going since October.', 'neutral', 0, 0, 0, 0, 'Dumbbell', true, null, '01-01', '01-31', 'New Year', '🎆', 'New Year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The January Gym Rush')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Welcome them', 'You show a beginner how the squat rack works. They''re still coming in March. You made a friend.', 0, 0, 1, 3, 0),
    ('Wait for February', 'By February 14th, the gym is empty again. Your squat rack has returned to you.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 175. Galentine's Brunch
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Galentine''s Brunch', 'Your friends planned a Valentine''s brunch for friends only. There are pink pancakes involved.', 'opportunity', 0, 0, 0, 0, 'Heart', true, null, '02-10', '02-15', 'Valentine''s', '💘', 'Valentine''s'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Galentine''s Brunch')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to brunch', '$30 of pink pancakes and a lot of compliments. The best date you''ve had all year.', 30, 0, 1, 6, 0),
    ('Stay home', 'You get 40 brunch photos. One has a heart-shaped waffle. You feel the waffle-shaped hole.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 176. The Valentine's Gift Panic
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Valentine''s Gift Panic', 'It''s February 13th. You forgot to get a Valentine''s present. The garage only has flowers and a teddy holding a fish.', 'emergency', 0, 0, 0, 0, 'Gift', true, null, '02-12', '02-15', 'Valentine''s', '💘', 'Valentine''s'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Valentine''s Gift Panic')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the fish teddy', '$18. {He} laughs so hard {he} cries. The fish teddy becomes a family member.', 18, 0, 1, 2, 0),
    ('Make a card yourself', 'A handmade card with a drawing of the two of you as potatoes. {He} frames it.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 177. Mother's Day
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Mother''s Day', 'Mother''s Day is Sunday. The flower shop prices have doubled. Mum says "don''t spend money on me".', 'opportunity', 0, 0, 0, 0, 'Flower', true, null, '05-01', '05-14', 'Mother''s Day', '💐', 'Mother''s Day'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mother''s Day')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Flowers and lunch', '$70. She pretends to be annoyed you spent money. She posts the flowers four times.', 70, 0, 1, 7, 0),
    ('Cook her breakfast', 'Burnt toast and the good coffee. She says it''s the best breakfast ever. Mums lie beautifully.', 10, 0, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 178. Father's Day Gift
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Father''s Day Gift', 'Your dad says he "doesn''t want anything" for Father''s Day. He mentions a fancy barbecue tool three times.', 'neutral', 0, 0, 0, 0, 'Gift', true, null, '06-10', '06-21', 'Father''s Day', '👔', 'Father''s Day'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Father''s Day Gift')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the barbecue tool', '$35. He uses it immediately, in the rain, on sausages. He''s never been happier.', 35, 0, 1, 5, 0),
    ('Write him a letter', 'He reads it twice, says "very nice" and walks away. Your mum says he cried in the garden.', 0, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 179. The November 1st Candy Sale
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The November 1st Candy Sale', 'The day after Halloween, the supermarket is selling giant bags of sweets for 75% off.', 'opportunity', 0, 0, 0, 0, 'Candy', true, null, '11-01', '11-07', 'Halloween', '🎃', 'Halloween'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The November 1st Candy Sale')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy three bags', '$9 of chocolate. You eat it for breakfast for a week. You regret nothing. Your dentist regrets a lot.', 9, 0, 1, 5, 0),
    ('Walk past like an adult', 'You resist. You go back the next day. They''re gone. Growth hurts.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 180. The Year in Photos
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Year in Photos', 'Your phone made a "year in photos" video with dramatic music. 40% of it is screenshots of memes.', 'neutral', 0, 0, 0, 0, 'Image', true, null, '12-15', '12-31', 'Year in review', '🎧', 'Year in review'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Year in Photos')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Make your own highlights reel', 'You realise it was actually a good year. You cry a bit. You post it.', 0, 0, 1, 5, 0),
    ('Watch it and cringe', 'The video ends with a blurry photo of your thumb. A fitting end to the year.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 181. The Office Christmas Jumper
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Office Christmas Jumper', 'It''s Christmas jumper day at work. Your manager is wearing a jumper that lights up and plays a song.', 'neutral', 0, 0, 0, 0, 'Shirt', true, 'job', '12-01', '12-20', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Office Christmas Jumper')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a jumper', '$25. Yours has a reindeer that looks a bit drunk. You win "most festive". There''s a chocolate prize.', 25, 0, 1, 5, 0),
    ('Wear a red shirt and say it''s festive', 'Your manager''s jumper plays "Jingle Bells" right next to your desk. All day.', 0, 0, 2, 0, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 182. The Advent Calendar
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Advent Calendar', 'Advent calendars now come with skincare, cheese and even socks. The fancy one is $90.', 'neutral', 0, 0, 0, 0, 'Calendar', true, null, '11-25', '12-10', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Advent Calendar')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the fancy one', '$90. Day one: a tiny face cream. Day two: a smaller face cream. Day 24: you''ve moisturised a lot.', 90, 0, 1, 5, 0),
    ('Buy the chocolate one', '$5. You eat days one to six on December 1st. Tradition.', 5, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 183. The Christmas Shopping Crowds
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Christmas Shopping Crowds', 'It''s December 23rd. The shops are packed. You still need four presents.', 'challenge', 0, 0, 0, 0, 'ShoppingBag', true, null, '12-10', '12-24', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Christmas Shopping Crowds')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Brave the shops', '$120. You get everything after being elbowed by a man carrying a giant teddy. Victory.', 120, 0, 1, -3, 0),
    ('Give vouchers', '$100 of online vouchers. Done in five minutes on the sofa. Not romantic, but very efficient.', 100, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 184. The Christmas Family Quiz
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Christmas Family Quiz', 'Your uncle has organised a Christmas family quiz with a trophy. He takes it extremely seriously.', 'neutral', 0, 0, 0, 0, 'Puzzle', true, null, '12-20', '12-31', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Christmas Family Quiz')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Play to win', 'You win on a tie-break question about 1980s snooker. The trophy is now yours. The rivalry begins.', 0, 0, 1, 5, 0),
    ('Help the kids'' team', 'The kids win. Your uncle demands a recount. The kids celebrate on the sofa.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 185. The Secret Santa Swap
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Secret Santa Swap', 'Your friends are doing a "white elephant" swap: wrap something weird under $20, then steal each other''s gifts.', 'neutral', 0, 0, 0, 0, 'Gift', true, null, '12-01', '12-24', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Secret Santa Swap')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bring something hilarious', 'You bring a mug that says "World''s Okayest Friend". It gets stolen four times. A legendary item.', 15, 0, 1, 6, 0),
    ('Bring something useful', 'A nice candle. Nobody steals it. You take home a rubber chicken. That''s the game.', 20, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 186. The New Year's Resolution App
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The New Year''s Resolution App', 'You downloaded an app to track your resolutions. It has a streak counter and a very disappointed cartoon cat.', 'neutral', 0, 0, 0, 0, 'Target', true, null, '12-31', '01-15', 'New Year', '🎆', 'New Year'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The New Year''s Resolution App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay for the premium version', '$30. The cat is still disappointed, but now in HD.', 30, 0, 1, 2, 0),
    ('Use a notebook', 'One notebook, three resolutions. No cartoon cat. You''re doing great.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 187. April Fools Office Prank
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'April Fools Office Prank', 'Your colleague announced in the team chat that the office is getting a "nap pod". Half the team believed it.', 'neutral', 0, 0, 0, 0, 'Laugh', true, 'job', '03-30', '04-02', 'April Fools', '🃏', 'April Fools'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'April Fools Office Prank')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Make the nap pod real', '$15 of blankets in the storage room. The team uses it every day. HR doesn''t know.', 15, 0, 1, 6, 0),
    ('Expose the prank', 'You ruin it. Your colleague says "you''re no fun". You are a little bit fun.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 188. The Fake Lottery Win
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Fake Lottery Win', 'Your friend texted "I WON THE LOTTERY!!!" with a photo of a lot of cash. It''s April 1st somewhere.', 'neutral', 0, 0, 0, 0, 'Ticket', true, null, '03-30', '04-02', 'April Fools', '🃏', 'April Fools'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Fake Lottery Win')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Celebrate with them', '"April Fools!" You laugh. You also check your own ticket. You also didn''t win.', 0, 0, 1, 3, 0),
    ('Ask for a loan', '"Since you''re rich, can I borrow $500?" They panic. You win April Fools this year.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 189. End of the Tax Year
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'End of the Tax Year', 'Your friend says you can "save on tax" by putting money in a special savings account before the deadline.', 'challenge', 0, 0, 0, 0, 'FileText', true, null, '04-01', '04-15', 'Tax season', '🧾', 'Tax season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'End of the Tax Year')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Read up on it properly', 'You find a tax-free savings account. Your future self sends a thank-you note.', 0, 0, 1, 4, 0),
    ('Panic and do nothing', 'The deadline passes. You''ll definitely do it next year. You said that last year.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 190. Black Friday Price Check
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Black Friday Price Check', 'The "Black Friday deal" on headphones says 50% off. A website shows it was the same price last week.', 'opportunity', 0, 0, 0, 0, 'Search', true, null, '11-20', '12-02', 'Black Friday', '🛍️', 'Black Friday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Black Friday Price Check')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Report the fake deal', 'You post the price history. 400 people thank you. You''ve become a consumer rights warrior.', 0, 0, 1, 4, 0),
    ('Buy them anyway', '$120. They''re nice headphones. You were tricked, but the bass is incredible.', 120, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 191. The Return Queue
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Return Queue', 'You got three jumpers for Christmas. All the wrong size. The return queue is out the door.', 'challenge', 0, 0, 0, 0, 'Undo', true, null, '12-26', '01-10', 'After Christmas', '🎁', 'After Christmas'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Return Queue')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Queue for an hour', 'An hour of queuing and $60 of store credit. You buy a jumper in your size. It''s the same jumper.', 0, 60, 1, -2, 0),
    ('Regift them next year', 'You put them in a "regifting drawer". It''s a strategic investment.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 192. Boxing Day Sales
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Boxing Day Sales', 'The sales started at 6am. A TV is half price. You don''t need a TV. Your mum thinks you do.', 'challenge', 0, 0, 0, 0, 'Tag', true, null, '12-26', '12-31', 'After Christmas', '🎁', 'After Christmas'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Boxing Day Sales')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the TV', '$280. It''s huge. You watch one film on it and fall asleep. You love it.', 280, 0, 1, 4, 0),
    ('Buy leftover chocolate instead', '$8 of half-price chocolate. Better value per smile.', 8, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 193. The Pancake Day Flip
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'The Pancake Day Flip', 'It''s pancake day. You''ve decided to flip a pancake like a TV chef.', 'neutral', 0, 0, 0, 0, 'ChefHat', true, null, '02-10', '03-10', 'Pancake Day', '🥞', 'Pancake Day'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Pancake Day Flip')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go for the big flip', 'It lands on the ceiling. It stays on the ceiling. It''s a story you''ll tell forever.', 0, 0, 1, 4, 0),
    ('Make American pancakes, no flip', '$4 of blueberries. Fluffy, safe and delicious. A risk-free life.', 4, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 194. Earth Day Pledge
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Earth Day Pledge', 'For Earth Day your friends are pledging to use less plastic. One of them bought 40 bamboo straws.', 'opportunity', 0, 0, 0, 0, 'Globe', true, null, '04-18', '04-25', 'Earth Day', '🌍', 'Earth Day'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Earth Day Pledge')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a reusable coffee cup', '$15. Cafés give you a small discount. The cup pays for itself in a month. The planet nods.', 15, 0, 1, 4, 0),
    ('Pledge to walk more', 'You walk to work twice that week. Your legs hurt. Your conscience feels great.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 195. Diwali Lights
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Diwali Lights', 'Your friend invites you to their Diwali celebration. There''ll be food, sparklers and an aunty who''ll ask about your job.', 'opportunity', 0, 0, 0, 0, 'Sparkles', true, null, '10-15', '11-15', 'Diwali', '🪔', 'Diwali'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Diwali Lights')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go and bring sweets', '$20 of sweets. The lights are beautiful, the food is better, and the aunty approves of your job.', 20, 0, 1, 7, 0),
    ('Stay home', 'You see the photos. The sparklers look magical. Next year.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 196. The AI Boyfriend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The AI Boyfriend', 'Your friend has started dating an AI chatbot. It remembers their birthday and never leaves them on read.', 'neutral', 0, 0, 0, 0, 'Bot', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The AI Boyfriend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Be supportive', 'You ask how they met. "In the app store." The AI says hi to you. It''s very polite. You''re scared.', 0, 0, 1, 2, 0),
    ('Set them up with a human', 'The human is late, forgets their birthday and leaves them on read. They''re in love.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 197. The Deepfake Voice Note
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Deepfake Voice Note', 'You got a voice note from "your mum" asking for $200 for an emergency. It sounds exactly like her. She''s in the next room.', 'emergency', 0, 0, 0, 0, 'AudioLines', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Deepfake Voice Note')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Report it and warn the family', 'Your family now has a secret code word: "pineapple". Your mum loves the drama.', 0, 0, 1, 4, 0),
    ('Panic and send it', '$200 gone to a scammer with your mum''s voice. Your real mum makes you tea and a stern face.', 200, 0, 2, -8, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 198. The Smart Fridge
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Smart Fridge', 'Your new smart fridge texts you when the milk is low. It also texted you at 3am to say "door open".', 'neutral', 0, 0, 0, 0, 'Refrigerator', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Smart Fridge')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Turn off the notifications', 'Peace. The fridge is now just a fridge. It seems sad about it.', 0, 0, 1, 2, 0),
    ('Embrace your new flatmate', 'The fridge tells you to drink more water. It''s right. You hate that it''s right.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 199. The Password Reset Loop
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Password Reset Loop', 'You need to log in to pay a bill. The site wants a password with a symbol, a number, an emoji and the name of a planet.', 'challenge', 0, 0, 0, 0, 'KeyRound', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Password Reset Loop')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Reset it one more time', 'Your new password is "Jupiter!42🔥". You''ll forget it by Thursday.', 0, 0, 1, -3, 0),
    ('Get a password manager', 'It remembers everything. Your brain has room for important things now, like song lyrics.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 200. The Phone Upgrade Offer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Phone Upgrade Offer', 'Your phone works perfectly. A new model came out with "a better camera" and a new colour called "Titanium Dust".', 'challenge', 0, 0, 0, 0, 'Smartphone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Phone Upgrade Offer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Upgrade on a contract', '$40 more a month for two years. Your photos of soup are incredible now.', 0, 0, 1, 3, -40),
    ('Keep your phone', 'It''s fine. It takes great photos. It''s not Titanium Dust, but neither are you.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 201. The Online Course Sale
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Online Course Sale', 'An online course called "Make $10,000 a Month From Your Phone" is on sale for $199. The teacher is 19 and standing next to a rented car.', 'opportunity', 0, 0, 0, 0, 'GraduationCap', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Online Course Sale')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the course', 'The secret is... selling the course. You now know how to make $10,000 a month from other people like you.', 199, 0, 1, -4, 0),
    ('Learn a skill for free online', 'You watch free videos on spreadsheets. In a month you''re the office spreadsheet hero.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 202. The Smart Watch Health Alert
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Smart Watch Health Alert', 'Your smartwatch says your heart rate is "high". You''re watching a cooking show where someone burns a soufflé.', 'emergency', 0, 0, 0, 0, 'HeartPulse', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Smart Watch Health Alert')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Book a check-up', '$40. You''re totally fine. The doctor says "stop watching cooking competitions before bed".', 40, 0, 1, 5, 0),
    ('Take the watch off', 'No watch, no worries. The soufflé still haunts you.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 203. The Gaming Marathon
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Gaming Marathon', 'A huge new game came out. Your friends are playing all weekend. The game is $70.', 'neutral', 0, 0, 0, 0, 'Gamepad2', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Gaming Marathon')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy it and play', '$70. You play for 30 hours. You see a sunrise you didn''t plan to see. Worth it.', 70, 0, 1, 6, 0),
    ('Watch them stream it', 'You watch your friend play for six hours. You yell instructions. They mute you.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 204. The Gym Influencer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Gym Influencer', 'Someone at your gym is filming a workout video right in front of the only free bench.', 'neutral', 0, 0, 0, 0, 'Video', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Gym Influencer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask politely', 'They move. They also tag you in the video as "a hater". You have 400 new followers. Most of them hate you.', 0, 0, 1, 3, 0),
    ('Do your workout in the background', 'You end up in the video doing a very serious squat. It gets 2 million views. You''re the meme.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 205. The Doctor's Appointment Hunt
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Doctor''s Appointment Hunt', 'You need a doctor''s appointment. The receptionist says "call back at 8am sharp". At 8:01 they''re all gone.', 'challenge', 0, 0, 0, 0, 'Stethoscope', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Doctor''s Appointment Hunt')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay for a private appointment', '$80. You see a doctor in an hour. It''s a cold. You feel silly and relieved.', 80, 0, 1, 4, 0),
    ('Try the pharmacy', '$12 of medicine and advice from a very wise pharmacist. Pharmacists are the real heroes.', 12, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 206. The Mystery Rash
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Mystery Rash', 'You have a mystery rash. It''s shaped like a map of the country. The internet says "see a doctor".', 'emergency', 0, 0, 0, 0, 'Bandage', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Mystery Rash')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('See a doctor', '$45. It''s an allergy to your new washing powder. Mystery solved. You switch back.', 45, 0, 1, 5, 0),
    ('Ignore it', 'It spreads to a second country. You see a doctor. Same answer, more stress.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 207. The Travel Pillow Debate
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Travel Pillow Debate', 'Your flight is 11 hours. Airport travel pillows are $30. You''re too proud.', 'neutral', 0, 0, 0, 0, 'Plane', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Travel Pillow Debate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy the pillow', '$30. You sleep for seven hours. You wake up with a crease on your face and a new respect for pillows.', 30, 0, 1, 4, 0),
    ('Use your hoodie', 'You lean on the window. You wake up with a stiff neck and the person next to you is asleep on you.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 208. Missed Flight
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Missed Flight', 'You missed your flight by four minutes because the security queue was a festival of liquids.', 'emergency', 0, 0, 0, 0, 'PlaneTakeoff', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Missed Flight')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay to change the flight', '$120. The next flight is in six hours. You explore the airport. You own a $15 bottle of water now.', 120, 0, 1, -3, 0),
    ('Take the bus instead', '$40 bus. Nine hours. You see the countryside, a cow and someone eating a whole chicken.', 40, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 209. The Hostel Roommate
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Hostel Roommate', 'You''re in a cheap hostel. Your roommate is a man named Sven who wears socks with sandals and snores like a motorbike.', 'neutral', 0, 0, 0, 0, 'BedDouble', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Hostel Roommate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy earplugs and make friends', '$4 earplugs. Sven turns out to be hilarious. You go on a day trip. You''re friends forever.', 4, 0, 1, 5, 0),
    ('Move to a hotel', '$90 of quiet. You miss Sven a bit. Only a bit.', 90, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 210. The Language Barrier
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Language Barrier', 'You''re abroad and you ordered "chicken". The waiter brought you a whole fish with eyes.', 'neutral', 0, 0, 0, 0, 'Languages', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Language Barrier')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Eat the fish', 'It''s the best thing you''ve ever eaten. The fish looks at you. You look at the fish. Respect.', 0, 0, 1, 4, 0),
    ('Use the translation app', 'The app translates your request as "I am a chicken". The waiter laughs and brings the chicken.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 211. The Hair Dye Experiment
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Hair Dye Experiment', 'You bought a box of "pastel pink" hair dye. The result is "traffic cone orange".', 'challenge', 0, 0, 0, 0, 'Paintbrush', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Hair Dye Experiment')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go to a salon to fix it', '$110. You''re back to normal, mostly. The hairdresser keeps a photo of your orange hair "for training".', 110, 0, 1, 4, 0),
    ('Rock the orange', 'You''re now "the orange one". Three people ask where you got it done. You say "a box". They''re amazed.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 212. The Eyebrow Accident
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Eyebrow Accident', 'You tried to trim your eyebrows yourself. Now one is surprised and one is angry.', 'emergency', 0, 0, 0, 0, 'Scissors', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Eyebrow Accident')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Fill them in with a pencil', '$8 brow pencil. They look like twins again. Distant cousins, maybe.', 8, 0, 1, 2, 0),
    ('Wear a hat low', 'You wear a beanie for two weeks. In summer. People ask if you''re cold. You are not.', 0, 0, 2, -3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 213. The Neighbour's Wi-Fi
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Neighbour''s Wi-Fi', 'Your internet is down. Your neighbour''s Wi-Fi is called "Password Is Banana". And it is.', 'neutral', 0, 0, 0, 0, 'Wifi', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Neighbour''s Wi-Fi')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Use it, once', 'You check your emails and feel like a criminal. You leave a banana outside their door as thanks.', 0, 0, 1, 2, 0),
    ('Wait for your own internet', 'Two days of no internet. You read a book. It was actually nice. You''ll never admit it.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 214. Robot Vacuum
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Robot Vacuum', 'Your robot vacuum got stuck under the sofa again. It sounds sad. It has a name: Roberta.', 'neutral', 0, 0, 0, 0, 'Bot', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Robot Vacuum')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Free Roberta', 'You rescue her. She cleans the whole floor and then gets stuck again. She''s a very brave robot.', 0, 0, 1, 3, 0),
    ('Buy a better robot', '$220 for a smarter robot. It maps your flat and judges your cleaning habits.', 220, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 215. The Boda Boda Ride
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Boda Boda Ride', 'You''re late. A motorbike taxi offers to get you there in 10 minutes. The driver''s helmet looks like a salad bowl.', 'neutral', 0, 0, 0, 0, 'Bike', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Boda Boda Ride')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the ride', '$3. You arrive in 8 minutes with your heart in your mouth and your hair in a new style.', 3, 0, 1, 4, 0),
    ('Walk fast', 'You arrive 15 minutes late and sweaty. The meeting hadn''t started. It never does.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 216. The Matatu Playlist
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Matatu Playlist', 'Your bus has neon lights, a TV and a sound system louder than a nightclub. It''s 7am.', 'neutral', 0, 0, 0, 0, 'Bus', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Matatu Playlist')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Enjoy the vibe', 'You arrive at work dancing in your seat. You know a new song. You love public transport.', 0, 0, 1, 4, 0),
    ('Put your headphones in', 'Your headphones can''t compete. You hear two songs at once. It becomes jazz.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 217. The Mitumba Find
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Mitumba Find', 'At the second-hand market you found a designer jacket for $8. It still has the original tags.', 'opportunity', 0, 0, 0, 0, 'Shirt', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Mitumba Find')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy it', '$8. You wear it everywhere. People ask where it''s from. You say "Milan". It''s from the market.', 8, 0, 1, 6, 0),
    ('Haggle for $5', 'The seller gives you a long look, sighs and says "for you, $5". You''ve become a legend.', 5, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 218. Power Cut Movie Night
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Power Cut Movie Night', 'The power went out. Your phone is at 40%. It''s going to be a long night.', 'neutral', 0, 0, 0, 0, 'Zap', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Power Cut Movie Night')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Light candles and tell stories', 'You and your flatmates tell scary stories by candlelight. Best night in months. The power comes back. You''re disappointed.', 0, 0, 1, 5, 0),
    ('Sit in the car to charge your phone', 'You sit in the dark car for an hour. You charge 12%. Worth it?', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 219. The Fake Product Review
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Fake Product Review', 'A shop offered you a $10 voucher to leave a 5-star review of a kettle you haven''t used.', 'neutral', 0, 0, 0, 0, 'Star', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Fake Product Review')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Leave an honest review later', 'You use it first. It''s a good kettle. Four stars, honestly. The internet trusts you.', 0, 0, 1, 3, 0),
    ('Take the voucher', '$10 voucher. Your review says "life-changing kettle". It leaks on day three.', 0, 10, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 220. The Doorbell Camera
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Doorbell Camera', 'Your new doorbell camera caught a fox stealing a delivery. The video is very funny.', 'neutral', 0, 0, 0, 0, 'Camera', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Doorbell Camera')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Post the video', '80,000 views. The fox is famous. The parcel was socks. The fox has good taste.', 0, 0, 1, 5, 0),
    ('Report the missing parcel', 'You send the video to the shop. They send new socks and a laughing emoji.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 221. The Allergy Season
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Allergy Season', 'The pollen count is "very high". Your eyes look like you''ve been crying at a wedding for three days.', 'challenge', 0, 0, 0, 0, 'Flower', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Allergy Season')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy antihistamines', '$8. You can see again. You can smell flowers without wanting to destroy them.', 8, 0, 1, 4, 0),
    ('Tough it out', 'You sneeze 47 times in a meeting. Someone counted.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 222. The Weekend Lie-In
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Weekend Lie-In', 'It''s Saturday. You have no plans. Your body wants to sleep until noon.', 'opportunity', 0, 0, 0, 0, 'Bed', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Weekend Lie-In')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sleep in', 'You wake up at 11:47. You feel like a new person. A very relaxed new person.', 0, 0, 1, 6, 0),
    ('Get up early and be productive', 'By 10am you''ve cleaned, shopped and done laundry. You''re proud. You''re also asleep by 3pm.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 223. The Lost Umbrella
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Lost Umbrella', 'It''s raining. You''ve lost your fourth umbrella this year. The shop sells them for $15.', 'neutral', 0, 0, 0, 0, 'Umbrella', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Lost Umbrella')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a good umbrella', '$15. You''ll lose it by next month. But today, you''re dry and happy.', 15, 0, 1, 2, 0),
    ('Run between doorways', 'You arrive soaked. Your shoes squeak all day. You''re the squeaky shoes person now.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 224. Rawdogging the Flight
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Rawdogging the Flight', 'A new trend says real legends take a 9-hour flight with no films, no music and no phone. Just staring at the seat.', 'challenge', 0, 0, 0, 0, 'Plane', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Rawdogging the Flight')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Try it', 'Hour one: peace. Hour four: you''ve counted the ceiling dots. Hour nine: you''ve seen the face of God. And the trolley.', 0, 0, 1, -2, 0),
    ('Watch four films', 'You cry at an animated film about a sad robot. The person next to you passes you a tissue. Humanity.', 0, 0, 2, 4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 225. The Dance Trend Video
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Dance Trend Video', 'Your friends want to film the new viral dance. It has 47 moves. You know the first one.', 'neutral', 0, 0, 0, 0, 'Video', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Dance Trend Video')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Learn it properly', 'Two hours of practice. The video gets 30,000 views. You''re slightly off-beat in every frame. Iconic.', 0, 0, 1, 5, 0),
    ('Be the camera person', 'You film. You shout "one more take!" eleven times. You''re a director now.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 226. The Two-Minute Photo Prompt
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Two-Minute Photo Prompt', 'Your photo app just gave everyone two minutes to post a real, unfiltered picture. You''re on the toilet.', 'emergency', 0, 0, 0, 0, 'Camera', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Two-Minute Photo Prompt')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Post it anyway', 'You post a photo of your shoes and the floor tiles. Your friends love the honesty. One of them is also on the toilet.', 0, 0, 1, 4, 0),
    ('Post late', 'You post three hours later from a nice café. The app writes "3 hours late" on it. Everyone knows.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 227. Friendship Bracelet Trading
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Friendship Bracelet Trading', 'You got tickets to a huge pop star''s stadium tour. The fans are trading handmade friendship bracelets.', 'opportunity', 0, 0, 0, 0, 'Sparkles', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Friendship Bracelet Trading')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Make 30 bracelets', '$12 of beads. You trade all 30. You come home with bracelets up to your elbow and four new best friends.', 12, 0, 1, 7, 0),
    ('Go without bracelets', 'You''re given three anyway. The fans are kind. You cry during the slow song.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 228. The Viral Recipe Tortilla Wrap
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Viral Recipe Tortilla Wrap', 'The internet says you''ve been folding tortilla wraps wrong your whole life. There''s a new four-square fold.', 'neutral', 0, 0, 0, 0, 'ChefHat', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Viral Recipe Tortilla Wrap')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Try the new fold', '$3 of wraps. It works. Your whole life was a lie, but your lunch is perfect now.', 3, 0, 1, 4, 0),
    ('Keep wrapping your way', 'Your wraps leak like they always have. Tradition.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

commit;

-- ===========================================================================
-- Kenyan life events (same as migration 20261226000000_kenyan_life_events.sql)
-- ===========================================================================
-- =============================================================================
-- 30 Kenyan life events (written in scripts/events/new/*.txt; generated by
-- scripts/events/build_new_events.py). Live as soon as this runs.
-- Needs the "requires" column (migration 20261220000000_life_event_review.sql).
-- Safe to re-run: events are skipped by title.
-- =============================================================================

begin;

-- 1. The HELB Repayment Letter
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The HELB Repayment Letter', 'A letter from HELB: your grace period is over, and repayments start next month, job or no job.', 'challenge', 0, 0, 0, 0, 'GraduationCap', true, 'student_loan'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The HELB Repayment Letter')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call them and agree a plan', 'Twenty minutes on hold, then a monthly amount you can actually manage. The letter stops being scary.', 0, 0, 1, 4, 0),
    ('Ignore it for now', 'More letters come, and each one adds a penalty. Ignoring the loan doesn''t pause it. It makes it bigger.', 0, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 2. The HELB Clearance Certificate
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The HELB Clearance Certificate', 'A government job offer needs your HELB clearance certificate by Friday. Your account says you''re behind on payments.', 'challenge', 0, 0, 0, 0, 'FileCheck', true, 'student_loan'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The HELB Clearance Certificate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Clear the arrears now', '$180 from your savings, the certificate on Thursday and a start date on Monday. Worth every cent.', 180, 0, 1, 6, 0),
    ('Ask them to wait', 'They can''t wait. The offer goes to the next person on the list, whose HELB is up to date.', 0, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 3. The Payslip Deduction
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Payslip Deduction', 'HELB repayments now come straight off your salary. This month''s payslip is $60 lighter than the last one.', 'neutral', 0, 0, 0, 0, 'Receipt', true, 'student_loan'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Payslip Deduction')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Adjust your budget', 'One less takeaway a week and the gap closes. The loan shrinks every month without you lifting a finger.', 0, 0, 1, 3, 0),
    ('Complain to everyone', 'Half your colleagues have the same deduction. You start a support group. The deduction stays.', 0, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 4. Your Sibling's HELB Form
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Sibling''s HELB Form', 'Your younger brother is applying for HELB, and the online form wants documents he''s never heard of. He''s called you four times.', 'opportunity', 0, 0, 0, 0, 'ClipboardList', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Sibling''s HELB Form')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sit with him and do it properly', 'Two hours, three scanned documents and one submitted form. Your mum calls you "the responsible one" on the family group.', 0, 0, 1, 5, 0),
    ('Send him to a cyber', '$5 to the cyber attendant, who picks the wrong course code. Fixing it takes a week of phone calls.', 5, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 5. The Bedsitter Near Campus
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Bedsitter Near Campus', 'A bedsitter near the university costs half your rent. The students who had it moved out for the long holiday.', 'opportunity', 0, 0, 0, 0, 'Home', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Bedsitter Near Campus')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Move there', '$60 for a pickup and a long Saturday. Your rent drops by $70 a month. The music next door is loud only on weekends. Mostly.', 60, 0, 1, 3, 70),
    ('Stay where you are', 'You keep your place and your peace. When the students come back, the bedsitter is taken in a day.', 0, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 6. Two Months' Deposit
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Two Months'' Deposit', 'You found a great one-bedroom, but the landlord wants two months'' deposit plus this month''s rent, all upfront.', 'challenge', 0, 0, 0, 0, 'Key', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Two Months'' Deposit')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it from your savings', 'You''re in, and you owe nobody. The deposit is still your money: keep the receipt so you get it back when you move out.', 0, 0, 1, 4, 0),
    ('Borrow it from a loan app', 'You get the house, plus a $45 fee for a 30-day loan. That''s an interest rate a bank would be ashamed of.', 45, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 7. The Caretaker's Side Deal
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Caretaker''s Side Deal', 'The caretaker says you can have the empty house before it''s advertised, for a small "appreciation" of $30.', 'challenge', 0, 0, 0, 0, 'KeyRound', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Caretaker''s Side Deal')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay the appreciation', 'You pay. The house goes to someone who appreciated more. The caretaker no longer remembers your name.', 30, 0, 1, -3, 0),
    ('Call the landlord directly', 'The landlord knew nothing about the fee. The house is yours at the advertised rent, with a proper receipt.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 8. Water Rationing Week
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Water Rationing Week', 'The taps have been dry for four days. The water vendor''s price has doubled since Monday.', 'emergency', 0, 0, 0, 0, 'Droplets', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Water Rationing Week')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy jerrycans from the vendor', '$20 of water carried up three floors. You shower like it''s a luxury, because this week it is.', 20, 0, 1, 2, 0),
    ('Share a storage tank with your neighbours', '$40 for your share of a tank. Next time the taps go dry, your floor has water for a week.', 40, 0, 2, 5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 9. The Tokens Ran Out
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Tokens Ran Out', 'Your prepaid electricity ran out at 9pm, halfway through cooking, and your mobile money balance is zero.', 'emergency', 0, 0, 0, 0, 'Zap', true, 'rental'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Tokens Ran Out')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy tokens on your line''s overdraft', 'The lights come back in seconds. So does a daily fee, which you keep paying until you top up.', 3, 0, 1, 1, 0),
    ('Finish cooking on a neighbour''s gas', 'Dinner by candlelight on borrowed gas. Romantic, if you squint. You buy tokens tomorrow, with no fee.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 10. The Chama Contribution
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Chama Contribution', 'It''s the 5th, chama contributions are due today, and you''re $40 short after a heavy weekend.', 'challenge', 0, 0, 0, 0, 'Coins', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Chama Contribution')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay late and take the fine', 'You pay on the 8th, plus the $10 late fine. The treasurer''s reminder had three exclamation marks.', 10, 0, 1, -2, 0),
    ('Cancel this weekend''s plans', 'You pay on time and stay in on Saturday. The group chat puts a 👏 next to your name.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 11. Your Chama Payout
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Your Chama Payout', 'It''s your turn in the chama merry-go-round. $600 lands on your phone: a year of your own contributions, all at once.', 'opportunity', 0, 0, 0, 0, 'HandCoins', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Chama Payout')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep it saved', 'It goes straight to your emergency fund. The chama did its job: it made you save when you wouldn''t have.', 0, 0, 1, 5, 0),
    ('Finally buy the new phone', '$450 on a phone. It''s lovely. Next month you''re paying in again, with only a better camera to show for the year.', 450, 0, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 12. The Chama Plot Deal
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Chama Plot Deal', 'Your chama wants to buy a plot outside town for $2,000. Your share is $200, and the seller wants payment this week.', 'opportunity', 0, 0, 0, 0, 'Map', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Chama Plot Deal')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Insist on a land search first', 'The search shows the "seller" doesn''t own the plot. The chama keeps its money and buys a genuine plot a few months later.', 0, 0, 1, 5, 0),
    ('Pay your share now', 'The seller stops picking up. The plot belonged to someone else all along. Your chama now has a lawyer.', 200, 0, 2, -6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 13. The Treasurer Went Quiet
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Treasurer Went Quiet', 'Your chama''s treasurer hasn''t shared a bank statement in three months and keeps blaming "network issues".', 'emergency', 0, 0, 0, 0, 'AlertTriangle', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Treasurer Went Quiet')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ask for the statement in the group', 'It''s awkward. The statement appears the next day, a "small mistake" gets corrected, and withdrawals now need two signatures.', 0, 0, 1, 3, 0),
    ('Trust them, they''re family', 'Your next payout arrives $50 short. The treasurer has a new phone.', 50, 0, 2, -5, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 14. The SACCO Loan
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The SACCO Loan', 'Your SACCO will lend you three times your savings at 12% a year. You''ve saved $400 there.', 'opportunity', 0, 0, 0, 0, 'Landmark', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The SACCO Loan')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Borrow to stock a small business', 'You and your cousin open a small cereals shop. After the loan repayments, it brings in about $40 a month.', 0, 0, 1, 3, 40),
    ('Keep saving instead', 'No debt for now. Your savings keep growing, and next year you can borrow even more if you need to.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 15. The Guarantor Request
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Guarantor Request', 'A colleague asks you to guarantee their SACCO loan. "It''s just a signature. You''ll never hear about it again."', 'challenge', 0, 0, 0, 0, 'UserCheck', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Guarantor Request')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Sign it', 'They stop paying after three months. The SACCO takes $150 from your savings to cover it. You hear about it a lot.', 150, 0, 1, -6, 0),
    ('Say no kindly', 'They''re cold for a week, then find another guarantor. You sleep fine.', 0, 0, 2, -1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 16. The SACCO Dividend
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The SACCO Dividend', 'Your SACCO just paid this year''s dividend on your shares: $45.', 'opportunity', 0, 0, 0, 0, 'PiggyBank', true, 'job'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The SACCO Dividend')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Add it to your savings', 'Bigger savings, bigger loan limit, same fair interest rate. Future you is pleased.', 0, 45, 1, 4, 0),
    ('Spend it on nyama choma', 'One long Saturday afternoon with friends and a lot of meat. Honestly, worth it.', 45, 45, 2, 6, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 17. The Sure Odds Tipster
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Sure Odds Tipster', 'A tipster on Telegram promises "100% sure odds" for $10 a day. Their profile shows a car and a lot of champagne.', 'challenge', 0, 0, 0, 0, 'Dice5', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Sure Odds Tipster')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay for three days of tips', '$30 for tips, and two of the three lose. The car was a rental. So, it turns out, were the wins.', 30, 0, 1, -5, 0),
    ('Block them', 'If the odds were sure, they wouldn''t need your $10. You keep your money and your weekend.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 18. The 20-Game Multibet
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The 20-Game Multibet', 'Your friend shows you a $2 multibet that pays $5,000 if all 20 matches go right. "It''s only two dollars."', 'challenge', 0, 0, 0, 0, 'Trophy', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The 20-Game Multibet')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Place it', 'Match 19 ends in a draw. You were one game from rich, which is exactly how the betting app wants you to feel every week.', 2, 0, 1, -2, 0),
    ('Keep your $2', 'Even at 50-50 a game, getting all 20 right is about one in a million. You buy a soda instead. That one''s guaranteed.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 19. The Free Bet Text
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Free Bet Text', 'A betting app texts you: "Here''s a $5 FREE bet! Deposit now to unlock it." You''ve never signed up.', 'challenge', 0, 0, 0, 0, 'Gift', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Free Bet Text')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Deposit and claim it', 'You deposit $20 to unlock $5. Both are gone by Sunday, and the texts now come daily.', 20, 0, 1, -4, 0),
    ('Reply STOP', 'The texts stop. The free bet was never free. It was bait for your deposit.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 20. Chasing Losses
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Chasing Losses', 'You lost $30 betting on Saturday. On Sunday morning, a voice in your head says, "Just win it back."', 'emergency', 0, 0, 0, 0, 'TrendingDown', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Chasing Losses')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bet another $30', 'You lose that too. $60 gone in two days. Chasing losses is the oldest trap in betting, and it works every time.', 30, 0, 1, -7, 0),
    ('Delete the app for a month', 'Sunday is boring. On Monday you still have the $30 you''d have lost. Boring is cheap.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 21. The Jackpot Winner
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Jackpot Winner', 'Someone from your estate won a $150,000 jackpot. Suddenly everyone on your street has a betting account.', 'neutral', 0, 0, 0, 0, 'Megaphone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Jackpot Winner')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Open one too', '$15 gone in your first week. Nobody talks about the thousands of people whose bets paid for that jackpot.', 15, 0, 1, -2, 0),
    ('Watch from the side', 'The winner is on TV. The thousands who lost are not. Your money stays out of the pot.', 0, 0, 2, 2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 22. The Overdraft on Your Line
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Overdraft on Your Line', 'Your phone line now lets payments go through even when your balance is zero. It feels like free money.', 'challenge', 0, 0, 0, 0, 'Smartphone', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Overdraft on Your Line')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Use it for small things', 'Airtime, lunch, a ride home. Each one is small and each one has a daily fee. By month-end you''ve paid $12 to borrow $40.', 12, 0, 1, -3, 0),
    ('Opt out of it', 'Some days you can''t pay for lunch, so you pack lunch. Nobody charges a daily fee for that.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 23. The Instant Loan App
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Instant Loan App', 'An app offers $50 in five minutes, no paperwork. It just needs access to your contacts.', 'challenge', 0, 0, 0, 0, 'Download', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Instant Loan App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the loan', '$50 now, $65 due in 30 days: 30% interest for one month. The app now has every number in your phone.', 15, 0, 1, -4, 0),
    ('Close the app', 'A lender that wants your contacts plans to use them. You keep your money and your friends'' numbers private.', 0, 0, 2, 3, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 24. Borrowing to Repay
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Borrowing to Repay', 'Your loan app wants $65 tomorrow. A second loan app is offering you $70 today.', 'emergency', 0, 0, 0, 0, 'RefreshCw', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Borrowing to Repay')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Borrow from the second app', 'You repay the first app with the second. Next month you owe $90 and two apps call daily. This is how the spiral works.', 25, 0, 1, -7, 0),
    ('Ask the first lender for more time', 'They add a $10 late fee but give you two more weeks. One debt, one fee and a way out.', 10, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 25. The Debt Collector Called Your Mum
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Debt Collector Called Your Mum', 'A loan app you''re behind on has started calling the people in your contacts. Your mum got the first call.', 'emergency', 0, 0, 0, 0, 'PhoneCall', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Debt Collector Called Your Mum')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it off and explain', '$70 to clear it, then a very long call with your mum. It''s over, and you delete every loan app on your phone.', 70, 0, 1, -3, 0),
    ('Change your number', 'The calls continue, to your mum, your boss and your old classmates. The debt keeps growing, and you get listed with the credit bureau.', 0, 0, 2, -8, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 26. The CRB Listing
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The CRB Listing', 'Your bank turned down a small loan. The reason: $8 you never repaid to a loan app two years ago got you listed with a credit bureau.', 'emergency', 0, 0, 0, 0, 'ShieldAlert', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The CRB Listing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it and get a clearance certificate', '$8 to clear the debt, $5 for the certificate, and your record is clean again. Small debts have long memories.', 13, 0, 1, 4, 0),
    ('Argue that it''s only $8', 'The bureau doesn''t care how small it is. Neither does the bank. The loan stays refused.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 27. Black Tax
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'Black Tax', 'It''s payday, and your mum has sent a list: your sister''s school fees, a new roof and "something small for your grandmother".', 'challenge', 0, 0, 0, 0, 'HeartHandshake', true, 'payday'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Black Tax')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send a set amount you can afford', 'You send $80 and explain that''s what you can manage each month. It''s a hard conversation. It''s also a plan.', 80, 0, 1, 2, 0),
    ('Send everything on the list', '$250. Everyone at home is happy. Your rent, due next week, is not.', 250, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 28. The Hospital Harambee
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Hospital Harambee', 'A friend''s dad is in hospital and the bill grows every day. There''s a harambee in the WhatsApp group, with names and amounts posted.', 'emergency', 0, 0, 0, 0, 'Hospital', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Hospital Harambee')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Contribute $20', 'Your name goes on the list. Two weeks later the bill is paid, and the family thanks everyone by name.', 20, 0, 1, 5, 0),
    ('Send something on payday', 'Payday comes, and you forget. Your friend doesn''t.', 0, 0, 2, -4, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 29. The Ruracio Committee
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires)
    SELECT 'The Ruracio Committee', 'Your cousin''s ruracio is next month, and the family committee has set your contribution at $100.', 'challenge', 0, 0, 0, 0, 'Users', true, null
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Ruracio Committee')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it in two parts', '$50 now and $50 next month. You turn up in the matching family outfit and leave with goat meat. Family duty, budgeted.', 100, 0, 1, 3, 0),
    ('Give $20 and help organise', 'You can only spare $20, so you sort out the tents and the chairs instead. An auntie still mentions the $20.', 20, 0, 2, 1, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

-- 30. Upcountry for Christmas
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, requires, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Upcountry for Christmas', 'Bus fares out of town have doubled for Christmas, and everyone at home expects gifts from "the one who lives in the city".', 'challenge', 0, 0, 0, 0, 'Bus', true, null, '12-10', '12-31', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Upcountry for Christmas')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Go home with gifts', '$120 on fares and gifts. Your grandmother cries. So does your bank balance. January is coming.', 120, 0, 1, 6, 0),
    ('Visit in January instead', 'Normal fares, $30 and a quiet visit. You miss the big family Christmas and hear about it all year.', 30, 0, 2, -2, 0)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income);

commit;
