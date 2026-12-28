-- =============================================================================
-- Fixes to the money events (20270117000000_money_events.sql): 55 corrected, 7 near-repeats switched off
-- and 7 new ones in their place. Run after 20270117000000. Live as soon as this runs. Safe to re-run.
-- Don't run 20270117000000 again after this: it would bring the old wording back.
-- Generated from scripts/events/story/20_money.txt.
-- =============================================================================

begin;

-- Too close to events already in the game: no longer dealt (kept, so players' history still reads).
UPDATE life_events SET is_active = false WHERE title IN ('The Kids'' School Shoes', 'The Loan App Pop-Up', 'The $35 Fee for Going $2 Over', 'Your First Dividend', 'The Pension Match', 'The Extended Warranty', 'The Family Group Chat');

-- Two choices that said "sell" but sold nothing.
UPDATE life_event_choices c SET choice_label = 'Nearly sell everything'
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Portfolio Is Red' AND c.choice_label = 'Sell everything';
UPDATE life_event_choices c SET choice_label = 'Get ready to sell'
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Record High' AND c.choice_label = 'Sell and wait for the crash';

-- 1. The Extra $100
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Extra $100', 'Bills are paid and there''s $100 left over this month. It''s just sitting there.', 'opportunity', 0, 0, 0, 0, 'PiggyBank', true, '["debt","employed","payday","balance>=100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Extra $100')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Throw it at your debt', '$100 off what you owe. Small, but it''s the kind of small that adds up.', 0, 0, 1, 2, 0, '[{"act":"pay_debt","n":100}]'::jsonb),
    ('Keep it as a cushion', 'You keep it. A cushion is nice too.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Bills are paid and there''s $100 left over this month. It''s just sitting there.', event_type = 'opportunity', icon_name = 'PiggyBank', conditions = '["debt","employed","payday","balance>=100"]'::jsonb, major = false WHERE title = 'The Extra $100';
UPDATE life_event_choices c SET outcome_description = '$100 off what you owe. Small, but it''s the kind of small that adds up.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"pay_debt","n":100}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Extra $100' AND c.choice_label = 'Throw it at your debt';
UPDATE life_event_choices c SET outcome_description = 'You keep it. A cushion is nice too.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Extra $100' AND c.choice_label = 'Keep it as a cushion';

-- 2. Avalanche or Snowball?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Avalanche or Snowball?', 'Jordan says pay your smallest debt first. Your uncle says pay the dearest first. They''re shouting about it in the family group chat.', 'neutral', 0, 0, 0, 0, 'Layers', true, '["debt","debts:2","balance>=50"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Avalanche or Snowball?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay the dearest first', 'The maths wins. You put an extra $50 on the debt with the highest rate.', 0, 0, 1, 1, 0, '[{"act":"pay_debt","n":50},{"flag":"debt_plan","w":26}]'::jsonb),
    ('Pay the smallest first', 'The joy wins. Your smallest debt goes to the front of the queue. You''re already planning its leaving party.', 0, 0, 2, 3, 0, '[{"flag":"debt_plan","w":26}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Jordan says pay your smallest debt first. Your uncle says pay the dearest first. They''re shouting about it in the family group chat.', event_type = 'neutral', icon_name = 'Layers', conditions = '["debt","debts:2","balance>=50"]'::jsonb, major = false WHERE title = 'Avalanche or Snowball?';
UPDATE life_event_choices c SET outcome_description = 'The maths wins. You put an extra $50 on the debt with the highest rate.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"act":"pay_debt","n":50},{"flag":"debt_plan","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Avalanche or Snowball?' AND c.choice_label = 'Pay the dearest first';
UPDATE life_event_choices c SET outcome_description = 'The joy wins. Your smallest debt goes to the front of the queue. You''re already planning its leaving party.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"flag":"debt_plan","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Avalanche or Snowball?' AND c.choice_label = 'Pay the smallest first';

-- 3. The 0% Transfer Card
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The 0% Transfer Card', 'A bank offers 0% interest for a year if you move what you owe over. There''s a 3% fee.', 'opportunity', 0, 0, 0, 0, 'CreditCard', true, '["debt","credit>=620"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The 0% Transfer Card')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Move it over', 'The $30 fee stings. The $90 of interest you won''t be charged this year stays with you.', 30, 0, 1, 2, 0, '[{"cash":90},{"m":"credit","d":-3},{"flag":"zero_interest","w":52},{"then":"Before the 0% Ends","w":46}]'::jsonb),
    ('Leave it where it is', 'You leave it. The interest keeps ticking.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A bank offers 0% interest for a year if you move what you owe over. There''s a 3% fee.', event_type = 'opportunity', icon_name = 'CreditCard', conditions = '["debt","credit>=620"]'::jsonb, major = false WHERE title = 'The 0% Transfer Card';
UPDATE life_event_choices c SET outcome_description = 'The $30 fee stings. The $90 of interest you won''t be charged this year stays with you.', cost = 30, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"cash":90},{"m":"credit","d":-3},{"flag":"zero_interest","w":52},{"then":"Before the 0% Ends","w":46}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The 0% Transfer Card' AND c.choice_label = 'Move it over';
UPDATE life_event_choices c SET outcome_description = 'You leave it. The interest keeps ticking.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The 0% Transfer Card' AND c.choice_label = 'Leave it where it is';

-- 4. Your Debt-Free Date
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Your Debt-Free Date', 'You work out when you''ll be debt-free at this rate. Four years from now.', 'neutral', 0, 0, 0, 0, 'Calendar', true, '["debt","balance>=50"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Debt-Free Date')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Find $50 more a month', 'You cancel two subscriptions and cook more. The date jumps nine months closer.', 0, 0, 1, 1, 0, '[{"act":"pay_debt","n":50},{"flag":"debt_plan","w":26},{"then":"Halfway There","w":24}]'::jsonb),
    ('Close the calculator', 'Four years. You close the calculator and open a snack.', 0, 0, 2, -2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You work out when you''ll be debt-free at this rate. Four years from now.', event_type = 'neutral', icon_name = 'Calendar', conditions = '["debt","balance>=50"]'::jsonb, major = false WHERE title = 'Your Debt-Free Date';
UPDATE life_event_choices c SET outcome_description = 'You cancel two subscriptions and cook more. The date jumps nine months closer.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"act":"pay_debt","n":50},{"flag":"debt_plan","w":26},{"then":"Halfway There","w":24}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Debt-Free Date' AND c.choice_label = 'Find $50 more a month';
UPDATE life_event_choices c SET outcome_description = 'Four years. You close the calculator and open a snack.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Debt-Free Date' AND c.choice_label = 'Close the calculator';

-- 5. The Loan to Pay Off Loans
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Loan to Pay Off Loans', 'A loan app offers to "clear all your debts" with one new loan. The small print says 9% a month.', 'challenge', 0, 0, 0, 0, 'HandCoins', true, '["debt"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Loan to Pay Off Loans')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Say no', '9% a month is over 100% a year. You close the app.', 0, 0, 1, 1, 0, null::jsonb),
    ('Take it', 'You take it. Fees and "processing" eat the lot. You still owe everything you owed before, and now you owe the app too.', 0, 0, 2, -2, 0, '[{"act":"debt","n":250,"rate":108,"months":6,"name":"Loan app"},{"m":"credit","d":-5}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A loan app offers to "clear all your debts" with one new loan. The small print says 9% a month.', event_type = 'challenge', icon_name = 'HandCoins', conditions = '["debt"]'::jsonb, major = false WHERE title = 'The Loan to Pay Off Loans';
UPDATE life_event_choices c SET outcome_description = '9% a month is over 100% a year. You close the app.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Loan to Pay Off Loans' AND c.choice_label = 'Say no';
UPDATE life_event_choices c SET outcome_description = 'You take it. Fees and "processing" eat the lot. You still owe everything you owed before, and now you owe the app too.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = '[{"act":"debt","n":250,"rate":108,"months":6,"name":"Loan app"},{"m":"credit","d":-5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Loan to Pay Off Loans' AND c.choice_label = 'Take it';

-- 6. Money Talk on a Second Date
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Money Talk on a Second Date', 'Your date asks, out of nowhere, how you are "with money".', 'neutral', 0, 0, 0, 0, 'Heart', true, '["debt","single"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Money Talk on a Second Date')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Be honest about the debt', 'You tell the truth.', 0, 0, 1, 2, 0, '[{"chance":0.6,"do":[{"say":"They owe money too. You swap tips for an hour."}],"else":[{"say":"They go a bit quiet. No third date. That''s fine."}]}]'::jsonb),
    ('Change the subject', 'You talk about films instead.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your date asks, out of nowhere, how you are "with money".', event_type = 'neutral', icon_name = 'Heart', conditions = '["debt","single"]'::jsonb, major = false WHERE title = 'Money Talk on a Second Date';
UPDATE life_event_choices c SET outcome_description = 'You tell the truth.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"chance":0.6,"do":[{"say":"They owe money too. You swap tips for an hour."}],"else":[{"say":"They go a bit quiet. No third date. That''s fine."}]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Money Talk on a Second Date' AND c.choice_label = 'Be honest about the debt';
UPDATE life_event_choices c SET outcome_description = 'You talk about films instead.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Money Talk on a Second Date' AND c.choice_label = 'Change the subject';

-- 7. The Holiday Pay Cheque
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Holiday Pay Cheque', 'An old employer finally sends $500 of holiday pay they owed you.', 'opportunity', 0, 0, 0, 0, 'Gift', true, '["debt"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Holiday Pay Cheque')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Put all of it on the debt', 'All $500, straight off what you owe.', 0, 0, 1, 2, 0, '[{"cash":500},{"act":"pay_debt","n":500}]'::jsonb),
    ('Half on the debt, half for you', '$250 off the debt, $250 in your pocket for a nice weekend.', 0, 0, 2, 4, 0, '[{"cash":500},{"act":"pay_debt","n":250}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'An old employer finally sends $500 of holiday pay they owed you.', event_type = 'opportunity', icon_name = 'Gift', conditions = '["debt"]'::jsonb, major = false WHERE title = 'The Holiday Pay Cheque';
UPDATE life_event_choices c SET outcome_description = 'All $500, straight off what you owe.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"cash":500},{"act":"pay_debt","n":500}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Holiday Pay Cheque' AND c.choice_label = 'Put all of it on the debt';
UPDATE life_event_choices c SET outcome_description = '$250 off the debt, $250 in your pocket for a nice weekend.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0, effects = '[{"cash":500},{"act":"pay_debt","n":250}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Holiday Pay Cheque' AND c.choice_label = 'Half on the debt, half for you';

-- 8. Thirty Days, No Spending
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Thirty Days, No Spending', 'A no-spend month: only bills and food. Everything you save goes to your debt.', 'challenge', 0, 0, 0, 0, 'Lock', true, '["debt","balance>=200"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Thirty Days, No Spending')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do it', 'Thirty days of no takeaways, no shopping and lots of walks.', 0, 0, 1, -2, 0, '[{"chance":0.6,"do":[{"act":"pay_debt","n":200},{"say":"You make it. $200 goes to your debt."}],"else":[{"act":"pay_debt","n":80},{"say":"You crack on day 19, but still put $80 toward it."}]}]'::jsonb),
    ('Not this month', 'Maybe next month.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A no-spend month: only bills and food. Everything you save goes to your debt.', event_type = 'challenge', icon_name = 'Lock', conditions = '["debt","balance>=200"]'::jsonb, major = false WHERE title = 'Thirty Days, No Spending';
UPDATE life_event_choices c SET outcome_description = 'Thirty days of no takeaways, no shopping and lots of walks.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = '[{"chance":0.6,"do":[{"act":"pay_debt","n":200},{"say":"You make it. $200 goes to your debt."}],"else":[{"act":"pay_debt","n":80},{"say":"You crack on day 19, but still put $80 toward it."}]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Thirty Days, No Spending' AND c.choice_label = 'Do it';
UPDATE life_event_choices c SET outcome_description = 'Maybe next month.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Thirty Days, No Spending' AND c.choice_label = 'Not this month';

-- 9. A Year of Interest
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'A Year of Interest', 'Your yearly statement says you paid $640 in interest. Not off the debt. Just interest.', 'neutral', 0, 0, 0, 0, 'Receipt', true, '["debt","balance>=50"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A Year of Interest')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Make a plan to stop paying it', 'You list your debts and put $50 extra on the worst one.', 0, 0, 1, 1, 0, '[{"flag":"debt_plan","w":26},{"act":"pay_debt","n":50},{"then":"One Debt Nearly Gone","w":20}]'::jsonb),
    ('Look away', 'You look away. $640 doesn''t.', 0, 0, 2, -2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your yearly statement says you paid $640 in interest. Not off the debt. Just interest.', event_type = 'neutral', icon_name = 'Receipt', conditions = '["debt","balance>=50"]'::jsonb, major = false WHERE title = 'A Year of Interest';
UPDATE life_event_choices c SET outcome_description = 'You list your debts and put $50 extra on the worst one.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"flag":"debt_plan","w":26},{"act":"pay_debt","n":50},{"then":"One Debt Nearly Gone","w":20}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'A Year of Interest' AND c.choice_label = 'Make a plan to stop paying it';
UPDATE life_event_choices c SET outcome_description = 'You look away. $640 doesn''t.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'A Year of Interest' AND c.choice_label = 'Look away';

-- 10. Mum Offers a Loan
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Mum Offers a Loan', 'Your mum offers to lend you $400 at no interest to put toward your most expensive debt.', 'opportunity', 0, 0, 0, 0, 'HandHeart', true, '["debt"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Mum Offers a Loan')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Accept, and pay her back monthly', '$400 of expensive debt becomes $400 owed to Mum. She charges hugs, not interest.', 0, 0, 1, 2, 0, '[{"act":"borrow","n":400,"rate":0,"months":10,"name":"Loan from Mum"},{"act":"pay_debt","n":400},{"m":"mom","d":3}]'::jsonb),
    ('Keep family out of it', 'You thank her and say no.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your mum offers to lend you $400 at no interest to put toward your most expensive debt.', event_type = 'opportunity', icon_name = 'HandHeart', conditions = '["debt"]'::jsonb, major = false WHERE title = 'Mum Offers a Loan';
UPDATE life_event_choices c SET outcome_description = '$400 of expensive debt becomes $400 owed to Mum. She charges hugs, not interest.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"borrow","n":400,"rate":0,"months":10,"name":"Loan from Mum"},{"act":"pay_debt","n":400},{"m":"mom","d":3}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Mum Offers a Loan' AND c.choice_label = 'Accept, and pay her back monthly';
UPDATE life_event_choices c SET outcome_description = 'You thank her and say no.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Mum Offers a Loan' AND c.choice_label = 'Keep family out of it';

-- 11. Adding It All Up
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Adding It All Up', 'You add up every debt for the first time, all on one page. It''s more than you thought.', 'emergency', 0, 0, 0, 0, 'Calculator', true, '["debt","debts:2"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Adding It All Up')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Write it all down with a plan', 'It''s scary on paper. It''s also finally clear.', 0, 0, 1, -1, 0, '[{"flag":"debt_plan","w":26},{"then":"The Plan Is Working","w":16}]'::jsonb),
    ('Stop adding', 'You stop at the second one.', 0, 0, 2, -3, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You add up every debt for the first time, all on one page. It''s more than you thought.', event_type = 'emergency', icon_name = 'Calculator', conditions = '["debt","debts:2"]'::jsonb, major = false WHERE title = 'Adding It All Up';
UPDATE life_event_choices c SET outcome_description = 'It''s scary on paper. It''s also finally clear.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = '[{"flag":"debt_plan","w":26},{"then":"The Plan Is Working","w":16}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Adding It All Up' AND c.choice_label = 'Write it all down with a plan';
UPDATE life_event_choices c SET outcome_description = 'You stop at the second one.', cost = 0, benefit = 0, impact_sanity = -3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Adding It All Up' AND c.choice_label = 'Stop adding';

-- 12. Halfway There
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Halfway There', 'You''re halfway through your debt plan. Jordan wants to celebrate.', 'neutral', 0, 0, 0, 0, 'PartyPopper', true, '["followup","debt","flag:debt_plan"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Halfway There')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Cheap celebration at home', 'Snacks, a film and a tiny cake that says "HALF".', 15, 0, 1, 4, 0, '[{"m":"bestie","d":3}]'::jsonb),
    ('Big night out', 'A great night. Your plan is a bit less halfway now.', 120, 0, 2, 5, 0, '[{"m":"bestie","d":4}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You''re halfway through your debt plan. Jordan wants to celebrate.', event_type = 'neutral', icon_name = 'PartyPopper', conditions = '["followup","debt","flag:debt_plan"]'::jsonb, major = false WHERE title = 'Halfway There';
UPDATE life_event_choices c SET outcome_description = 'Snacks, a film and a tiny cake that says "HALF".', cost = 15, benefit = 0, impact_sanity = 4, impact_income = 0, effects = '[{"m":"bestie","d":3}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Halfway There' AND c.choice_label = 'Cheap celebration at home';
UPDATE life_event_choices c SET outcome_description = 'A great night. Your plan is a bit less halfway now.', cost = 120, benefit = 0, impact_sanity = 5, impact_income = 0, effects = '[{"m":"bestie","d":4}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Halfway There' AND c.choice_label = 'Big night out';

-- 13. Cut Up the Card?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Cut Up the Card?', 'Jordan holds out scissors. "Cut up the card. Now."', 'neutral', 0, 0, 0, 0, 'CreditCard', true, '["debt","!student_loan"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Cut Up the Card?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Cut it up', 'Snip. It feels like a movie.', 0, 0, 1, 3, 0, '[{"flag":"card_cut","w":52}]'::jsonb),
    ('Keep it for emergencies', 'You keep it "for emergencies".', 0, 0, 2, 1, 0, '[{"chance":0.4,"do":[{"act":"debt","n":200,"rate":24,"months":12,"name":"Credit card"},{"say":"The emergency turns out to be shoes."}],"else":[]}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Jordan holds out scissors. "Cut up the card. Now."', event_type = 'neutral', icon_name = 'CreditCard', conditions = '["debt","!student_loan"]'::jsonb, major = false WHERE title = 'Cut Up the Card?';
UPDATE life_event_choices c SET outcome_description = 'Snip. It feels like a movie.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"flag":"card_cut","w":52}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Cut Up the Card?' AND c.choice_label = 'Cut it up';
UPDATE life_event_choices c SET outcome_description = 'You keep it "for emergencies".', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"chance":0.4,"do":[{"act":"debt","n":200,"rate":24,"months":12,"name":"Credit card"},{"say":"The emergency turns out to be shoes."}],"else":[]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Cut Up the Card?' AND c.choice_label = 'Keep it for emergencies';

-- 14. The Round-Up App
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Round-Up App', 'An app rounds up every purchase and sends the spare change to your debt.', 'opportunity', 0, 0, 0, 0, 'Smartphone', true, '["debt","balance>=40"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Round-Up App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Turn it on', '40 coffees later, $40 has gone off your debt without you noticing.', 0, 0, 1, 2, 0, '[{"act":"pay_debt","n":40},{"flag":"roundups","w":26}]'::jsonb),
    ('Skip it', 'Another app. No thanks.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'An app rounds up every purchase and sends the spare change to your debt.', event_type = 'opportunity', icon_name = 'Smartphone', conditions = '["debt","balance>=40"]'::jsonb, major = false WHERE title = 'The Round-Up App';
UPDATE life_event_choices c SET outcome_description = '40 coffees later, $40 has gone off your debt without you noticing.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"pay_debt","n":40},{"flag":"roundups","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Round-Up App' AND c.choice_label = 'Turn it on';
UPDATE life_event_choices c SET outcome_description = 'Another app. No thanks.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Round-Up App' AND c.choice_label = 'Skip it';

-- 15. The Payment Holiday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Payment Holiday', 'Your lender offers a "payment holiday": skip three months. The interest keeps growing.', 'challenge', 0, 0, 0, 0, 'Snowflake', true, '["debt"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Payment Holiday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the holiday', '$120 of payments stays in your pocket. $150 gets added to what you owe. That''s what a holiday costs.', 0, 0, 1, 3, 0, '[{"cash":120},{"act":"debt","n":150,"rate":0,"months":12,"name":"Payment holiday interest"}]'::jsonb),
    ('Keep paying', 'You keep paying. No surprises later.', 0, 0, 2, -1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your lender offers a "payment holiday": skip three months. The interest keeps growing.', event_type = 'challenge', icon_name = 'Snowflake', conditions = '["debt"]'::jsonb, major = false WHERE title = 'The Payment Holiday';
UPDATE life_event_choices c SET outcome_description = '$120 of payments stays in your pocket. $150 gets added to what you owe. That''s what a holiday costs.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"cash":120},{"act":"debt","n":150,"rate":0,"months":12,"name":"Payment holiday interest"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Payment Holiday' AND c.choice_label = 'Take the holiday';
UPDATE life_event_choices c SET outcome_description = 'You keep paying. No surprises later.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Payment Holiday' AND c.choice_label = 'Keep paying';

-- 16. One Debt Nearly Gone
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'One Debt Nearly Gone', 'One of your debts is almost cleared. One more push would finish it.', 'neutral', 0, 0, 0, 0, 'Trophy', true, '["followup","debt","flag:debt_plan","balance>=150"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'One Debt Nearly Gone')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Make the last push', 'You put $150 extra on it.', 0, 0, 1, 4, 0, '[{"act":"pay_debt","n":150}]'::jsonb),
    ('Slow and steady', 'It''ll be gone in a few months anyway.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'One of your debts is almost cleared. One more push would finish it.', event_type = 'neutral', icon_name = 'Trophy', conditions = '["followup","debt","flag:debt_plan","balance>=150"]'::jsonb, major = false WHERE title = 'One Debt Nearly Gone';
UPDATE life_event_choices c SET outcome_description = 'You put $150 extra on it.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0, effects = '[{"act":"pay_debt","n":150}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'One Debt Nearly Gone' AND c.choice_label = 'Make the last push';
UPDATE life_event_choices c SET outcome_description = 'It''ll be gone in a few months anyway.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'One Debt Nearly Gone' AND c.choice_label = 'Slow and steady';

-- 17. Christmas in Debt
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major, season_start, season_end, season_label, season_emoji, pack)
    SELECT 'Christmas in Debt', 'Your family expects gifts. You''re in debt and trying to get out.', 'challenge', 0, 0, 0, 0, 'Gift', true, '["debt"]'::jsonb, false, '12-01', '12-24', 'Festive season', '🎄', 'Festive season'
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Christmas in Debt')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Set a small budget and tell them', '"I''m paying off debt, so small gifts this year." Your mum says she''s proud.', 40, 0, 1, 2, 0, '[{"m":"mom","d":2}]'::jsonb),
    ('Put it all on credit', 'Big gifts, big smiles, big bill in January.', 0, 0, 2, 3, 0, '[{"act":"debt","n":300,"rate":24,"months":12,"name":"Christmas on credit"},{"m":"mom","d":4}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your family expects gifts. You''re in debt and trying to get out.', event_type = 'challenge', icon_name = 'Gift', conditions = '["debt"]'::jsonb, major = false, season_start = '12-01', season_end = '12-24', season_label = 'Festive season', season_emoji = '🎄', pack = 'Festive season' WHERE title = 'Christmas in Debt';
UPDATE life_event_choices c SET outcome_description = '"I''m paying off debt, so small gifts this year." Your mum says she''s proud.', cost = 40, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"m":"mom","d":2}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Christmas in Debt' AND c.choice_label = 'Set a small budget and tell them';
UPDATE life_event_choices c SET outcome_description = 'Big gifts, big smiles, big bill in January.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"debt","n":300,"rate":24,"months":12,"name":"Christmas on credit"},{"m":"mom","d":4}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Christmas in Debt' AND c.choice_label = 'Put it all on credit';

-- 18. Your Limit Went Up
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Your Limit Went Up', 'Your loan app just raised your limit. "Congratulations! You can now borrow $300 more!"', 'challenge', 0, 0, 0, 0, 'Smartphone', true, '["loan_app_debt"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Limit Went Up')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Ignore it', 'You ignore it. Congratulations to you.', 0, 0, 1, 1, 0, null::jsonb),
    ('Use it', 'You borrow it.', 0, 0, 2, 2, 0, '[{"act":"borrow","n":300,"rate":90,"months":3,"name":"Loan app"},{"m":"credit","d":-3}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your loan app just raised your limit. "Congratulations! You can now borrow $300 more!"', event_type = 'challenge', icon_name = 'Smartphone', conditions = '["loan_app_debt"]'::jsonb, major = false WHERE title = 'Your Limit Went Up';
UPDATE life_event_choices c SET outcome_description = 'You ignore it. Congratulations to you.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Limit Went Up' AND c.choice_label = 'Ignore it';
UPDATE life_event_choices c SET outcome_description = 'You borrow it.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"borrow","n":300,"rate":90,"months":3,"name":"Loan app"},{"m":"credit","d":-3}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Limit Went Up' AND c.choice_label = 'Use it';

-- 19. Three Days Till Payday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Three Days Till Payday', 'Three days to payday. Your account has almost nothing. Your fridge has an egg and some optimism.', 'challenge', 0, 0, 0, 0, 'Wallet', true, '["employed","balance<50"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Three Days Till Payday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Cook from the cupboard', 'Rice, an egg and a tin of beans. You call it a "bowl".', 0, 0, 1, -2, 0, null::jsonb),
    ('Borrow $50 from Jordan', 'Jordan sends it in a minute. "Pay me back whenever."', 0, 0, 2, 1, 0, '[{"act":"borrow","n":50,"rate":0,"months":1,"name":"Owed to Jordan"},{"m":"bestie","d":1}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Three days to payday. Your account has almost nothing. Your fridge has an egg and some optimism.', event_type = 'challenge', icon_name = 'Wallet', conditions = '["employed","balance<50"]'::jsonb, major = false WHERE title = 'Three Days Till Payday';
UPDATE life_event_choices c SET outcome_description = 'Rice, an egg and a tin of beans. You call it a "bowl".', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Three Days Till Payday' AND c.choice_label = 'Cook from the cupboard';
UPDATE life_event_choices c SET outcome_description = 'Jordan sends it in a minute. "Pay me back whenever."', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"act":"borrow","n":50,"rate":0,"months":1,"name":"Owed to Jordan"},{"m":"bestie","d":1}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Three Days Till Payday' AND c.choice_label = 'Borrow $50 from Jordan';

-- 20. The Gift Card in the Drawer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Gift Card in the Drawer', 'You find a $25 gift card from two birthdays ago. It runs out on Friday.', 'opportunity', 0, 0, 0, 0, 'Gift', true, '["balance<300"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Gift Card in the Drawer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do the food shop with it', 'The shop sells candles, socks and, thankfully, pasta. That''s $25 of food you didn''t have to pay for.', 0, 0, 1, 3, 0, '[{"cash":25}]'::jsonb),
    ('Sell it to a friend for $20', 'Your friend wants a candle. You want $20. Everybody wins by Friday.', 0, 20, 2, 2, 0, '[{"m":"friends","d":1}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You find a $25 gift card from two birthdays ago. It runs out on Friday.', event_type = 'opportunity', icon_name = 'Gift', conditions = '["balance<300"]'::jsonb, major = false WHERE title = 'The Gift Card in the Drawer';
UPDATE life_event_choices c SET outcome_description = 'The shop sells candles, socks and, thankfully, pasta. That''s $25 of food you didn''t have to pay for.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"cash":25}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Gift Card in the Drawer' AND c.choice_label = 'Do the food shop with it';
UPDATE life_event_choices c SET outcome_description = 'Your friend wants a candle. You want $20. Everybody wins by Friday.', cost = 0, benefit = 20, impact_sanity = 2, impact_income = 0, effects = '[{"m":"friends","d":1}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Gift Card in the Drawer' AND c.choice_label = 'Sell it to a friend for $20';

-- 21. Walk or Bus?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Walk or Bus?', 'The bus costs $2 each way. Work is a 50-minute walk.', 'neutral', 0, 0, 0, 0, 'Bus', true, '["employed","balance<300"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Walk or Bus?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Walk all week', 'Ten walks. Great legs, $20 saved, lots of podcasts.', 0, 0, 1, 2, 0, null::jsonb),
    ('Take the bus', 'You take the bus. Time is money too.', 20, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'The bus costs $2 each way. Work is a 50-minute walk.', event_type = 'neutral', icon_name = 'Bus', conditions = '["employed","balance<300"]'::jsonb, major = false WHERE title = 'Walk or Bus?';
UPDATE life_event_choices c SET outcome_description = 'Ten walks. Great legs, $20 saved, lots of podcasts.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Walk or Bus?' AND c.choice_label = 'Walk all week';
UPDATE life_event_choices c SET outcome_description = 'You take the bus. Time is money too.', cost = 20, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Walk or Bus?' AND c.choice_label = 'Take the bus';

-- 22. The Rent Is $80 Short
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Rent Is $80 Short', 'Rent is due Friday and you''re $80 short.', 'emergency', 0, 0, 0, 0, 'Home', true, '["balance<80","rental"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Rent Is $80 Short')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call the landlord before Friday', 'You call first and offer to pay the rest on payday.', 0, 0, 1, -1, 0, '[{"m":"landlord","d":2},{"say":"''Thanks for telling me. Payday is fine.''"}]'::jsonb),
    ('Pay late and say nothing', 'You pay late without a word.', 0, 0, 2, -2, 0, '[{"m":"landlord","d":-8}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Rent is due Friday and you''re $80 short.', event_type = 'emergency', icon_name = 'Home', conditions = '["balance<80","rental"]'::jsonb, major = false WHERE title = 'The Rent Is $80 Short';
UPDATE life_event_choices c SET outcome_description = 'You call first and offer to pay the rest on payday.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = '[{"m":"landlord","d":2},{"say":"''Thanks for telling me. Payday is fine.''"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Rent Is $80 Short' AND c.choice_label = 'Call the landlord before Friday';
UPDATE life_event_choices c SET outcome_description = 'You pay late without a word.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = '[{"m":"landlord","d":-8}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Rent Is $80 Short' AND c.choice_label = 'Pay late and say nothing';

-- 23. The Wedding Gift Problem
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Wedding Gift Problem', 'A friend''s wedding is this weekend. Everyone else is giving $50.', 'challenge', 0, 0, 0, 0, 'Gem', true, '["balance<100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Wedding Gift Problem')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Give a handmade gift', 'A framed photo of them from years ago. The bride cries.', 8, 0, 1, 2, 0, '[{"m":"friends","d":3}]'::jsonb),
    ('Give $50 you don''t have', 'You give the $50. You eat beans until payday.', 50, 0, 2, -2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A friend''s wedding is this weekend. Everyone else is giving $50.', event_type = 'challenge', icon_name = 'Gem', conditions = '["balance<100"]'::jsonb, major = false WHERE title = 'The Wedding Gift Problem';
UPDATE life_event_choices c SET outcome_description = 'A framed photo of them from years ago. The bride cries.', cost = 8, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"m":"friends","d":3}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Wedding Gift Problem' AND c.choice_label = 'Give a handmade gift';
UPDATE life_event_choices c SET outcome_description = 'You give the $50. You eat beans until payday.', cost = 50, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Wedding Gift Problem' AND c.choice_label = 'Give $50 you don''t have';

-- 24. Cracked Screen, Empty Account
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Cracked Screen, Empty Account', 'Your phone screen just cracked. A repair is $60.', 'challenge', 0, 0, 0, 0, 'Smartphone', true, '["balance<100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Cracked Screen, Empty Account')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Live with the crack', 'You learn to read around it.', 0, 0, 1, -1, 0, null::jsonb),
    ('Fix it now', 'Fixed. You can see your empty account clearly now.', 60, 0, 2, 2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your phone screen just cracked. A repair is $60.', event_type = 'challenge', icon_name = 'Smartphone', conditions = '["balance<100"]'::jsonb, major = false WHERE title = 'Cracked Screen, Empty Account';
UPDATE life_event_choices c SET outcome_description = 'You learn to read around it.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Cracked Screen, Empty Account' AND c.choice_label = 'Live with the crack';
UPDATE life_event_choices c SET outcome_description = 'Fixed. You can see your empty account clearly now.', cost = 60, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Cracked Screen, Empty Account' AND c.choice_label = 'Fix it now';

-- 25. I'm Broke This Month
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'I''m Broke This Month', 'Friends are planning a night out. You have $40 to last until payday.', 'neutral', 0, 0, 0, 0, 'MessageCircle', true, '["employed","balance<100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'I''m Broke This Month')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Tell them you''re broke', '"I''m broke this month." Two friends say "same", and you all stay in.', 0, 0, 1, 2, 0, '[{"m":"friends","d":3}]'::jsonb),
    ('Go and use your card', 'You go. It''s fun. It''s on the card.', 0, 0, 2, 2, 0, '[{"act":"debt","n":60,"rate":24,"months":6,"name":"Card"}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Friends are planning a night out. You have $40 to last until payday.', event_type = 'neutral', icon_name = 'MessageCircle', conditions = '["employed","balance<100"]'::jsonb, major = false WHERE title = 'I''m Broke This Month';
UPDATE life_event_choices c SET outcome_description = '"I''m broke this month." Two friends say "same", and you all stay in.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"m":"friends","d":3}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'I''m Broke This Month' AND c.choice_label = 'Tell them you''re broke';
UPDATE life_event_choices c SET outcome_description = 'You go. It''s fun. It''s on the card.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"debt","n":60,"rate":24,"months":6,"name":"Card"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'I''m Broke This Month' AND c.choice_label = 'Go and use your card';

-- 26. Half Price at Eight
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Half Price at Eight', 'The bakery shelf goes half price at eight. It''s 7:52. A small crowd is pretending to look at the jam.', 'opportunity', 0, 0, 0, 0, 'Tag', true, '["balance<300"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Half Price at Eight')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Join the crowd', '$5 gets you two loaves, a pie and a cake with a dent in it. The loaves go in the freezer. The cake doesn''t make it home.', 5, 0, 1, 4, 0, null::jsonb),
    ('Go home and cook', 'Rice again. It''s good rice. You think about the pie.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'The bakery shelf goes half price at eight. It''s 7:52. A small crowd is pretending to look at the jam.', event_type = 'opportunity', icon_name = 'Tag', conditions = '["balance<300"]'::jsonb, major = false WHERE title = 'Half Price at Eight';
UPDATE life_event_choices c SET outcome_description = '$5 gets you two loaves, a pie and a cake with a dent in it. The loaves go in the freezer. The cake doesn''t make it home.', cost = 5, benefit = 0, impact_sanity = 4, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Half Price at Eight' AND c.choice_label = 'Join the crowd';
UPDATE life_event_choices c SET outcome_description = 'Rice again. It''s good rice. You think about the pie.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Half Price at Eight' AND c.choice_label = 'Go home and cook';

-- 27. A Week of Meals for $20
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'A Week of Meals for $20', 'You have $20 for a week of food.', 'challenge', 0, 0, 0, 0, 'Utensils', true, '["balance<60"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'A Week of Meals for $20')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Plan it, cook it all on Sunday', 'Lentil stew, five ways. You''re weirdly proud.', 20, 0, 1, 2, 0, null::jsonb),
    ('Wing it', 'Day 4, you''re eating cereal for dinner.', 20, 0, 2, -2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You have $20 for a week of food.', event_type = 'challenge', icon_name = 'Utensils', conditions = '["balance<60"]'::jsonb, major = false WHERE title = 'A Week of Meals for $20';
UPDATE life_event_choices c SET outcome_description = 'Lentil stew, five ways. You''re weirdly proud.', cost = 20, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'A Week of Meals for $20' AND c.choice_label = 'Plan it, cook it all on Sunday';
UPDATE life_event_choices c SET outcome_description = 'Day 4, you''re eating cereal for dinner.', cost = 20, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'A Week of Meals for $20' AND c.choice_label = 'Wing it';

-- 28. The Bill You Can't Pay
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Bill You Can''t Pay', 'The electricity bill is due tomorrow and you can''t pay all of it.', 'emergency', 0, 0, 0, 0, 'Zap', true, '["balance<100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Bill You Can''t Pay')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Call and set up a payment plan', 'They split it over two months.', 0, 0, 1, 1, 0, null::jsonb),
    ('Pay what you can and hope', 'You pay half.', 0, 0, 2, -2, 0, '[{"chance":0.4,"do":[{"cash":-20},{"say":"They charge a $20 late fee."}],"else":[{"say":"No fee this time."}]}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'The electricity bill is due tomorrow and you can''t pay all of it.', event_type = 'emergency', icon_name = 'Zap', conditions = '["balance<100"]'::jsonb, major = false WHERE title = 'The Bill You Can''t Pay';
UPDATE life_event_choices c SET outcome_description = 'They split it over two months.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Bill You Can''t Pay' AND c.choice_label = 'Call and set up a payment plan';
UPDATE life_event_choices c SET outcome_description = 'You pay half.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = '[{"chance":0.4,"do":[{"cash":-20},{"say":"They charge a $20 late fee."}],"else":[{"say":"No fee this time."}]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Bill You Can''t Pay' AND c.choice_label = 'Pay what you can and hope';

-- 29. Lifestyle Creep
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Lifestyle Creep', 'You earn more than last year, but you''re not saving more. The new stuff just appeared: nicer coffee, nicer takeaways, nicer everything.', 'neutral', 0, 0, 0, 0, 'TrendingUp', true, '["balance>=3000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Lifestyle Creep')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Save half of every raise from now on', 'You set an automatic transfer. Future you says thanks.', 0, 0, 1, 2, 0, '[{"flag":"saver_habit","w":52},{"then":"The Habit Pays Off","w":26}]'::jsonb),
    ('Enjoy it, you earned it', 'You did earn it. You''ll also need it later.', 0, 0, 2, 3, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You earn more than last year, but you''re not saving more. The new stuff just appeared: nicer coffee, nicer takeaways, nicer everything.', event_type = 'neutral', icon_name = 'TrendingUp', conditions = '["balance>=3000"]'::jsonb, major = false WHERE title = 'Lifestyle Creep';
UPDATE life_event_choices c SET outcome_description = 'You set an automatic transfer. Future you says thanks.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"flag":"saver_habit","w":52},{"then":"The Habit Pays Off","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Lifestyle Creep' AND c.choice_label = 'Save half of every raise from now on';
UPDATE life_event_choices c SET outcome_description = 'You did earn it. You''ll also need it later.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Lifestyle Creep' AND c.choice_label = 'Enjoy it, you earned it';

-- 30. The Down Payment Dream
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Down Payment Dream', 'You have enough saved for a small deposit on a home. It''s real, for the first time.', 'opportunity', 0, 0, 0, 0, 'Key', true, '["balance>=10000","balance<60000","!owner"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Down Payment Dream')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Start looking at homes', 'You open the homes screen and start dreaming with numbers.', 0, 0, 1, 4, 0, '[{"flag":"home_hunting","w":26}]'::jsonb),
    ('Keep saving a bit longer', 'A bigger deposit means a smaller mortgage.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You have enough saved for a small deposit on a home. It''s real, for the first time.', event_type = 'opportunity', icon_name = 'Key', conditions = '["balance>=10000","balance<60000","!owner"]'::jsonb, major = false WHERE title = 'The Down Payment Dream';
UPDATE life_event_choices c SET outcome_description = 'You open the homes screen and start dreaming with numbers.', cost = 0, benefit = 0, impact_sanity = 4, impact_income = 0, effects = '[{"flag":"home_hunting","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Down Payment Dream' AND c.choice_label = 'Start looking at homes';
UPDATE life_event_choices c SET outcome_description = 'A bigger deposit means a smaller mortgage.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Down Payment Dream' AND c.choice_label = 'Keep saving a bit longer';

-- 31. Treat Yourself, Finally
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Treat Yourself, Finally', 'You''ve saved for a year and haven''t bought yourself anything nice once.', 'neutral', 0, 0, 0, 0, 'Gift', true, '["balance>=5000","balance<50000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Treat Yourself, Finally')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy one lovely thing', 'Good headphones. You use them every day.', 150, 0, 1, 6, 0, null::jsonb),
    ('Keep saving', 'You keep saving. You feel a bit like a squirrel.', 0, 0, 2, -2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You''ve saved for a year and haven''t bought yourself anything nice once.', event_type = 'neutral', icon_name = 'Gift', conditions = '["balance>=5000","balance<50000"]'::jsonb, major = false WHERE title = 'Treat Yourself, Finally';
UPDATE life_event_choices c SET outcome_description = 'Good headphones. You use them every day.', cost = 150, benefit = 0, impact_sanity = 6, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Treat Yourself, Finally' AND c.choice_label = 'Buy one lovely thing';
UPDATE life_event_choices c SET outcome_description = 'You keep saving. You feel a bit like a squirrel.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Treat Yourself, Finally' AND c.choice_label = 'Keep saving';

-- 32. The Rainy Day
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Rainy Day', 'A burst pipe ruins your floor. The fix is $600.', 'emergency', 0, 0, 0, 0, 'CloudRain', true, '["owner","balance>=3000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Rainy Day')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay it from your savings, calmly', 'You pay it and carry on. This is exactly what the fund was for.', 600, 0, 1, 3, 0, null::jsonb),
    ('Put it on credit and keep savings', 'You put it on a card.', 0, 0, 2, 0, 0, '[{"act":"debt","n":600,"rate":24,"months":12,"name":"Card"}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A burst pipe ruins your floor. The fix is $600.', event_type = 'emergency', icon_name = 'CloudRain', conditions = '["owner","balance>=3000"]'::jsonb, major = false WHERE title = 'The Rainy Day';
UPDATE life_event_choices c SET outcome_description = 'You pay it and carry on. This is exactly what the fund was for.', cost = 600, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Rainy Day' AND c.choice_label = 'Pay it from your savings, calmly';
UPDATE life_event_choices c SET outcome_description = 'You put it on a card.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = '[{"act":"debt","n":600,"rate":24,"months":12,"name":"Card"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Rainy Day' AND c.choice_label = 'Put it on credit and keep savings';

-- 33. Five Digits
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Five Digits', 'Your savings are past $10,000. Five digits. You count them twice.', 'neutral', 0, 0, 0, 0, 'Star', true, '["balance>=10000","balance<20000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Five Digits')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Screenshot it', 'You screenshot it and send it to nobody. It''s just for you.', 0, 0, 1, 6, 0, null::jsonb),
    ('Tell Mum', 'She calls you back immediately and cries a bit.', 0, 0, 2, 5, 0, '[{"m":"mom","d":5}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your savings are past $10,000. Five digits. You count them twice.', event_type = 'neutral', icon_name = 'Star', conditions = '["balance>=10000","balance<20000"]'::jsonb, major = false WHERE title = 'Five Digits';
UPDATE life_event_choices c SET outcome_description = 'You screenshot it and send it to nobody. It''s just for you.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Five Digits' AND c.choice_label = 'Screenshot it';
UPDATE life_event_choices c SET outcome_description = 'She calls you back immediately and cries a bit.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0, effects = '[{"m":"mom","d":5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Five Digits' AND c.choice_label = 'Tell Mum';

-- 34. Your Portfolio Is Red
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Your Portfolio Is Red', 'Your stocks are down. Every number in the app is red.', 'challenge', 0, 0, 0, 0, 'TrendingUp', true, '["invests","just:market_down"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Portfolio Is Red')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Hold and look away', 'You move the app to the last page of your phone. Red numbers are quieter over there.', 0, 0, 1, 1, 0, null::jsonb),
    ('Nearly sell everything', 'Your thumb hovers over "sell" until 1am. You don''t press it. You don''t sleep either.', 0, 0, 2, -2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your stocks are down. Every number in the app is red.', event_type = 'challenge', icon_name = 'TrendingUp', conditions = '["invests","just:market_down"]'::jsonb, major = false WHERE title = 'Your Portfolio Is Red';
UPDATE life_event_choices c SET outcome_description = 'You move the app to the last page of your phone. Red numbers are quieter over there.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Portfolio Is Red' AND c.choice_label = 'Hold and look away';
UPDATE life_event_choices c SET outcome_description = 'Your thumb hovers over "sell" until 1am. You don''t press it. You don''t sleep either.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Portfolio Is Red' AND c.choice_label = 'Nearly sell everything';

-- 35. Pretend Money, Real Pride
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Pretend Money, Real Pride', 'Jordan has an idea: you each pick five companies with pretend money. Loser cooks.', 'neutral', 0, 0, 0, 0, 'Trophy', true, '["invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Pretend Money, Real Pride')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do your homework first', 'You read for an entire evening. Jordan picks five in a minute.', 0, 0, 1, 2, 0, '[{"m":"bestie","d":3},{"chance":0.5,"do":[{"say":"You win. Jordan cooks. It''s mostly garlic."}],"else":[{"say":"Jordan wins. The winning method was ''nice logos''. You cook."}]}]'::jsonb),
    ('Pick five nice logos', 'Two animals, a mountain, a squiggle and a very confident letter.', 0, 0, 2, 3, 0, '[{"m":"bestie","d":2},{"chance":0.5,"do":[{"say":"The mountain has a great month. You win and learn nothing."}],"else":[{"say":"The animals let you down. You cook."}]}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Jordan has an idea: you each pick five companies with pretend money. Loser cooks.', event_type = 'neutral', icon_name = 'Trophy', conditions = '["invests"]'::jsonb, major = false WHERE title = 'Pretend Money, Real Pride';
UPDATE life_event_choices c SET outcome_description = 'You read for an entire evening. Jordan picks five in a minute.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"m":"bestie","d":3},{"chance":0.5,"do":[{"say":"You win. Jordan cooks. It''s mostly garlic."}],"else":[{"say":"Jordan wins. The winning method was ''nice logos''. You cook."}]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Pretend Money, Real Pride' AND c.choice_label = 'Do your homework first';
UPDATE life_event_choices c SET outcome_description = 'Two animals, a mountain, a squiggle and a very confident letter.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"m":"bestie","d":2},{"chance":0.5,"do":[{"say":"The mountain has a great month. You win and learn nothing."}],"else":[{"say":"The animals let you down. You cook."}]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Pretend Money, Real Pride' AND c.choice_label = 'Pick five nice logos';

-- 36. All in One Stock
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'All in One Stock', 'A friend asks how much of your money is in one company. You don''t love your own answer.', 'challenge', 0, 0, 0, 0, 'Layers', true, '["invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'All in One Stock')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Spread it out', 'You make a list of other things to buy next. Sleep improves.', 0, 0, 1, 2, 0, null::jsonb),
    ('Keep it, you believe in it', 'You keep it.', 0, 0, 2, 0, 0, '[{"chance":0.2,"do":[{"say":"The company has a bad week in the news. So do you."}],"else":[]}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A friend asks how much of your money is in one company. You don''t love your own answer.', event_type = 'challenge', icon_name = 'Layers', conditions = '["invests"]'::jsonb, major = false WHERE title = 'All in One Stock';
UPDATE life_event_choices c SET outcome_description = 'You make a list of other things to buy next. Sleep improves.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'All in One Stock' AND c.choice_label = 'Spread it out';
UPDATE life_event_choices c SET outcome_description = 'You keep it.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = '[{"chance":0.2,"do":[{"say":"The company has a bad week in the news. So do you."}],"else":[]}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'All in One Stock' AND c.choice_label = 'Keep it, you believe in it';

-- 37. The Fees Eating Your Returns
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Fees Eating Your Returns', 'You read the small print on funds for once. Some charge 2.5% a year. A cheap index fund charges 0.2%.', 'neutral', 0, 0, 0, 0, 'Calculator', true, '["invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Fees Eating Your Returns')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Switch to the cheap one', 'From now on you check the fee before you buy. Over 30 years, the difference could be huge.', 0, 0, 1, 3, 0, null::jsonb),
    ('Too much effort', 'You close the small print. It was very small.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You read the small print on funds for once. Some charge 2.5% a year. A cheap index fund charges 0.2%.', event_type = 'neutral', icon_name = 'Calculator', conditions = '["invests"]'::jsonb, major = false WHERE title = 'The Fees Eating Your Returns';
UPDATE life_event_choices c SET outcome_description = 'From now on you check the fee before you buy. Over 30 years, the difference could be huge.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Fees Eating Your Returns' AND c.choice_label = 'Switch to the cheap one';
UPDATE life_event_choices c SET outcome_description = 'You close the small print. It was very small.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Fees Eating Your Returns' AND c.choice_label = 'Too much effort';

-- 38. Invest Every Payday
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Invest Every Payday', 'You could put $50 in your investments every payday: same day, same amount, no drama.', 'opportunity', 0, 0, 0, 0, 'RefreshCw', true, '["invests","employed","payday"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Invest Every Payday')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Set it up', 'You set a payday reminder called "future you says hi".', 0, 0, 1, 3, 0, '[{"flag":"auto_invest","w":52},{"then":"One Year of Investing","w":52}]'::jsonb),
    ('Invest when you remember', 'You''ll remember. Sometimes.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You could put $50 in your investments every payday: same day, same amount, no drama.', event_type = 'opportunity', icon_name = 'RefreshCw', conditions = '["invests","employed","payday"]'::jsonb, major = false WHERE title = 'Invest Every Payday';
UPDATE life_event_choices c SET outcome_description = 'You set a payday reminder called "future you says hi".', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"flag":"auto_invest","w":52},{"then":"One Year of Investing","w":52}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Invest Every Payday' AND c.choice_label = 'Set it up';
UPDATE life_event_choices c SET outcome_description = 'You''ll remember. Sometimes.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Invest Every Payday' AND c.choice_label = 'Invest when you remember';

-- 39. Record High
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Record High', 'The market just hit a record high. Everyone says it''s about to crash. They said that last year.', 'neutral', 0, 0, 0, 0, 'ArrowUp', true, '["invests","just:market_up"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Record High')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep investing as normal', 'You stick to your plan.', 0, 0, 1, 2, 0, null::jsonb),
    ('Get ready to sell', 'You spend a whole evening choosing the perfect moment to sell. By morning you have three perfect moments and a headache.', 0, 0, 2, -1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'The market just hit a record high. Everyone says it''s about to crash. They said that last year.', event_type = 'neutral', icon_name = 'ArrowUp', conditions = '["invests","just:market_up"]'::jsonb, major = false WHERE title = 'Record High';
UPDATE life_event_choices c SET outcome_description = 'You stick to your plan.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Record High' AND c.choice_label = 'Keep investing as normal';
UPDATE life_event_choices c SET outcome_description = 'You spend a whole evening choosing the perfect moment to sell. By morning you have three perfect moments and a headache.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Record High' AND c.choice_label = 'Get ready to sell';

-- 40. One Year of Investing
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'One Year of Investing', 'It''s been a year since you started investing every payday. You''ve made a bit, lost a bit, and learned a lot.', 'neutral', 0, 0, 0, 0, 'Calendar', true, '["followup","invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'One Year of Investing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Write down what you learned', 'Your three lessons: start small, ignore noise, don''t sell in a panic.', 0, 0, 1, 3, 0, null::jsonb),
    ('Celebrate quietly', 'You''re an investor now. Weird.', 0, 0, 2, 2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'It''s been a year since you started investing every payday. You''ve made a bit, lost a bit, and learned a lot.', event_type = 'neutral', icon_name = 'Calendar', conditions = '["followup","invests"]'::jsonb, major = false WHERE title = 'One Year of Investing';
UPDATE life_event_choices c SET outcome_description = 'Your three lessons: start small, ignore noise, don''t sell in a panic.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'One Year of Investing' AND c.choice_label = 'Write down what you learned';
UPDATE life_event_choices c SET outcome_description = 'You''re an investor now. Weird.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'One Year of Investing' AND c.choice_label = 'Celebrate quietly';

-- 41. Sell for a Holiday?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Sell for a Holiday?', 'Your investments are up. There''s a cheap beach break for $250, and your thumb is near the sell button.', 'challenge', 0, 0, 0, 0, 'Luggage', true, '["invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Sell for a Holiday?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Take the holiday', 'You leave the investments alone and pay the $250 from your cash. Sea, sleep and not one chart.', 250, 0, 1, 6, 0, null::jsonb),
    ('Keep them invested', 'You let them grow. The beach will still be there.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your investments are up. There''s a cheap beach break for $250, and your thumb is near the sell button.', event_type = 'challenge', icon_name = 'Luggage', conditions = '["invests"]'::jsonb, major = false WHERE title = 'Sell for a Holiday?';
UPDATE life_event_choices c SET outcome_description = 'You leave the investments alone and pay the $250 from your cash. Sea, sleep and not one chart.', cost = 250, benefit = 0, impact_sanity = 6, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Sell for a Holiday?' AND c.choice_label = 'Take the holiday';
UPDATE life_event_choices c SET outcome_description = 'You let them grow. The beach will still be there.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Sell for a Holiday?' AND c.choice_label = 'Keep them invested';

-- 42. Tax on Gains
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Tax on Gains', 'Someone at lunch mentions that when you sell shares at a profit, you might owe tax on the gain. You stop chewing.', 'neutral', 0, 0, 0, 0, 'Receipt', true, '["invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Tax on Gains')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Look it up and set some aside', 'You look up the rule and make a note for the day you sell. Lunch resumes.', 0, 0, 1, 1, 0, null::jsonb),
    ('Ignore it', 'That''s a problem for the you who sells something. Good luck to them.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Someone at lunch mentions that when you sell shares at a profit, you might owe tax on the gain. You stop chewing.', event_type = 'neutral', icon_name = 'Receipt', conditions = '["invests"]'::jsonb, major = false WHERE title = 'Tax on Gains';
UPDATE life_event_choices c SET outcome_description = 'You look up the rule and make a note for the day you sell. Lunch resumes.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Tax on Gains' AND c.choice_label = 'Look it up and set some aside';
UPDATE life_event_choices c SET outcome_description = 'That''s a problem for the you who sells something. Good luck to them.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Tax on Gains' AND c.choice_label = 'Ignore it';

-- 43. Your First $100 in the Market
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Your First $100 in the Market', 'Jordan says start with $100. "Just to learn how it feels."', 'opportunity', 0, 0, 0, 0, 'TrendingUp', true, '["!invests","balance>=2000","balance<50000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your First $100 in the Market')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Do it', 'You set $100 aside in your head and pick something sensible. The Investments app on your phone is the next stop.', 0, 0, 1, 2, 0, '[{"flag":"first_invest_try","w":26}]'::jsonb),
    ('Not yet', 'Maybe next month.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Jordan says start with $100. "Just to learn how it feels."', event_type = 'opportunity', icon_name = 'TrendingUp', conditions = '["!invests","balance>=2000","balance<50000"]'::jsonb, major = false WHERE title = 'Your First $100 in the Market';
UPDATE life_event_choices c SET outcome_description = 'You set $100 aside in your head and pick something sensible. The Investments app on your phone is the next stop.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"flag":"first_invest_try","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your First $100 in the Market' AND c.choice_label = 'Do it';
UPDATE life_event_choices c SET outcome_description = 'Maybe next month.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your First $100 in the Market' AND c.choice_label = 'Not yet';

-- 44. Waiting for the Right Time
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Waiting for the Right Time', 'You''ve been waiting for the "right time" to invest for two years.', 'neutral', 0, 0, 0, 0, 'Hourglass', true, '["!invests","balance>=2000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Waiting for the Right Time')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Start this month', 'There''s no right time. There''s just now.', 0, 0, 1, 2, 0, '[{"flag":"first_invest_try","w":26},{"then":"Six Months In","w":26}]'::jsonb),
    ('Keep waiting', 'The right time will come. Probably.', 0, 0, 2, -1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You''ve been waiting for the "right time" to invest for two years.', event_type = 'neutral', icon_name = 'Hourglass', conditions = '["!invests","balance>=2000"]'::jsonb, major = false WHERE title = 'Waiting for the Right Time';
UPDATE life_event_choices c SET outcome_description = 'There''s no right time. There''s just now.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"flag":"first_invest_try","w":26},{"then":"Six Months In","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Waiting for the Right Time' AND c.choice_label = 'Start this month';
UPDATE life_event_choices c SET outcome_description = 'The right time will come. Probably.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Waiting for the Right Time' AND c.choice_label = 'Keep waiting';

-- 45. The Robot Adviser
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Robot Adviser', 'An app offers to invest for you automatically. Low fees, no decisions.', 'opportunity', 0, 0, 0, 0, 'Cpu', true, '["!invests","balance>=2000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Robot Adviser')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Try it with a small amount', 'You make an account and pick a small amount to start with. The robot calls you "valued investor". You feel valued.', 0, 0, 1, 2, 0, '[{"flag":"first_invest_try","w":26}]'::jsonb),
    ('Not ready', 'You''re not ready.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'An app offers to invest for you automatically. Low fees, no decisions.', event_type = 'opportunity', icon_name = 'Cpu', conditions = '["!invests","balance>=2000"]'::jsonb, major = false WHERE title = 'The Robot Adviser';
UPDATE life_event_choices c SET outcome_description = 'You make an account and pick a small amount to start with. The robot calls you "valued investor". You feel valued.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"flag":"first_invest_try","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Robot Adviser' AND c.choice_label = 'Try it with a small amount';
UPDATE life_event_choices c SET outcome_description = 'You''re not ready.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Robot Adviser' AND c.choice_label = 'Not ready';

-- 46. The Vending Machine Knows You
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Vending Machine Knows You', 'The vending machine at {company} takes $2 off you every single day. That''s $40 a month in chocolate.', 'neutral', 0, 0, 0, 0, 'Candy', true, '["employed"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Vending Machine Knows You')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Bring a box of snacks from home', '$12 covers the whole month. The machine hums at you as you walk past.', 12, 0, 1, 1, 0, null::jsonb),
    ('Stay loyal to the machine', 'Twenty bars, $40. Button B6 sticks, and you''re the only one who knows where to hit it.', 40, 0, 2, 3, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'The vending machine at {company} takes $2 off you every single day. That''s $40 a month in chocolate.', event_type = 'neutral', icon_name = 'Candy', conditions = '["employed"]'::jsonb, major = false WHERE title = 'The Vending Machine Knows You';
UPDATE life_event_choices c SET outcome_description = '$12 covers the whole month. The machine hums at you as you walk past.', cost = 12, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Vending Machine Knows You' AND c.choice_label = 'Bring a box of snacks from home';
UPDATE life_event_choices c SET outcome_description = 'Twenty bars, $40. Button B6 sticks, and you''re the only one who knows where to hit it.', cost = 40, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Vending Machine Knows You' AND c.choice_label = 'Stay loyal to the machine';

-- 47. Gold, Land or Stocks?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Gold, Land or Stocks?', 'Everyone has an opinion: gold, land, stocks or "a business". You have some savings and a headache.', 'neutral', 0, 0, 0, 0, 'Scale', true, '["!invests","balance>=2000","balance<20000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Gold, Land or Stocks?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Read for a week, then decide', 'You read and decide to start small with stocks.', 0, 0, 1, 1, 0, '[{"flag":"first_invest_try","w":26}]'::jsonb),
    ('Keep it in savings', 'Savings for now.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Everyone has an opinion: gold, land, stocks or "a business". You have some savings and a headache.', event_type = 'neutral', icon_name = 'Scale', conditions = '["!invests","balance>=2000","balance<20000"]'::jsonb, major = false WHERE title = 'Gold, Land or Stocks?';
UPDATE life_event_choices c SET outcome_description = 'You read and decide to start small with stocks.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"flag":"first_invest_try","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Gold, Land or Stocks?' AND c.choice_label = 'Read for a week, then decide';
UPDATE life_event_choices c SET outcome_description = 'Savings for now.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Gold, Land or Stocks?' AND c.choice_label = 'Keep it in savings';

-- 48. Too Scared to Start
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Too Scared to Start', 'You know you should invest, but what if you lose it all?', 'neutral', 0, 0, 0, 0, 'Frown', true, '["!invests","balance>=3000","balance<50000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Too Scared to Start')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Start tiny', 'You decide your first buy will be $20. If it goes to zero, it was a pizza.', 0, 0, 1, 2, 0, '[{"flag":"first_invest_try","w":26}]'::jsonb),
    ('Stay in cash', 'Safe. And slowly shrinking.', 0, 0, 2, -1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You know you should invest, but what if you lose it all?', event_type = 'neutral', icon_name = 'Frown', conditions = '["!invests","balance>=3000","balance<50000"]'::jsonb, major = false WHERE title = 'Too Scared to Start';
UPDATE life_event_choices c SET outcome_description = 'You decide your first buy will be $20. If it goes to zero, it was a pizza.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"flag":"first_invest_try","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Too Scared to Start' AND c.choice_label = 'Start tiny';
UPDATE life_event_choices c SET outcome_description = 'Safe. And slowly shrinking.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Too Scared to Start' AND c.choice_label = 'Stay in cash';

-- 49. The Phone Contract Says No
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Phone Contract Says No', 'You tried to get a phone on contract. The shop says your credit score is too low.', 'neutral', 0, 0, 0, 0, 'Smartphone', true, '["credit<550"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Phone Contract Says No')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy a cheaper phone outright', 'A cheaper phone, paid in full. No monthly bill.', 120, 0, 1, 0, 0, null::jsonb),
    ('Ask what would change their mind', 'The assistant whispers: "Pay your bills on time for six months."', 0, 0, 2, 1, 0, '[{"flag":"credit_rebuild","w":26},{"then":"Your Score Is Climbing","w":26}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You tried to get a phone on contract. The shop says your credit score is too low.', event_type = 'neutral', icon_name = 'Smartphone', conditions = '["credit<550"]'::jsonb, major = false WHERE title = 'The Phone Contract Says No';
UPDATE life_event_choices c SET outcome_description = 'A cheaper phone, paid in full. No monthly bill.', cost = 120, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Phone Contract Says No' AND c.choice_label = 'Buy a cheaper phone outright';
UPDATE life_event_choices c SET outcome_description = 'The assistant whispers: "Pay your bills on time for six months."', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"flag":"credit_rebuild","w":26},{"then":"Your Score Is Climbing","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Phone Contract Says No' AND c.choice_label = 'Ask what would change their mind';

-- 50. Refinance at a Lower Rate
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Refinance at a Lower Rate', 'With your good score, a bank offers to take over your debt at a lower rate.', 'opportunity', 0, 0, 0, 0, 'Calculator', true, '["credit>=700","debt"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Refinance at a Lower Rate')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Refinance it', 'You sign.', 0, 0, 1, 2, 0, '[{"cash":120},{"say":"The new bank gives you the first year''s saving up front: $120."}]'::jsonb),
    ('Leave it', 'Too much paperwork.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'With your good score, a bank offers to take over your debt at a lower rate.', event_type = 'opportunity', icon_name = 'Calculator', conditions = '["credit>=700","debt"]'::jsonb, major = false WHERE title = 'Refinance at a Lower Rate';
UPDATE life_event_choices c SET outcome_description = 'You sign.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"cash":120},{"say":"The new bank gives you the first year''s saving up front: $120."}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Refinance at a Lower Rate' AND c.choice_label = 'Refinance it';
UPDATE life_event_choices c SET outcome_description = 'Too much paperwork.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Refinance at a Lower Rate' AND c.choice_label = 'Leave it';

-- 51. 750
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT '750', 'Your credit score just passed 750. That''s "excellent" in most places.', 'neutral', 0, 0, 0, 0, 'Award', true, '["credit>=750","credit<780"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = '750')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Screenshot it', 'You show Jordan. Jordan says "nerd" and is proud of you.', 0, 0, 1, 5, 0, '[{"m":"bestie","d":2}]'::jsonb),
    ('Keep it humble', 'You keep it to yourself. You know.', 0, 0, 2, 3, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your credit score just passed 750. That''s "excellent" in most places.', event_type = 'neutral', icon_name = 'Award', conditions = '["credit>=750","credit<780"]'::jsonb, major = false WHERE title = '750';
UPDATE life_event_choices c SET outcome_description = 'You show Jordan. Jordan says "nerd" and is proud of you.', cost = 0, benefit = 0, impact_sanity = 5, impact_income = 0, effects = '[{"m":"bestie","d":2}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = '750' AND c.choice_label = 'Screenshot it';
UPDATE life_event_choices c SET outcome_description = 'You keep it to yourself. You know.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = '750' AND c.choice_label = 'Keep it humble';

-- 52. Payday Feeling
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Payday Feeling', 'It''s payday. You feel rich. You know this feeling lasts three days.', 'neutral', 0, 0, 0, 0, 'Sparkles', true, '["employed","payday"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payday Feeling')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay bills and savings first', 'Bills, savings, then fun. The feeling lasts longer.', 0, 0, 1, 2, 0, '[{"flag":"saver_habit","w":26}]'::jsonb),
    ('Treat yourself first', 'A fancy lunch. Payday tastes amazing.', 80, 0, 2, 5, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'It''s payday. You feel rich. You know this feeling lasts three days.', event_type = 'neutral', icon_name = 'Sparkles', conditions = '["employed","payday"]'::jsonb, major = false WHERE title = 'Payday Feeling';
UPDATE life_event_choices c SET outcome_description = 'Bills, savings, then fun. The feeling lasts longer.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"flag":"saver_habit","w":26}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Payday Feeling' AND c.choice_label = 'Pay bills and savings first';
UPDATE life_event_choices c SET outcome_description = 'A fancy lunch. Payday tastes amazing.', cost = 80, benefit = 0, impact_sanity = 5, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Payday Feeling' AND c.choice_label = 'Treat yourself first';

-- 53. Nine Dollars From Free Delivery
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Nine Dollars From Free Delivery', 'Your basket is $9 short of free delivery. Delivery costs $5. You already know this is a trap.', 'neutral', 0, 0, 0, 0, 'Truck', true, null::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Nine Dollars From Free Delivery')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Add a $9 candle', 'You spend $9 to save $5. The candle is called "Quiet Meadow". It is, annoyingly, lovely.', 9, 0, 1, 2, 0, null::jsonb),
    ('Pay the $5', 'You pay $5 and own zero new candles. This is what winning looks like.', 5, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your basket is $9 short of free delivery. Delivery costs $5. You already know this is a trap.', event_type = 'neutral', icon_name = 'Truck', conditions = null::jsonb, major = false WHERE title = 'Nine Dollars From Free Delivery';
UPDATE life_event_choices c SET outcome_description = 'You spend $9 to save $5. The candle is called "Quiet Meadow". It is, annoyingly, lovely.', cost = 9, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Nine Dollars From Free Delivery' AND c.choice_label = 'Add a $9 candle';
UPDATE life_event_choices c SET outcome_description = 'You pay $5 and own zero new candles. This is what winning looks like.', cost = 5, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Nine Dollars From Free Delivery' AND c.choice_label = 'Pay the $5';

-- 54. The Lemonade Stand
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Lemonade Stand', '{kid} is selling lemonade outside for $1 a cup. You paid for the lemons, the sugar and the cups.', 'opportunity', 0, 0, 0, 0, 'GlassWater', true, '["kid_age:6-12","kids_home"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Lemonade Stand')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Buy five cups', '{kid} counts your $5 twice and doesn''t mention the lemons. A natural.', 5, 0, 1, 4, 0, '[{"m":"kids","d":4}]'::jsonb),
    ('Explain what profit is', '{kid} listens closely, puts the price up to $2 and sells you the first one.', 2, 0, 2, 2, 0, '[{"m":"kids","d":2}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = '{kid} is selling lemonade outside for $1 a cup. You paid for the lemons, the sugar and the cups.', event_type = 'opportunity', icon_name = 'GlassWater', conditions = '["kid_age:6-12","kids_home"]'::jsonb, major = false WHERE title = 'The Lemonade Stand';
UPDATE life_event_choices c SET outcome_description = '{kid} counts your $5 twice and doesn''t mention the lemons. A natural.', cost = 5, benefit = 0, impact_sanity = 4, impact_income = 0, effects = '[{"m":"kids","d":4}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Lemonade Stand' AND c.choice_label = 'Buy five cups';
UPDATE life_event_choices c SET outcome_description = '{kid} listens closely, puts the price up to $2 and sells you the first one.', cost = 2, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"m":"kids","d":2}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Lemonade Stand' AND c.choice_label = 'Explain what profit is';

-- 55. The Jumper by the Door
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Jumper by the Door', 'A $35 jumper you never wore has been by the door for three weeks, waiting to be sent back. The last day for returns is tomorrow.', 'neutral', 0, 0, 0, 0, 'Package', true, null::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Jumper by the Door')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Send it back today', 'The post office takes four minutes. You had set aside a whole Saturday for this in your head. $35 back.', 0, 35, 1, 2, 0, null::jsonb),
    ('Decide you love it', 'You put it on. It''s still itchy. You are now a person who owns an itchy $35 jumper.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A $35 jumper you never wore has been by the door for three weeks, waiting to be sent back. The last day for returns is tomorrow.', event_type = 'neutral', icon_name = 'Package', conditions = null::jsonb, major = false WHERE title = 'The Jumper by the Door';
UPDATE life_event_choices c SET outcome_description = 'The post office takes four minutes. You had set aside a whole Saturday for this in your head. $35 back.', cost = 0, benefit = 35, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Jumper by the Door' AND c.choice_label = 'Send it back today';
UPDATE life_event_choices c SET outcome_description = 'You put it on. It''s still itchy. You are now a person who owns an itchy $35 jumper.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Jumper by the Door' AND c.choice_label = 'Decide you love it';

-- 56. The $250 Payday Cart
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The $250 Payday Cart', 'Payday. Your cart has $250 of things you "need".', 'neutral', 0, 0, 0, 0, 'ShoppingBag', true, '["employed","payday"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The $250 Payday Cart')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Leave it for 48 hours', 'Two days later, you only want two things.', 0, 0, 1, 1, 0, '[{"cash":-40}]'::jsonb),
    ('Check out now', 'Everything arrives Thursday.', 250, 0, 2, 5, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Payday. Your cart has $250 of things you "need".', event_type = 'neutral', icon_name = 'ShoppingBag', conditions = '["employed","payday"]'::jsonb, major = false WHERE title = 'The $250 Payday Cart';
UPDATE life_event_choices c SET outcome_description = 'Two days later, you only want two things.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"cash":-40}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The $250 Payday Cart' AND c.choice_label = 'Leave it for 48 hours';
UPDATE life_event_choices c SET outcome_description = 'Everything arrives Thursday.', cost = 250, benefit = 0, impact_sanity = 5, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The $250 Payday Cart' AND c.choice_label = 'Check out now';

-- 57. Pay in Parts First
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Pay in Parts First', 'A shop lets you pay for a $300 bed in parts, and you take it home when it''s paid. No interest.', 'opportunity', 0, 0, 0, 0, 'Calendar', true, null::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Pay in Parts First')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay in parts', 'Three months of small payments, $300 in all. Then a new bed, every bit of it yours.', 300, 0, 1, 2, 0, null::jsonb),
    ('Buy now on credit', 'You sleep on it tonight, and pay interest for a year.', 0, 0, 2, 3, 0, '[{"act":"debt","n":300,"rate":30,"months":12,"name":"Bed on credit"}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A shop lets you pay for a $300 bed in parts, and you take it home when it''s paid. No interest.', event_type = 'opportunity', icon_name = 'Calendar', conditions = null::jsonb, major = false WHERE title = 'Pay in Parts First';
UPDATE life_event_choices c SET outcome_description = 'Three months of small payments, $300 in all. Then a new bed, every bit of it yours.', cost = 300, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Pay in Parts First' AND c.choice_label = 'Pay in parts';
UPDATE life_event_choices c SET outcome_description = 'You sleep on it tonight, and pay interest for a year.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"debt","n":300,"rate":30,"months":12,"name":"Bed on credit"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Pay in Parts First' AND c.choice_label = 'Buy now on credit';

-- 58. The Habit Pays Off
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Habit Pays Off', 'All those small transfers added up. There''s a proper cushion there now, and you barely noticed.', 'neutral', 0, 0, 0, 0, 'PiggyBank', true, '["followup","balance>=1000"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Habit Pays Off')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Raise the transfer a little', 'A little more each month. Future you is getting rich slowly.', 0, 0, 1, 3, 0, '[{"flag":"saver_habit","w":52}]'::jsonb),
    ('Celebrate with a small treat', 'A treat, paid for in cash, guilt-free.', 25, 0, 2, 4, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'All those small transfers added up. There''s a proper cushion there now, and you barely noticed.', event_type = 'neutral', icon_name = 'PiggyBank', conditions = '["followup","balance>=1000"]'::jsonb, major = false WHERE title = 'The Habit Pays Off';
UPDATE life_event_choices c SET outcome_description = 'A little more each month. Future you is getting rich slowly.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"flag":"saver_habit","w":52}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Habit Pays Off' AND c.choice_label = 'Raise the transfer a little';
UPDATE life_event_choices c SET outcome_description = 'A treat, paid for in cash, guilt-free.', cost = 25, benefit = 0, impact_sanity = 4, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Habit Pays Off' AND c.choice_label = 'Celebrate with a small treat';

-- 59. Your Score Is Climbing
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Your Score Is Climbing', 'Months of paying on time are showing. Your credit score app has a little green arrow.', 'neutral', 0, 0, 0, 0, 'ArrowUp', true, '["followup"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Score Is Climbing')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep doing exactly this', 'Boring and on time. It works.', 0, 0, 1, 3, 0, '[{"m":"credit","d":15},{"unflag":"credit_rebuild"}]'::jsonb),
    ('Apply for a new card to test it', 'A hard search, and a card you don''t need.', 0, 0, 2, 1, 0, '[{"m":"credit","d":-5}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Months of paying on time are showing. Your credit score app has a little green arrow.', event_type = 'neutral', icon_name = 'ArrowUp', conditions = '["followup"]'::jsonb, major = false WHERE title = 'Your Score Is Climbing';
UPDATE life_event_choices c SET outcome_description = 'Boring and on time. It works.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"m":"credit","d":15},{"unflag":"credit_rebuild"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Score Is Climbing' AND c.choice_label = 'Keep doing exactly this';
UPDATE life_event_choices c SET outcome_description = 'A hard search, and a card you don''t need.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"m":"credit","d":-5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Score Is Climbing' AND c.choice_label = 'Apply for a new card to test it';

-- 60. Six Months In
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Six Months In', 'Six months ago you said there was no right time, just now. You meant it. You''re an investor.', 'neutral', 0, 0, 0, 0, 'TrendingUp', true, '["followup","invests"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Six Months In')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Add a little every month', 'You decide to add a little every month. No fuss, no fireworks.', 0, 0, 1, 3, 0, '[{"flag":"auto_invest","w":52},{"unflag":"first_invest_try"}]'::jsonb),
    ('Leave it as it is', 'You leave it to grow.', 0, 0, 2, 1, 0, '[{"unflag":"first_invest_try"}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Six months ago you said there was no right time, just now. You meant it. You''re an investor.', event_type = 'neutral', icon_name = 'TrendingUp', conditions = '["followup","invests"]'::jsonb, major = false WHERE title = 'Six Months In';
UPDATE life_event_choices c SET outcome_description = 'You decide to add a little every month. No fuss, no fireworks.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"flag":"auto_invest","w":52},{"unflag":"first_invest_try"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Six Months In' AND c.choice_label = 'Add a little every month';
UPDATE life_event_choices c SET outcome_description = 'You leave it to grow.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"unflag":"first_invest_try"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Six Months In' AND c.choice_label = 'Leave it as it is';

-- 61. The Plan Is Working
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Plan Is Working', 'You look at your debt plan. You''re ahead of schedule.', 'opportunity', 0, 0, 0, 0, 'ClipboardCheck', true, '["followup","debt","flag:debt_plan","balance>=100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Plan Is Working')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Put $100 extra on it', 'Ahead of schedule, and a bit more.', 0, 0, 1, 3, 0, '[{"act":"pay_debt","n":100}]'::jsonb),
    ('Take a breather this month', 'You keep to the plan and breathe.', 0, 0, 2, 2, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You look at your debt plan. You''re ahead of schedule.', event_type = 'opportunity', icon_name = 'ClipboardCheck', conditions = '["followup","debt","flag:debt_plan","balance>=100"]'::jsonb, major = false WHERE title = 'The Plan Is Working';
UPDATE life_event_choices c SET outcome_description = 'Ahead of schedule, and a bit more.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"pay_debt","n":100}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Plan Is Working' AND c.choice_label = 'Put $100 extra on it';
UPDATE life_event_choices c SET outcome_description = 'You keep to the plan and breathe.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Plan Is Working' AND c.choice_label = 'Take a breather this month';

-- 62. Before the 0% Ends
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Before the 0% Ends', 'Your 0% interest period ends soon. After that, the normal rate kicks in.', 'opportunity', 0, 0, 0, 0, 'Timer', true, '["followup","debt","flag:zero_interest","balance>=200"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Before the 0% Ends')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay $200 extra before it ends', 'Less left when the interest comes back.', 0, 0, 1, 2, 0, '[{"act":"pay_debt","n":200}]'::jsonb),
    ('Leave it', 'You''ll deal with it then.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Your 0% interest period ends soon. After that, the normal rate kicks in.', event_type = 'opportunity', icon_name = 'Timer', conditions = '["followup","debt","flag:zero_interest","balance>=200"]'::jsonb, major = false WHERE title = 'Before the 0% Ends';
UPDATE life_event_choices c SET outcome_description = 'Less left when the interest comes back.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"pay_debt","n":200}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Before the 0% Ends' AND c.choice_label = 'Pay $200 extra before it ends';
UPDATE life_event_choices c SET outcome_description = 'You''ll deal with it then.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Before the 0% Ends' AND c.choice_label = 'Leave it';

commit;
