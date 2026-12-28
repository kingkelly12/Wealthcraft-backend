-- =============================================================================
-- Nine older debt events: only for players with enough cash for the payment they describe. "What Did I Buy, Again?"
-- and "The Smallest Win" no longer take the money twice. "The Settlement Offer" no longer says the debt is closed.
-- Live as soon as this runs (no deploy needed). Safe to re-run.
-- Generated from scripts/events/story/23_extra.txt and 24_good_timing.txt.
-- =============================================================================

begin;

-- Three choices renamed first: the updates below find a choice by its label.
UPDATE life_event_choices c SET choice_label = 'Pay the $300'
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Settlement Offer' AND c.choice_label = 'Pay and close it';
UPDATE life_event_choices c SET choice_label = 'Pay $30 extra while it stings'
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'What Did I Buy, Again?' AND c.choice_label = 'Pay a bit extra while it stings';
UPDATE life_event_choices c SET choice_label = 'Aim $25 at the next one'
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Smallest Win' AND c.choice_label = 'Aim its payment at the next one';

-- 1. Debt Diary, Month Three
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Debt Diary, Month Three', 'Three months of the debt diary. Every page is a bit smaller than the last.', 'neutral', 0, 0, 0, 0, 'ClipboardCheck', true, '["followup","debt","balance>=150"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Debt Diary, Month Three')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Add $150 extra this month', 'A big number in the diary, and a smaller debt.', 0, 0, 1, 3, 0, '[{"act":"pay_debt","n":150}]'::jsonb),
    ('Keep the normal payments', 'Slow and steady.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Three months of the debt diary. Every page is a bit smaller than the last.', event_type = 'neutral', icon_name = 'ClipboardCheck', conditions = '["followup","debt","balance>=150"]'::jsonb, major = false WHERE title = 'Debt Diary, Month Three';
UPDATE life_event_choices c SET outcome_description = 'A big number in the diary, and a smaller debt.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"pay_debt","n":150}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Debt Diary, Month Three' AND c.choice_label = 'Add $150 extra this month';
UPDATE life_event_choices c SET outcome_description = 'Slow and steady.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Debt Diary, Month Three' AND c.choice_label = 'Keep the normal payments';

-- 2. Payment Due Date
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Payment Due Date', 'A debt payment is due. You can pay the usual amount, or $50 more.', 'challenge', 0, 0, 0, 0, 'CreditCard', true, '["debt","balance>=50","balance<300"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Payment Due Date')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay $50 more', 'Tight week, smaller debt.', 0, 0, 1, 1, 0, '[{"act":"pay_debt","n":50}]'::jsonb),
    ('Pay the usual', 'The usual. The interest keeps growing.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A debt payment is due. You can pay the usual amount, or $50 more.', event_type = 'challenge', icon_name = 'CreditCard', conditions = '["debt","balance>=50","balance<300"]'::jsonb, major = false WHERE title = 'Payment Due Date';
UPDATE life_event_choices c SET outcome_description = 'Tight week, smaller debt.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"act":"pay_debt","n":50}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Payment Due Date' AND c.choice_label = 'Pay $50 more';
UPDATE life_event_choices c SET outcome_description = 'The usual. The interest keeps growing.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Payment Due Date' AND c.choice_label = 'Pay the usual';

-- 3. Gig Money to Debt
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Gig Money to Debt', 'This month''s side gig money is extra. You could put it all on your debt.', 'opportunity', 0, 0, 0, 0, 'Coins', true, '["debt","gig","balance>=200"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Gig Money to Debt')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Put $200 on the debt', 'Every gig this month went to your debt.', 0, 0, 1, 2, 0, '[{"act":"pay_debt","n":200}]'::jsonb),
    ('Keep it as fun money', 'Your fun money is very fun this month.', 0, 0, 2, 3, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'This month''s side gig money is extra. You could put it all on your debt.', event_type = 'opportunity', icon_name = 'Coins', conditions = '["debt","gig","balance>=200"]'::jsonb, major = false WHERE title = 'Gig Money to Debt';
UPDATE life_event_choices c SET outcome_description = 'Every gig this month went to your debt.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"pay_debt","n":200}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Gig Money to Debt' AND c.choice_label = 'Put $200 on the debt';
UPDATE life_event_choices c SET outcome_description = 'Your fun money is very fun this month.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Gig Money to Debt' AND c.choice_label = 'Keep it as fun money';

-- 4. The Settlement Offer
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Settlement Offer', 'A lender wants $300 from you today. The catch is in the small print: it''ll show on your report as a "part settlement".', 'challenge', 0, 0, 0, 0, 'FileText', true, '["debt","credit<600","balance>=300"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Settlement Offer')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay the $300', '$300 off what you owe, and two words on your report you''d rather not explain.', 0, 0, 1, 3, 0, '[{"act":"pay_debt","n":300},{"m":"credit","d":-5}]'::jsonb),
    ('Keep paying in full', 'You''ll pay it all, slowly, the normal way. Your report will thank you.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'A lender wants $300 from you today. The catch is in the small print: it''ll show on your report as a "part settlement".', event_type = 'challenge', icon_name = 'FileText', conditions = '["debt","credit<600","balance>=300"]'::jsonb, major = false WHERE title = 'The Settlement Offer';
UPDATE life_event_choices c SET outcome_description = '$300 off what you owe, and two words on your report you''d rather not explain.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"pay_debt","n":300},{"m":"credit","d":-5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Settlement Offer' AND c.choice_label = 'Pay the $300';
UPDATE life_event_choices c SET outcome_description = 'You''ll pay it all, slowly, the normal way. Your report will thank you.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Settlement Offer' AND c.choice_label = 'Keep paying in full';

-- 5. Investing or Paying Debt?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Investing or Paying Debt?', 'You''re investing, and you''re also paying high interest on a debt. The debt costs more than your investments earn.', 'challenge', 0, 0, 0, 0, 'Scale', true, '["invests","debt","balance>=300"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Investing or Paying Debt?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Put $300 on the debt', 'The debt shrinks. Every dollar saves its interest, guaranteed.', 0, 0, 1, 2, 0, '[{"act":"pay_debt","n":300}]'::jsonb),
    ('Keep both going', 'Balance is good. Interest is expensive.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You''re investing, and you''re also paying high interest on a debt. The debt costs more than your investments earn.', event_type = 'challenge', icon_name = 'Scale', conditions = '["invests","debt","balance>=300"]'::jsonb, major = false WHERE title = 'Investing or Paying Debt?';
UPDATE life_event_choices c SET outcome_description = 'The debt shrinks. Every dollar saves its interest, guaranteed.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"pay_debt","n":300}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Investing or Paying Debt?' AND c.choice_label = 'Put $300 on the debt';
UPDATE life_event_choices c SET outcome_description = 'Balance is good. Interest is expensive.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Investing or Paying Debt?' AND c.choice_label = 'Keep both going';

-- 6. No More Minimums
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'No More Minimums', 'You''ve stopped paying the minimum. Every month, a bit more.', 'neutral', 0, 0, 0, 0, 'CreditCard', true, '["debt","flag:debt_plan","balance>=100"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'No More Minimums')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Add $100 this month', 'A big chunk off the dearest debt.', 0, 0, 1, 3, 0, '[{"act":"pay_debt","n":100}]'::jsonb),
    ('Hold steady', 'Steady is still progress.', 0, 0, 2, 1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You''ve stopped paying the minimum. Every month, a bit more.', event_type = 'neutral', icon_name = 'CreditCard', conditions = '["debt","flag:debt_plan","balance>=100"]'::jsonb, major = false WHERE title = 'No More Minimums';
UPDATE life_event_choices c SET outcome_description = 'A big chunk off the dearest debt.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"pay_debt","n":100}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'No More Minimums' AND c.choice_label = 'Add $100 this month';
UPDATE life_event_choices c SET outcome_description = 'Steady is still progress.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'No More Minimums' AND c.choice_label = 'Hold steady';

-- 7. The Last Loan App
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Last Loan App', 'You still owe a loan app. It''s the dearest debt you have.', 'opportunity', 0, 0, 0, 0, 'Smartphone', true, '["loan_app_debt","flag:loan_app","balance>=200"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Last Loan App')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Clear $200 of it now', 'You pay. You delete the app.', 0, 0, 1, 3, 0, '[{"act":"pay_debt","n":200},{"unflag":"loan_app"}]'::jsonb),
    ('Pay it off slowly', 'The interest keeps ticking.', 0, 0, 2, 0, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You still owe a loan app. It''s the dearest debt you have.', event_type = 'opportunity', icon_name = 'Smartphone', conditions = '["loan_app_debt","flag:loan_app","balance>=200"]'::jsonb, major = false WHERE title = 'The Last Loan App';
UPDATE life_event_choices c SET outcome_description = 'You pay. You delete the app.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"pay_debt","n":200},{"unflag":"loan_app"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Last Loan App' AND c.choice_label = 'Clear $200 of it now';
UPDATE life_event_choices c SET outcome_description = 'The interest keeps ticking.', cost = 0, benefit = 0, impact_sanity = 0, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Last Loan App' AND c.choice_label = 'Pay it off slowly';

-- 8. What Did I Buy, Again?
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'What Did I Buy, Again?', 'You''ll be paying this debt for months. You''ve just realised you can''t quite remember what you bought with it.', 'neutral', 0, 0, 0, 0, 'Package', true, '["just:new_debt","debt","balance>=30"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'What Did I Buy, Again?')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Pay $30 extra while it stings', 'Every dollar now is one that never grows teeth.', 0, 0, 1, 3, 0, '[{"act":"pay_debt","n":30},{"m":"credit","d":3}]'::jsonb),
    ('Remember, and be sad', 'It was mostly taxis. Taxis to the bank.', 0, 0, 2, -1, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You''ll be paying this debt for months. You''ve just realised you can''t quite remember what you bought with it.', event_type = 'neutral', icon_name = 'Package', conditions = '["just:new_debt","debt","balance>=30"]'::jsonb, major = false WHERE title = 'What Did I Buy, Again?';
UPDATE life_event_choices c SET outcome_description = 'Every dollar now is one that never grows teeth.', cost = 0, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"pay_debt","n":30},{"m":"credit","d":3}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'What Did I Buy, Again?' AND c.choice_label = 'Pay $30 extra while it stings';
UPDATE life_event_choices c SET outcome_description = 'It was mostly taxis. Taxis to the bank.', cost = 0, benefit = 0, impact_sanity = -1, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'What Did I Buy, Again?' AND c.choice_label = 'Remember, and be sad';

-- 9. The Smallest Win
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'The Smallest Win', 'One debt is gone. Others remain, but this one is completely, permanently gone. You looked for it twice, just to see it not there.', 'opportunity', 0, 0, 0, 0, 'CheckCircle', true, '["just:loan_cleared","debt","balance>=25"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'The Smallest Win')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Aim $25 at the next one', 'It''s called a snowball. You always liked snowballs.', 0, 0, 1, 6, 0, '[{"act":"pay_debt","n":25},{"m":"credit","d":4}]'::jsonb),
    ('Take the evening off from worrying', 'You lie on the floor and listen to music with your whole body. Tomorrow, the next one.', 0, 0, 2, 6, 0, null::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'One debt is gone. Others remain, but this one is completely, permanently gone. You looked for it twice, just to see it not there.', event_type = 'opportunity', icon_name = 'CheckCircle', conditions = '["just:loan_cleared","debt","balance>=25"]'::jsonb, major = false WHERE title = 'The Smallest Win';
UPDATE life_event_choices c SET outcome_description = 'It''s called a snowball. You always liked snowballs.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0, effects = '[{"act":"pay_debt","n":25},{"m":"credit","d":4}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Smallest Win' AND c.choice_label = 'Aim $25 at the next one';
UPDATE life_event_choices c SET outcome_description = 'You lie on the floor and listen to music with your whole body. Tomorrow, the next one.', cost = 0, benefit = 0, impact_sanity = 6, impact_income = 0, effects = null::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'The Smallest Win' AND c.choice_label = 'Take the evening off from worrying';

commit;
