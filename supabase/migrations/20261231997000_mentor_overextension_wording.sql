-- Coach Chen's "overextension" message told every player to sell "that fancy car", even players with
-- no car whose debt was a student loan. It now names the player's actual biggest debt
-- ({biggest_debt}, filled in by mentor_service.check_triggers). Deploy the backend first: an older
-- backend doesn't fill {biggest_debt}, and the message would be skipped. Safe to re-run.
update public.mentor_messages
set message_template = 'Whoa {username}, you''re overextending. You owe {liability_percentage}% of everything you own, and your biggest debt is your {biggest_debt}.

That''s a house of cards. One bad month and it all collapses.

Action: Pay down your {biggest_debt} faster and don''t borrow again until it shrinks. If you own things you don''t really use, selling them can clear it sooner.

Rich people borrow to buy assets. Broke people borrow to buy liabilities disguised as assets.',
    cta_text = 'Review Loans'
where trigger_type = 'overextension';
