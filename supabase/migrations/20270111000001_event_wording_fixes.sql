-- Three life events the last pass (20270111000000) missed or got wrong.
-- 1. The Loan App Spiral: Mum's $130 is now a real loan from her (no interest, due next month) that goes to the
--    loan app. It took the player's own cash before, and could pay a different debt. Only dealt while an app is owed
--    (the "loan_app_debt" condition needs the new backend; until it's deployed, this event simply isn't dealt).
-- 2. The Car Insurance Hike: shopping around now really saves $10 a month, or leaves you with the $20 rise.
-- 3. The Waiting Room Olympics: the $30 lunch is paid for.
-- Safe to re-run: every line only matches the old version. Cards already dealt this week keep their old version.
begin;

update public.life_event_choices c
set outcome_description = v.new_text, effects = v.new_fx::jsonb
from public.life_events e, (values
  ('The Loan App Spiral', 'Borrow from family and repay the app',
   '[{"n": 130, "act": "pay_debt"}, {"d": -5, "m": "mom"}, {"unflag": "loan_app"}]',
   'Mum lends you $130, and it goes on the app loan. You owe her instead, by next month. She charges no interest, only questions.',
   '[{"n": 130, "act": "borrow", "name": "Loan from Mum", "rate": 0, "months": 1}, {"n": 130, "act": "pay_debt", "name": "loan app"}, {"d": -5, "m": "mom"}, {"unflag": "loan_app"}]'),
  ('The Car Insurance Hike', 'Shop around',
   '[{"do": [{"say": "Same cover, $10 cheaper than before."}], "else": [{"say": "Everyone quotes the same. You stay."}], "chance": 0.6}]',
   'You spend an evening comparing quotes.',
   '[{"do": [{"income": 10}, {"say": "Same cover, $10 a month cheaper than before the rise."}], "else": [{"income": -20}, {"say": "Everyone quotes the same. You stay, and pay the extra $20 a month."}], "chance": 0.6}]'),
  ('The Waiting Room Olympics', 'Break the silence',
   '[{"do": [{"act": "hired"}, {"say": "You get it. You buy the lunch. Best $30 you''ve ever spent."}], "else": [], "chance": 0.4}]',
   '"Whoever gets it buys lunch," you say. Everyone laughs. Everyone interviews better.',
   '[{"do": [{"act": "hired"}, {"cash": -30}, {"say": "You get it. You buy the lunch. Best $30 you''ve ever spent."}], "else": [], "chance": 0.4}]')
) as v(title, label, old_fx, new_text, new_fx)
where c.life_event_id = e.id and e.title = v.title and c.choice_label = v.label and c.effects = v.old_fx::jsonb;

update public.life_events set conditions = '["flag:loan_app", "loan_app_debt"]'::jsonb
where title = 'The Loan App Spiral' and conditions = '["flag:loan_app"]'::jsonb;

commit;
