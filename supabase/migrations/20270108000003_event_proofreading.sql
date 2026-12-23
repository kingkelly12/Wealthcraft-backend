-- Proofreading: every older life event read line by line, and the slips corrected.
-- 1. Grammar, typos, and lines that contradicted themselves or the player's life.
-- 2. Conditions for a few that name a length of time; three events that were in twice are retired.
-- 3. Titles last, because everything above finds events by their old title.
-- Run after 20270108000000_event_timing_fixes.sql. Safe to re-run: each line only matches the old text.

begin;

update public.life_events e set description = v.new
from (values
  ('The Moving Abroad Dream', '{partner} wants to move abroad for a better life. You love your job here.', '{partner} wants to move abroad for a better life. You love your life here.'),
  ('The Second Phone', 'You spot a second phone in {partner}''s bag. {He} says it''s "for work". {He} doesn''t have a job.', 'You spot a second phone in {partner}''s bag. {He} says it''s "for work". {He} has never mentioned needing one.'),
  ('The Bucket List', 'Jordan wants to write bucket lists together: 20 things to do before you''re 40.', 'Jordan wants to write bucket lists together: 20 things to do before you''re too old to do them.'),
  ('The Babysitter', 'You found a babysitter for date night: $15 an hour.', 'You found a babysitter for a night out: $15 an hour.'),
  ('The Graduation', '{kid} is graduating. Gowns, photos, a family lunch, and your mum in the front row crying.', '{kid} is graduating. Gowns, photos, a family lunch, and you in the front row, crying.'),
  ('Jordan''s Surprise Party', 'Jordan''s 30th is coming. You want to throw a surprise party.', 'Jordan''s birthday is coming. You want to throw a surprise party.'),
  ('The First Year of Marriage', 'You''ve been married for a year. Some days it''s magic. Some days it''s laundry.', 'The first year of marriage. Some days it''s magic. Some days it''s laundry.'),
  ('Blocking {Ex}', 'Every time {ex} posts, you spiral. Jordan says block them.', 'Every time {ex} posts, you spiral. Jordan says block {ex_him}.'),
  ('The Bonus Goes to the Card', '{company} paid a $400 bonus this month. Your card is still not paid off.', '{company} paid a $400 bonus this month. You still owe money.'),
  ('The Child Support Change', 'You lost income this year. You could ask the court to lower your child support.', 'Money has been tight this year. You could ask the court to lower your child support.'),
  ('Work Anniversary Post', 'Your work app reminds everyone it''s your two-year anniversary. 40 people say "congrats!". You got nothing else.', 'Your work app reminds everyone that it''s your two-year anniversary. 40 people say "congrats!". You got nothing else.'),
  ('Payroll Is Late', 'Salaries at {company} are a week late "because of a system upgrade". Rent is due Monday.', 'Salaries at {company} are a week late "because of a system upgrade". Bills are due Monday.'),
  ('The Emergency Fund', 'A money video says you should have 3 months of costs saved "for emergencies". You have $36.', 'A money video says you should have 3 months of costs saved "for emergencies". You have enough for three sandwiches.'),
  ('The County Land Rates', 'The county sends your land rates bill, plus a penalty for last year you never got a letter for.', 'The county sends your land rates bill, plus a penalty from last year that you never got a letter about.'),
  ('Your Post Went Viral', 'You posted a photo of your cat looking confused. It went viral. 300,000 likes.', 'You posted a photo of a very confused goat at the market. It went viral. 300,000 likes.'),
  ('Your Parents Argue About Money', 'You hear your parents arguing about the bills through the wall. It''s about money again.', 'Through the wall, you hear your parents arguing about the bills. Again.'),
  ('The Building Gets a Gym', 'The landlord turned the old storeroom in the basement to a gym. Rent goes up $20 for everyone.', 'The landlord has opened a gym in the old basement storeroom. Rent goes up $20 for everyone.'),
  ('Investing or Paying Debt?', 'You''re investing, and you''re also paying 24% on a card. The card costs more than your investments earn.', 'You''re investing, and you''re also paying high interest on a debt. The debt costs more than your investments earn.'),
  ('The Uncle With Opinions', 'At lunch, your uncle shares his opinions on your job, your hair and your life choices.', 'At lunch, your uncle shares his opinions on your career, your hair and your life choices.'),
  ('The Valuation Letter', 'A bank values your area again. Your house is worth a good chunk more than you paid. On paper, you''re richer.', 'A bank has valued the houses in your area again. Your house is worth a good chunk more than you paid. On paper, you''re richer.'),
  ('Mum''s Birthday', 'Your siblings want to split a nice gift for mum. Your share is $60.', 'Your siblings want to split a nice gift for Mum. Your share is $60.'),
  ('The Big Cash Tip', 'A side gig customer tips you $50 and says "you remind me of my son".', 'A side gig customer tips you $50 and says "you remind me of my kid".'),
  ('The Ultimatum', 'Two years together. {partner} says {he} wants to know where this is going: "Marry me or let me go."', 'You''ve been together a while. {partner} says {he} wants to know where this is going: "Marry me or let me go."'),
  ('Your Paid-Off Debt', 'You just made the last payment on a debt you''ve had for two years.', 'You just made the last payment on a debt you''ve carried for what feels like forever.'),
  ('The Career Plateau', 'You''ve been in the same role for eight years. Younger colleagues are being promoted past you.', 'You''ve been in the same role for what feels like forever. Younger colleagues are being promoted past you.'),
  ('The Hiking Group', 'A colleague invites you to her hiking group. They hike every second Sunday.', 'A friend of a friend invites you to her hiking group. They hike every second Sunday.'),
  ('The Card Alert', 'Your card payment is due. You can pay the minimum, or $50 more.', 'A debt payment is due. You can pay the usual amount, or $50 more.'),
  ('Your Child Wants Their Own Room', '{Kid} wants their own room, with paint colours chosen by them. The colour is called "Volcano".', '{Kid} wants {kid_his} own room, and has already picked the paint. The colour is called "Volcano".'),
  ('Renewing Your Vows', 'Five years in, {partner} wants to renew your vows with a small party.', '{partner} wants to renew your vows with a small party. {He} says once wasn''t enough.'),
  ('The Jealous Friend', 'You got a promotion. One friend''s congratulations sounded more like an insult.', 'You shared some good news. One friend''s congratulations sounded more like an insult.'),
  ('The Neighbour''s Wi-Fi', 'Your internet is down. Your neighbour''s Wi-Fi is called "Password Is Banana". It''s not protected.', 'Your internet is down. Your neighbour''s Wi-Fi is called "Password Is Banana". And it is.'),
  ('Your Staff Want a WhatsApp Group', 'Your team at {business} suggest a group chat to swap shifts. You''ll be in it.', 'Your team at {business} suggests a group chat to swap shifts. You''ll be in it.')
) as v(title, old, new)
where e.title = v.title and e.description = v.old;

update public.life_event_choices c set choice_label = v.new
from public.life_events e, (values
  ('Should You Quit to Start Something?', 'Quit dramatically', 'Draft a dramatic resignation'),
  ('The Laundry Mountain', 'Buy new ones', 'Buy new pairs'),
  ('The Emergency Fund', 'Move $300 to savings', 'Start with $5 a week'),
  ('Investing or Paying Debt?', 'Put $300 on the card', 'Put $300 on the debt'),
  ('The Card Alert', 'Pay the minimum', 'Pay the usual')
) as v(title, old, new)
where c.life_event_id = e.id and e.title = v.title and c.choice_label = v.old;

update public.life_event_choices c set outcome_description = v.new
from public.life_events e, (values
  ('Back Home After University', 'Six months, $50 a month towards food, and a job by month four.', 'Four months, $50 a month towards food, and then a job.'),
  ('The Babysitter', 'Four hours of being a couple again.', 'Four hours of adult conversation. Nobody asks you to cut up their food.'),
  ('The Business Opportunity', 'It is a $500 starter kit of shakes. You are now "building an empire" from a garage full of shakes.', 'It is a $500 starter kit of shakes. You are now "building an empire" from a garage full of powder.'),
  ('The First Year of Marriage', 'A letter about the year. {He} keeps it in a drawer.', 'A letter about the year so far. {He} keeps it in a drawer.'),
  ('The Anniversary', 'A picnic in the spot of your first date, the same snacks, a letter. {He} cries a little.', 'A picnic in the same spot as your first date, the same snacks, a letter. {He} cries a little.'),
  ('Trick or Treaters', '$15 of sweets. A tiny dinosaur says "thank you, sir" and roars. Your heart melts.', '$15 of sweets. A tiny dinosaur says "thank you" and roars. Your heart melts.'),
  ('The Old Photos', 'Same pose, same place, ten years older. It''s perfect.', 'Same pose, same place, years older. It''s perfect.'),
  ('The Laundry Mountain', 'New underwear instead of washing the old ones. The mountain grows.', 'You buy new underwear instead of washing the old. The mountain grows.'),
  ('Networking Event', 'You talk to five people, follow up with three the next day.', 'You talk to five people and follow up with three the next day.'),
  ('Closure Coffee', 'You don''t need closure from them.', 'You don''t need closure from {ex_him}.'),
  ('Too Soon to Say It?', 'Mid-podcast summary, you say it.', 'Halfway through {his} podcast summary, you say it.'),
  ('The Payday Splurge', 'A week later, you don''t.', 'A week later, you can''t remember why you wanted them.'),
  ('The Emergency Fund', 'Your current account feels lighter. Your shoulders feel lighter too. Interesting.', 'It''s not much. Next week it''ll be $5 more. Your shoulders already feel lighter. Interesting.'),
  ('Your Post Went Viral', 'Your cat now has more followers than you.', 'The goat now has a fan page with more followers than you.'),
  ('Bringing a Date Home', 'Grandma asks {partner} about their intentions within four minutes. It goes well, somehow.', 'Grandma asks {partner} about {his} intentions within four minutes. It goes well, somehow.'),
  ('Bringing a Date Home', 'Safer. Your mother asks why she''s being hidden from.', 'Safer. Your mother asks what you''re hiding.'),
  ('The Smoke Alarm Battery', 'Silence, and a working alarm. A dollar''s worth of safety.', 'Silence, and a working alarm. Three dollars'' worth of safety.'),
  ('Investing or Paying Debt?', 'The card shrinks. That''s a guaranteed 24% return.', 'The debt shrinks. Every dollar saves its interest, guaranteed.'),
  ('Overdraft Fee', 'You plead poverty and they waive the fee. First-time lucky.', 'You plead poverty and they waive the fee. First time lucky.'),
  ('Tax Season Catches Up', 'She sorts out three years of receipts in a shoebox and charges you for every one. Worth it.', 'She sorts out a shoebox full of receipts and charges you for every one. Worth it.'),
  ('{Ex} at the Supermarket', 'You hide. They saw you.', 'You hide. {Ex_he} saw you.'),
  ('Mom Wants Rent Money', 'You fill the fridge every Saturday. She says it''s fine. Her face says "it''s okay".', 'You fill the fridge every Saturday. She says "it''s fine". Her face says "we''ll see".'),
  ('Your Cousin Needs a Job', 'He''s charming, late and eats the stock.', 'He''s charming, he''s late and he eats the stock.'),
  ('The Settlement Offer', 'One less debt. Your report shows "settled".', '$300 off, and your report shows "settled".'),
  ('{Ex} Has a New Partner', 'You mute them. It stings less every day.', 'You mute {ex_him}. It stings less every day.'),
  ('{Ex} Has a New Partner', 'You look at every photo. Then their partner''s profile. Then their partner''s cousin''s.', 'You look at every photo. Then the new partner''s profile. Then the new partner''s cousin''s.'),
  ('The Fractional Shares App', 'Your $5 stays a $5. Safe, if a little boring.', 'Your $5 stays $5. Safe, if a little boring.'),
  ('The Long-Distance Friend', 'Sunday 10am your time, 7am theirs. They join in bed with coffee. It''s the best hour of the week.', 'Sunday 10am your time, 7pm theirs. You have breakfast, they have dinner. It''s the best hour of the week.'),
  ('Your Paid-Off Debt', 'You never missed the money before, so you won''t miss it now. Savings grow.', 'You''ve managed without that money so far, so you won''t miss it now. Savings grow.'),
  ('The Passport Renewal', 'Six hours of queuing. Done.', 'A $40 fee and six hours of queuing. Done.'),
  ('Wordle Streak Panic', 'You get it in five. Streak alive. You will tell people about this.', 'You get it in five guesses. Streak alive. You will tell people about this.'),
  ('The Card Alert', 'The minimum. The interest keeps growing.', 'The usual. The interest keeps growing.'),
  ('Friendship Bracelet Trading', 'You get given three anyway. The fans are kind. You cry during the slow song.', 'You''re given three anyway. The fans are kind. You cry during the slow song.'),
  ('The Remote Site Rotation', 'Four weeks of early starts and card games. You come back browner and richer.', 'Four weeks of early starts and card games. You come back tired, tanned and richer.'),
  ('Your Sibling Moves In', 'Six weeks, $50 a week towards food. It works, mostly.', 'Four weeks, $50 a week towards food. It works, mostly.')
) as v(title, old, new)
where c.life_event_id = e.id and e.title = v.title and c.outcome_description = v.old;

-- What happens next (the "say" lines inside effects).
update public.life_event_choices c set effects = replace(c.effects::text, v.old, v.new)::jsonb
from public.life_events e, (values
  ('Back Home After University', '{kid} chips in $200 over the months.', '{kid} chips in $200 over the four months.'),
  ('Your Friend Is Dating Your Ex', 'They stop seeing them, for you.', 'They stop seeing {ex_him}, for you.'),
  ('The Wedding Guest', 'They type it in your phone themselves, with a heart. You stop pretending to watch the first dance.', 'They type it on your phone themselves, with a heart. You stop pretending to watch the first dance.'),
  ('Payroll Is Late', 'They advance half. Rent is paid.', 'They advance half. The bills are paid.'),
  ('Payroll Paid You Twice', 'Next month they take it all back at once. Your rent bounces, with a $60 fee.', 'Next month they take it all back at once. A payment bounces, with a $60 fee.'),
  ('Your Sibling Moves In', 'Your sibling chips in $200 over six weeks.', 'Your sibling chips in $200 over the four weeks.')
) as v(title, old, new)
where c.life_event_id = e.id and e.title = v.title and position(v.old in c.effects::text) > 0;

update public.life_event_choices c set effects = replace(c.effects::text, v.old, v.new)::jsonb
from public.life_events e, (values
  ('Payroll Is Late', 'No advance. Your rent goes in three days late.', 'No advance. A bill goes in three days late.')
) as v(title, old, new)
where c.life_event_id = e.id and e.title = v.title and position(v.old in c.effects::text) > 0;

-- "Two-year anniversary", "every day for 11 weeks", work events for people with a job,
-- a score that "just passed 750", a red or record market.
-- The last three are in 20261231999998_money_events.sql: nothing happens here if that hasn't been run.
update public.life_events e set conditions = v.conditions
from (values
  ('Work Anniversary Post', '["tenure:23-30"]'::jsonb),
  ('You Haven''t Had a Day Off in Months', '["business", "biz_owned:3"]'::jsonb),
  ('The Career Sacrifice', '["stage:married", "employed"]'::jsonb),
  ('The Office Secret Santa Gift', '["employed"]'::jsonb),
  ('750', '["credit>=750"]'::jsonb),
  ('Your Portfolio Is Red', '["invests", "just:market_down"]'::jsonb),
  ('Record High', '["invests", "just:market_up"]'::jsonb)
) as v(title, conditions)
where e.title = v.title;
update public.life_events set description = replace(description, 'Their feet grow', '{Kid_his} feet grow')
where title = 'The Kids'' School Shoes';
update public.life_events set description = replace(description, 'are down 15% this month.', 'are down 15%.')
where title = 'Your Portfolio Is Red';

-- In twice, under an old name and a new one. The new one stays.
update public.life_events set is_active = false
where title in ('Your Partner Wants to Change the Menu', 'The Grand Opening Anniversary', 'The Cow Is Sick');

update public.life_events e set title = v.new
from (values
  ('Skateboarding at 25', 'Skateboarding as an Adult'),
  ('Mum''s Birthday', 'A Gift for Mum'),
  ('The Card Alert', 'Payment Due Date')
) as v(old, new)
where e.title = v.old and not exists (select 1 from public.life_events x where x.title = v.new);

commit;
