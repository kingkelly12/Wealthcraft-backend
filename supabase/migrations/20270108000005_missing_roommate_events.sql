-- Two roommate follow-ups that never reached the live game: "Three's a Crowd" (your partner moves in while you
-- have a roommate) and "Your Roommate Moves Out" (four weeks after you give notice; it's what ends the flat share).
-- Same text as scripts/events/story/07_home.txt. Can run at any point after deploying. Safe to re-run.

begin;

-- 1. Three's a Crowd
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Three''s a Crowd', 'You, {partner} and your roommate share one bathroom, one fridge and one very full sofa. The rent split three ways is great. The queue for the shower isn''t.', 'challenge', 0, 0, 0, 0, 'Users', true, '["followup","cohabiting","has_roommate"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Three''s a Crowd')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Keep sharing, all three of you', 'A rota for the bathroom, a shelf each in the fridge, and the cheapest rent you''ve ever paid.', 0, 0, 1, -2, 0, '[{"m":"friends","d":5},{"m":"partner","d":-5}]'::jsonb),
    ('Ask your roommate to move out', 'It''s an awkward conversation. You give them four weeks and help them look for a place.', 0, 0, 2, 2, 0, '[{"act":"roommate_notice"},{"m":"partner","d":10},{"m":"friends","d":-5}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'You, {partner} and your roommate share one bathroom, one fridge and one very full sofa. The rent split three ways is great. The queue for the shower isn''t.', event_type = 'challenge', icon_name = 'Users', conditions = '["followup","cohabiting","has_roommate"]'::jsonb, major = false WHERE title = 'Three''s a Crowd';
UPDATE life_event_choices c SET outcome_description = 'A rota for the bathroom, a shelf each in the fridge, and the cheapest rent you''ve ever paid.', cost = 0, benefit = 0, impact_sanity = -2, impact_income = 0, effects = '[{"m":"friends","d":5},{"m":"partner","d":-5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Three''s a Crowd' AND c.choice_label = 'Keep sharing, all three of you';
UPDATE life_event_choices c SET outcome_description = 'It''s an awkward conversation. You give them four weeks and help them look for a place.', cost = 0, benefit = 0, impact_sanity = 2, impact_income = 0, effects = '[{"act":"roommate_notice"},{"m":"partner","d":10},{"m":"friends","d":-5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Three''s a Crowd' AND c.choice_label = 'Ask your roommate to move out';

-- 2. Your Roommate Moves Out
WITH e AS (
    INSERT INTO life_events (title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major)
    SELECT 'Your Roommate Moves Out', 'Moving day. Your roommate''s boxes are in the hallway and their van is double-parked outside.', 'neutral', 0, 0, 0, 0, 'Box', true, '["followup","has_roommate"]'::jsonb, false
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = 'Your Roommate Moves Out')
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
    ('Help them move', 'You carry boxes, buy them lunch and promise to visit. The flat feels bigger, and quieter.', 20, 0, 1, 3, 0, '[{"act":"roommate_out"},{"m":"friends","d":5}]'::jsonb),
    ('Say goodbye at the door', 'A quick hug at the door. Then the flat is very quiet.', 0, 0, 2, 1, 0, '[{"act":"roommate_out"}]'::jsonb)
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET description = 'Moving day. Your roommate''s boxes are in the hallway and their van is double-parked outside.', event_type = 'neutral', icon_name = 'Box', conditions = '["followup","has_roommate"]'::jsonb, major = false WHERE title = 'Your Roommate Moves Out';
UPDATE life_event_choices c SET outcome_description = 'You carry boxes, buy them lunch and promise to visit. The flat feels bigger, and quieter.', cost = 20, benefit = 0, impact_sanity = 3, impact_income = 0, effects = '[{"act":"roommate_out"},{"m":"friends","d":5}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Roommate Moves Out' AND c.choice_label = 'Help them move';
UPDATE life_event_choices c SET outcome_description = 'A quick hug at the door. Then the flat is very quiet.', cost = 0, benefit = 0, impact_sanity = 1, impact_income = 0, effects = '[{"act":"roommate_out"}]'::jsonb
FROM life_events e WHERE c.life_event_id = e.id AND e.title = 'Your Roommate Moves Out' AND c.choice_label = 'Say goodbye at the door';

commit;
