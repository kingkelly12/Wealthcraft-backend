-- =============================================================================
-- Shorter choice labels: the 53 life-event choices over 40 characters, cut to 32 or fewer, so they
-- fit the swipe card's choice buttons. Same meaning; placeholders ({partner}, {kid_him}...) kept.
-- Matched by choice id. Safe to re-run. It ends with how many choices were updated.
-- =============================================================================
with v(id, label) as (values
  ('90c7dcb0-2351-40f2-97ed-6a40353dd641'::uuid, 'Take it, pay it off monthly'),   -- was: Take it, set it to pay in full every month
  ('3ff7b592-d508-4f00-8801-f51b2cfba736'::uuid, 'Pay it, get a clearance letter'),   -- was: Pay the old debt and ask for a clearance certificate
  ('7390f89d-5035-4421-b15e-79c0622c4205'::uuid, 'Report it to police and lender'),   -- was: Report it to the police and the lender at once
  ('589238d4-1ac5-4239-8ff9-d56d9e323865'::uuid, 'Call the number on your card'),   -- was: Call your bank on the number on your card
  ('8efd169c-1033-466e-b6f6-608e1f1c6fc1'::uuid, 'Sell it, take the bus'),   -- was: Sell it for parts and use public transport
  ('2b18647b-5c46-4a98-b5d6-d41996fd9669'::uuid, 'Help with the move and rent'),   -- was: Help with the move and the first month's rent
  ('4f8618c4-923b-406d-b3b8-9c8b425fdd7e'::uuid, 'Share a tank with neighbours'),   -- was: Share a storage tank with your neighbours
  ('6352ba30-9f29-4b3d-a143-56fcc250c0df'::uuid, 'Fees first, then your parents'),   -- was: Split it: some for your parents, the fees first
  ('c628dc36-bb66-44a5-b148-cfa4a16942d9'::uuid, 'Collect everyone''s share first'),   -- was: Pay it, and collect everyone's share first
  ('bf4fcc3c-5a18-4e41-af00-9b816f56afa8'::uuid, 'Help, and ask to hang out too'),   -- was: Help, and say you'd love to hang out normally too
  ('9ff026b6-9027-4ca4-a3c4-19415b115452'::uuid, 'Pay your share, rally siblings'),   -- was: Pay your share and organise your siblings
  ('2482d8c8-f410-42db-9998-02d959a7d82b'::uuid, 'Go, pay full price and post it'),   -- was: Go, eat, pay full price and post about it
  ('84cef1dc-474d-4be4-b9b0-362df9582ef6'::uuid, 'Suggest cheaper plans'),   -- was: Suggest cheaper plans you can each pay for
  ('945c98db-4642-4f1a-b9de-7100eb16d8cf'::uuid, 'Skip it, plan a cheap weekend'),   -- was: Say you'll join next time, and plan a cheap weekend for later
  ('25d346a9-cbdf-44cf-8753-08351bb85c34'::uuid, 'Yes, with a deadline and bills'),   -- was: Yes, with a deadline and a share of the bills
  ('78981afd-609b-464a-919d-da8ab97dc258'::uuid, 'Check-up and monthly support'),   -- was: Take her to a check-up and set up a small monthly support
  ('7dac25b8-609d-4b69-88e7-65adc734e044'::uuid, 'Move hangouts to a bar'),   -- was: Move the hangouts to the rooftop or a bar
  ('19838f8d-c807-4f5a-aa92-6fb62866c585'::uuid, 'Come clean, make up the hours'),   -- was: Come clean and offer to make up the hours
  ('cb188f7f-1b92-4b45-802c-5295523476c8'::uuid, 'Call the parents, set a pick-up'),   -- was: Call the parents, then agree on a pick-up time
  ('6fdaca89-d2fc-4dec-b823-d92085d6f06a'::uuid, 'Find {kid_him}, talk tomorrow'),   -- was: Stay calm, find {kid_him}, talk in the morning
  ('d10ee2fa-75cc-47bc-99ce-eae72933e738'::uuid, 'Pay for tuition, plan together'),   -- was: Pay for tuition and make a study plan together
  ('2340a084-bb54-43fc-b0b5-707bcf74d846'::uuid, 'Save it for {kid_his} future'),   -- was: Accept it, and save it for {kid_his} future
  ('e5163770-f0c0-4e0f-9d54-ae88f396446f'::uuid, 'Take the phone away'),   -- was: Take the phone until the attitude changes
  ('2b149280-1cd7-4170-ab72-94ac1d3d0eaf'::uuid, 'Yes, with a plan and rent'),   -- was: Yes, with a plan and a small contribution
  ('597ce4c3-0016-4276-904b-1eaf9929ed47'::uuid, 'Learn new skills, ask for more'),   -- was: Learn something new and ask for a stretch role
  ('465d20e4-db97-4435-9143-f766b3352fd8'::uuid, 'Split a care home with siblings'),   -- was: Share the care home cost with your siblings
  ('d69e66e5-9fa4-4b88-bd05-939cedee414f'::uuid, 'Meet the new boss in week one'),   -- was: Book a meeting with the new manager in week one
  ('9adb24fd-4696-427d-91da-d2eb55763e09'::uuid, 'Tell {him} to go, you''ll manage'),   -- was: Tell {him} to take it, you'll make it work
  ('0ec5a52e-f3a8-49dd-8ab6-e9ea2f0a8a69'::uuid, 'Go, don''t mention {partner}'),   -- was: Go for the smoothie, don't mention {partner}
  ('ba2bd512-be8f-4f77-91fc-88330e7ffb0c'::uuid, 'Say it costs too much'),   -- was: Say it's too expensive, and leave it there
  ('675480d0-1d4c-409c-aba2-6ad93ed5d004'::uuid, 'Agree a budget, then negotiate'),   -- was: Let the families negotiate, with a budget agreed first
  ('cd1d83d9-321d-4d36-9430-ce3a24d27f27'::uuid, 'Offer six months upfront'),   -- was: Say you'll pay six months upfront instead
  ('cd78d82a-ec63-49f0-aa3a-05d1215cf71d'::uuid, 'One joint, one personal each'),   -- was: One joint account, plus a small personal one each
  ('59e509e8-b252-4c0b-9c09-dbeed797f1c6'::uuid, 'Make a plan, no more secrets'),   -- was: Make a plan together, and set a rule: no more secrets
  ('85c48365-9d91-4121-a1e3-c8e7d8c7aabe'::uuid, 'Over $200? Talk first'),   -- was: Make a rule: anything over $200, you talk first
  ('0cbbe6ce-2554-494d-86b5-4b0bddd940d1'::uuid, 'Move things up, call landlord'),   -- was: Move your things up and call the landlord
  ('21e73c1c-e1a1-471c-ba0e-b096d4ab1aa9'::uuid, 'Kids with you, {partner} pays'),   -- was: Agree: the kids live with you, {partner} pays support
  ('78cf0fa3-a69c-4394-a52d-c5bd57b136d6'::uuid, 'Kids with {partner}, you pay'),   -- was: Agree: the kids live with {partner}, you pay support
  ('7a467341-bfb9-45e0-8dd6-9c5c95ec1d25'::uuid, 'Remind {ex_him}, then court'),   -- was: Remind {ex_him} kindly, then go to court if needed
  ('1854950e-319c-4177-b91c-2a4c74a52e9c'::uuid, 'Go together, cut back after'),   -- was: Go together, and cut back for three months
  ('1244513f-0ca1-4361-b177-693c0fbcea83'::uuid, 'Start saving for a deposit'),   -- was: Start saving for the deposit together, seriously
  ('76a16e87-d999-491e-9a57-e761830df372'::uuid, 'Public school, tutor at home'),   -- was: Public school, plus books and tutoring at home
  ('00b885de-d9ad-44ea-8919-08498652e987'::uuid, 'Ask Mom and a friend for help'),   -- was: Ask Mom and a friend for one evening each
  ('5286f0c2-6aa4-4db1-a301-ef005c45b44e'::uuid, 'Report it to HR, with proof'),   -- was: Report it to HR, with dates and witnesses
  ('686f1ede-ffbe-4f9b-ba4e-29fc05e55ee1'::uuid, 'Offer a different referee'),   -- was: Ask them to call someone else from that job
  ('875d556e-8225-4e24-a2ba-29185c494070'::uuid, 'Save hard for six months'),   -- was: Make the most of it: save hard for six months
  ('5c58edc9-cac0-4c01-9932-7c67d0789c6f'::uuid, 'Get the whole building treated'),   -- was: Tell the landlord and get the building treated
  ('874cb56c-b89e-4c09-bd6c-909db44d1f4b'::uuid, 'Yes, but ask for notice first'),   -- was: Give it, and ask for notice before visits
  ('0c45a2c1-0678-41e1-895d-b4581751c94a'::uuid, 'Ask for receipts or pay by bank'),   -- was: Ask for receipts, or pay by bank transfer
  ('1af98ac1-3154-43ba-aa22-86c62798942d'::uuid, 'Rally tenants for a repair'),   -- was: Organise the tenants to push for a repair
  ('ae3a60bb-f824-4892-8cfc-a32827984465'::uuid, 'Join some weekends, not all'),   -- was: Join sometimes, suggest cheaper plans other times
  ('3cf73ba5-0196-470b-a1b7-9ab4afc1a6b2'::uuid, 'Wait a week, then decide'),   -- was: Wait a week and see if you still want them
  ('25db1da9-ca96-4ddc-8759-3306d062438e'::uuid, 'Use it and pay the minimum')   -- was: Use it for everything and pay the minimum
),
u as (
  update public.life_event_choices c set choice_label = v.label from v where c.id = v.id returning c.id
)
select 'Choices updated: ' || count(*) from u;
