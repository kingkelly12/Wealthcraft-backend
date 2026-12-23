-- Life events that turned up at the wrong time, or twice.
-- 1. Conditions so each waits for its moment ("three weeks since the interview" needs weeks without a job).
-- 2. Near-copies retired (the better version of each stays).
-- 3. Five lines that read wrongly for a woman or a girl.
-- Deploy the backend first: older code doesn't know jobless:, debts: and just:, and would never deal these.
-- Safe to re-run.

begin;

update public.life_events e set conditions = v.conditions
from (values
  ('Unemployment Blues', '["no_job", "jobless:6"]'::jsonb),
  ('The Second Income', '["stage:married", "!job", "just:job_lost"]'::jsonb),
  ('Ghosted by an Employer', '["no_job", "jobless:5"]'::jsonb),
  ('The Ghosted Final Round', '["!employed", "jobless:4"]'::jsonb),
  ('The Gap on Your CV', '["!employed", "jobless:8"]'::jsonb),
  ('The Call Back', '["!employed", "jobless:4"]'::jsonb),
  ('Your Paid-Off Debt', '["just:loan_cleared"]'::jsonb),
  ('The Debt Collector Called Your Mum', '["debt"]'::jsonb),
  ('The Debt Counsellor', '["debt"]'::jsonb),
  ('The Debt Snowball', '["debts:2"]'::jsonb),
  ('The Stacked Pay-Later Plans', '["debt"]'::jsonb),
  ('Borrowing to Repay', '["debt", "balance<300"]'::jsonb),
  ('The Consolidation Loan', '["debts:3"]'::jsonb),
  ('Your Net Worth Is Negative', '["debt", "balance<1000"]'::jsonb),
  ('Overdraft Fee', '["balance<50"]'::jsonb),
  ('The Emergency Fund', '["balance<100"]'::jsonb),
  ('Your Savings Shrank', '["balance>=2000"]'::jsonb),
  ('Your Interest Got Taxed', '["balance>=5000"]'::jsonb),
  ('The Deposit Return', '["just:moved_back"]'::jsonb),
  ('The CRB Listing', '["credit<650"]'::jsonb),
  ('Markets in Chaos', '["just:market_down"]'::jsonb),
  ('Credit Limit Raised', '["flag:credit_card"]'::jsonb),
  ('Moving Boxes Everywhere', '["rental", "just:moved"]'::jsonb),
  ('Back Home After a Breakup', '["!rental", "!owner", "ex", "just:breakup"]'::jsonb)
) as v(title, conditions)
where e.title = v.title;

-- They now come within weeks of the move or the crash, so the wording has to agree.
update public.life_events set description = replace(description, 'You moved in three months ago.', 'You moved in weeks ago.')
where title = 'Moving Boxes Everywhere';
update public.life_events set description = replace(description, 'Your investments are down 20% this month.', 'Your investments just had a horrible week.')
where title = 'Markets in Chaos';

-- 3. "his" on its own turned into "her" (not "hers") for women and girls: reworded.
update public.life_event_choices c set outcome_description = replace(c.outcome_description, v.old, v.new)
from public.life_events e, (values
  ('The Money Talk', '{He} tells you {his}.', '{He} does the same.'),
  ('The Co-Parenting Calendar', 'Even years yours, odd years {ex_his}.', 'You get even years, {ex} gets odd ones.'),
  ('The Family Holiday Dispute', 'This year {his}, next year yours.', 'This year {his} family, next year yours.'),
  ('The Science Fair', 'It''s {kid_his}.', '{Kid_he} made it all {kid_himself}.')
) as v(title, old, new)
where c.life_event_id = e.id and e.title = v.title;

update public.life_event_choices c set choice_label = 'Swap passwords'
from public.life_events e
where c.life_event_id = e.id and e.title = 'Phone Passwords' and c.choice_label = 'Give it, and ask for {his}';

-- Four were in twice, once with "Mum" and once with "Mom": the older copy goes. Its title changes too, because
-- 20270108000004_mum_everywhere.sql gives the one that stays the same name.
update public.life_events e set is_active = false, title = e.title || ' (old copy)'
where e.title in ('Your Mum''s Old Dream', 'Your Mum Wants to Help Out', 'Mum''s Retirement Plans', 'Mum Wants Rent Money')
  and exists (select 1 from public.life_events x where x.title = replace(e.title, 'Mum', 'Mom'));

update public.life_events set is_active = false
where title in (
  'The Interview Outfit Dilemma',
  'The Unpaid Trial Task',
  'The Curfew at 25',
  'The Lost Luggage',
  'The Sunburn',
  'Wrong Group Chat'
);

commit;
