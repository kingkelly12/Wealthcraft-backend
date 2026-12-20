"""
Words for running a business (app/game/business.py): what kind each business is, its emoji, the staff
who text you, and the owner texts that land 2-3 times a week.

Owner texts are (key, kinds, who, body, [reply A, reply B]):
  kinds  the kinds of business it fits ('any', or a tuple of KINDS keys; 'physical' = anything but online)
  who    'staff' (one of your team, by name), 'customer', 'supplier', 'neighbour', 'official', 'landlord', 'client'
  body   may use {staff} (their name) and {biz} (the business)
A reply is _r(label, response, sanity, cash, **fx). Money is in WEEKS OF PROFIT, so one text fits a shoe
shine stand and a hotel: cash=-0.5 costs half a usual week's profit, now. fx (applied by business.apply_reply):
  rep      reputation now (0-100 scale, starts at 50)
  demand   next week's customers, +0.1 = 10% more (a list spreads it over weeks: [0.1, 0.1, 0.1])
  cost     next week's extra costs, in weeks of profit (negative = a saving; a list spreads it)
  cap      next week's capacity, +0.2 = 20% more customers you can serve
  chance   {'p', 'yes': {...fx, 'say'}, 'no': {...fx, 'say'}}: it lands one way or the other
  lesson   a tip sent after the reply (what a real owner would take from it)
"""

# --- kinds of business -------------------------------------------------------------------------

KINDS = {
    'food':    {'label': 'Food & drink', 'emoji': '🍽️', 'role': 'cook'},
    'shop':    {'label': 'Shop',         'emoji': '🛍️', 'role': 'shop assistant'},
    'beauty':  {'label': 'Beauty',       'emoji': '💇', 'role': 'stylist'},
    'service': {'label': 'Service',      'emoji': '🧰', 'role': 'team lead'},
    'venue':   {'label': 'Venue',        'emoji': '🏛️', 'role': 'manager'},
    'farm':    {'label': 'Farm',         'emoji': '🌾', 'role': 'farmhand'},
    'online':  {'label': 'Online',       'emoji': '💻', 'role': 'assistant'},
}

# First match wins (by substring of the lower-case name), so the specific ones come first.
KIND_WORDS = (
    ('beauty', ('salon', 'barber', 'nail', 'braiding', 'day spa', 'tattoo', 'grooming')),
    ('farm', ('farm', 'apiary', 'vineyard')),
    ('online', ('online', 'agency', 'app studio', 'web design', 'ghost kitchen')),
    ('venue', ('hotel', 'hostel', 'guesthouse', 'breakfast', 'resort', 'campsite', 'venue', 'co-working', 'gym',
               'fitness', 'cinema', 'bowling', 'arcade', 'escape room', 'karaoke', 'rooftop bar', 'storage', 'plaza',
               'yoga', 'dance studio', 'climbing', 'boxing', 'martial', 'dojo')),
    ('service', ('repair', 'cleaning', 'laundry', 'lawn', 'window', 'wash', 'detailing', 'walking', 'print', 'photo',
                 'courier', 'moving', 'school', 'solar', 'tutoring', 'daycare', 'recording', 'rentals', 'taxi',
                 'car rental', 'optician', 'shoe shine', 'tailoring')),
    ('food', ('cafe', 'coffee', 'bakery', 'cupcake', 'doughnut', 'juice', 'smoothie', 'ice cream', 'food', 'truck',
              'kebab', 'grill', 'shawarma', 'pizza', 'burger', 'chicken', 'curry', 'dumpling', 'noodle', 'ramen',
              'sushi', 'taco', 'bbq', 'vegan', 'kitchen', 'restaurant', 'tea', 'chocolate', 'catering', 'brewery',
              'roastery', 'butcher', 'fishmonger')),
    ('shop', ()),   # everything else sells things
)

EMOJI_WORDS = (
    # Specific before general: 'barber' and 'nail bar' before 'bar', 'martial' before 'mart', 'marketing' before 'market'.
    ('barber', '💈'), ('nail', '💅'), ('martial', '🥋'), ('marketing', '📣'), ('pet ', '🐶'), ('petrol', '⛽'),
    ('car wash', '🚗'), ('detailing', '🧽'), ('coffee', '☕'), ('cafe', '☕'), ('roastery', '☕'), ('tea', '🍵'),
    ('bakery', '🥐'), ('cupcake', '🧁'), ('doughnut', '🍩'), ('juice', '🥤'), ('smoothie', '🥤'), ('ice cream', '🍦'),
    ('pizza', '🍕'), ('burger', '🍔'), ('taco', '🌮'), ('kebab', '🥙'), ('shawarma', '🥙'), ('chicken', '🍗'),
    ('sushi', '🍣'), ('ramen', '🍜'), ('noodle', '🍜'), ('dumpling', '🥟'), ('curry', '🍛'), ('bbq', '🍖'),
    ('chocolate', '🍫'), ('brewery', '🍺'), ('rooftop bar', '🍸'), ('butcher', '🥩'), ('fish', '🐟'), ('vegan', '🥗'),
    ('restaurant', '🍽️'), ('catering', '🍱'), ('kitchen', '🍳'), ('street food', '🌽'),
    ('braiding', '💇'), ('salon', '💇'), ('day spa', '🧖'), ('tattoo', '🖋️'),
    ('dog', '🐕'), ('phone', '📱'), ('computer', '💻'), ('electronics', '🔌'), ('print', '🖨️'),
    ('photo', '📸'), ('laundry', '🧺'), ('cleaning', '🧹'), ('window', '🪟'), ('lawn', '🌿'), ('bike', '🚲'),
    ('taxi', '🚕'), ('car rental', '🚙'), ('dealership', '🚘'), ('courier', '📦'), ('moving', '🚚'), ('driving', '🚦'),
    ('solar', '☀️'), ('tutoring', '📚'), ('language', '🗣️'), ('music', '🎸'), ('recording', '🎙️'), ('daycare', '🧸'),
    ('optician', '👓'), ('tailoring', '🧵'), ('shoe', '👞'), ('sneaker', '👟'), ('fashion', '👗'), ('vintage', '🧥'),
    ('thrift', '🧥'), ('jewellery', '💍'), ('bookshop', '📖'), ('record', '💿'), ('florist', '💐'), ('flower', '🌷'),
    ('fruit', '🍎'), ('hardware', '🔨'), ('pharmacy', '💊'), ('vending', '🥫'), ('newsstand', '📰'),
    ('market', '🛒'), ('minimart', '🛒'), ('store', '🏪'), ('hotel', '🏨'), ('hostel', '🎒'), ('guesthouse', '🏡'),
    ('breakfast', '🍳'), ('resort', '🏝️'), ('campsite', '🏕️'), ('wedding', '💒'), ('venue', '🎉'), ('co-working', '🪑'),
    ('gym', '🏋️'), ('fitness', '🏋️'), ('boxing', '🥊'), ('martial', '🥋'), ('dojo', '🥋'), ('yoga', '🧘'), ('dance', '💃'),
    ('climbing', '🧗'), ('cinema', '🎬'), ('bowling', '🎳'), ('arcade', '🕹️'), ('escape', '🔐'), ('karaoke', '🎤'),
    ('storage', '📦'), ('plaza', '🏬'), ('surf', '🏄'), ('dive', '🤿'), ('event rentals', '🎪'), ('honey', '🍯'),
    ('apiary', '🐝'), ('vineyard', '🍇'), ('mushroom', '🍄'), ('dairy', '🐄'), ('greenhouse', '🌱'), ('farm', '🚜'),
    ('app', '📲'), ('web', '🌐'),
)


def kind_of(name):
    n = (name or '').lower()
    for kind, words in KIND_WORDS:
        if not words or any(w in n for w in words):
            return kind
    return 'shop'


def emoji_of(name, kind=None):
    n = (name or '').lower()
    return next((e for w, e in EMOJI_WORDS if w in n), KINDS[kind or kind_of(name)]['emoji'])


STAFF = ('Kevin', 'Achieng', 'Brian', 'Wanjiku', 'Tasha', 'Omar', 'Faith', 'Leo', 'Zawadi', 'Moses', 'Priya',
         'Dami', 'Njeri', 'Sam', 'Lulu', 'Kip', 'Amara', 'Jay', 'Mercy', 'Theo')


def _r(label, response, sanity=0, cash=0, **fx):
    assert len(label) <= 30, label
    return {'label': label, 'response': response, 'sanity': sanity, 'cash': cash, 'fx': fx}


PHYSICAL = ('food', 'shop', 'beauty', 'service', 'venue', 'farm')
STOREFRONT = ('food', 'shop', 'beauty', 'venue')

TEXTS = [
    # --- any business ---------------------------------------------------------------------------
    ('sick_staff', 'any', 'staff',
     "I'm SO sick 🤒 I sound like a haunted kettle. can't come in today",
     [_r("Rest. I'll cover it", "you're a legend. I owe you one shift and one soup", sanity=-3, rep=1),
      _r('Can you do 4 hours?', None, chance={
          'p': 0.5,
          'yes': {'say': "fine. I'm wearing a mask and an expression of betrayal 😷"},
          'no': {'rep': -3, 'say': "I came in. I sneezed on a customer. we lost the customer"}},
          lesson="Staff who work sick cost you more in mistakes and customers than the shift saves.")]),
    ('supplier_rise', PHYSICAL, 'supplier',
     "prices go up 12% from Monday 📈 fuel, inflation, my cousin's wedding. you know how it is",
     [_r('Get two other quotes', None, sanity=-1, chance={
          'p': 0.6,
          'yes': {'cost': -0.15, 'say': "found a guy 8% cheaper. his van is held together by stickers but it runs"},
          'no': {'cost': 0.25, 'say': "everyone else is worse. back to the first guy, slightly humbled"}},
          lesson="Always get two quotes before accepting a price rise. Suppliers expect you to."),
      _r("Fine, I'll take it", "pleasure doing business 🤝 (he will do this again in March)", cost=0.25)]),
    ('bad_review', 'any', 'customer',
     "★☆☆☆☆ \"the person at the counter looked at me like I owed them money\"",
     [_r('Reply kindly, apologise', "update: ★★★☆☆ \"they apologised. still scared of the counter person\"", rep=2,
         lesson="An owner's calm public reply is read by every future customer, not just the angry one."),
      _r('Ignore it', "the review now has 14 likes. one of them says \"same\"", rep=-3)]),
    ('influencer', STOREFRONT, 'staff',
     "a girl with 80k followers just walked in and filmed EVERYTHING 😳 she said 'hidden gem'",
     [_r('Give her one on the house', "she posted. we're a 'hidden gem' with a queue now 📈", cash=-0.1, demand=0.2),
      _r('Full price, same as anyone', None, chance={
          'p': 0.5,
          'yes': {'demand': 0.1, 'say': "she posted anyway: 'pricey but worth it' 💅"},
          'no': {'rep': -2, 'say': "she posted: 'mid'. 80,000 people now think we're mid"}})]),
    ('card_machine', STOREFRONT, 'staff',
     "card machine just died 💀 people are walking out because they have no cash",
     [_r('Mobile money only today', "half the queue stayed. the other half went next door", demand=-0.06),
      _r('Rent a machine today', "rented one. it beeps louder than the old one. we're back 🔊", cash=-0.15)]),
    ('roadworks', PHYSICAL, 'neighbour',
     "they're digging up the whole road outside for 'two weeks' 🚧 (it's never two weeks)",
     [_r("Put up a 'We're open!' sign", "the sign is huge and slightly crooked. people are finding us", cash=-0.05, demand=[-0.06, -0.06],
         lesson="When something blocks customers, tell them loudly that you're still open. Silence looks like closed."),
      _r('Ride it out', "the road is now a crater. a goat is living in it", demand=[-0.2, -0.2])]),
    ('competitor', PHYSICAL, 'staff',
     "a new place opened across the road 😤 same stuff, 20% cheaper, AND free sweets",
     [_r('Match their prices', "we matched. they look stressed. we look stressed", cost=[0.25, 0.25], rep=1),
      _r('Win on service', "they have free sweets. we have {staff}, who remembers everyone's name 😌", rep=3, demand=-0.08,
         lesson="Small businesses rarely win a price war. They win on service, regulars and being known.")]),
    ('inspection', PHYSICAL, 'official',
     "routine inspection tomorrow 9am 📋 please have your licence and fire extinguisher ready",
     [_r('Get it all in order', "passed. the inspector smiled (once, briefly)", sanity=-1, cash=-0.15),
      _r('Wing it', None, chance={
          'p': 0.55,
          'yes': {'say': "inspector was in a hurry. passed with a 'fine.'"},
          'no': {'cost': 0.6, 'rep': -1, 'say': "fire extinguisher expired in 2019. fine issued. it was decorative, apparently"}},
          lesson="Licences and safety checks are a real cost of doing business. Budget for them.")]),
    ('refund_scam', 'any', 'customer',
     "hiii I sent you money by mistake 🙏 kindly send it back, my child is crying",
     [_r('Check the account first', "nothing came in. when you asked for proof they blocked you 🚩",
         lesson="A classic scam: never 'refund' a payment until you see it in your own account."),
      _r('Send it back', "money gone. the 'customer' is gone. there was no child 😶", cash=-0.3,
         lesson="A classic scam: never 'refund' a payment until you see it in your own account.")]),
    ('credit_regular', STOREFRONT, 'staff',
     "Mr. Otieno wants to pay 'end of the month' again 😬 he's been saying that since August",
     [_r('No more credit', "he paid half on the spot, grumbling about loyalty", rep=-1, cash=0.1),
      _r('Let it slide', "he's very loyal. to not paying", cost=0.15, rep=1,
         lesson="Credit to customers is a loan from you, with no interest. Track it like one.")]),
    ('raise', PHYSICAL, 'staff',
     "can we talk? 🙏 I've been here a year and my rent went up. I need a raise",
     [_r('A small raise, yes', "THANK YOU. I will now smile at customers voluntarily", cost=[0.08, 0.08, 0.08, 0.08], rep=2),
      _r('Not right now', None, chance={
          'p': 0.6,
          'yes': {'say': "ok. I understand. (is updating CV quietly)"},
          'no': {'rep': -3, 'cap': -0.15, 'say': "the place across the road offered me more. today's my last day 👋"}},
          lesson="Replacing a good worker usually costs more than a raise: hiring, training and the regulars who liked them.")]),
    ('power_cut', PHYSICAL, 'staff',
     "power's been out since 7am ⚡ the generator is making a noise like it's given up on life",
     [_r('Fuel the generator', "generator coughed back to life. we're open 💡", cash=-0.15),
      _r('Close early', "we closed at 2. lights came back at 2:05. of course they did", demand=-0.12)]),
    ('long_weekend', PHYSICAL, 'staff',
     "long weekend coming 🎉 everyone will be out. want me to call my cousin to help?",
     [_r('Yes, extra hands', "cousin's in. fast, friendly, only slightly chaotic", cost=0.15, cap=0.3, demand=0.1),
      _r("We'll manage", None, sanity=-1, demand=0.1, chance={
          'p': 0.5,
          'yes': {'say': "we managed. barely. I need a nap and a hug"},
          'no': {'rep': -2, 'say': "queue out the door and people left 😩 my feet have filed a complaint"}},
          lesson="Know your busy days in advance and staff for them. Lost customers on a rush day don't come back for the quiet ones.")]),

    # --- food & drink ---------------------------------------------------------------------------
    ('stomach', ('food',), 'customer',
     "my stomach has NOT been ok since your food 🤢 I'm posting about this",
     [_r('Refund + check the kitchen', "kitchen checked: spotless. they posted 'they handled it well actually'", cash=-0.1, rep=1),
      _r("It wasn't us", None, chance={
          'p': 0.5,
          'yes': {'say': "turns out they ate at three places that day. post deleted 🙃"},
          'no': {'rep': -4, 'say': "the post is all over the estate WhatsApp group 💀"}})]),
    ('leftovers', ('food',), 'staff',
     "we made way too much yesterday 😩 40 portions left. bin it or sell it cheap at closing?",
     [_r('Sell cheap at closing', "'closing time deals' was a HIT. students queued like it was a concert", cash=0.1,
         lesson="Discounting leftovers beats binning them: you get some money back on stock you already paid for."),
      _r('Bin it', "the bin has never eaten so well", cost=0.1)]),
    ('gas_out', ('food',), 'staff',
     "gas ran out in the MIDDLE of the lunch rush 🔥➡️💨",
     [_r('Refill it now', "refilled. lunch saved. one customer actually clapped", cash=-0.1),
      _r('Close for lunch', "closed. the lunch crowd went to the kebab place. they seemed happy there", demand=-0.1, rep=-1)]),
    ('secret_menu', ('food',), 'staff',
     "what if we did a 'secret menu' item? people LOVE feeling special 🤫",
     [_r('Try it', None, cash=-0.05, chance={
          'p': 0.6,
          'yes': {'demand': [0.1, 0.06], 'say': "the secret menu is now the least secret thing in town. it's working 🤫📈"},
          'no': {'say': "nobody asked about the secret menu. it remains, sadly, a secret"}}),
      _r('Keep it simple', "fair. simple is a vibe")]),
    ('delivery_app', ('food',), 'supplier',
     "hi! list your menu on our delivery app 😊 we only take 30% of each order",
     [_r('Try it for a week', "orders up, margins down. the riders all call you 'boss' though", demand=0.15, cost=0.15,
         lesson="A platform's cut comes out of your margin, not your revenue. Check what's left after it."),
      _r('No thanks', "'ok! our offer stands' (they will call again tomorrow)")]),
    ('office_order', ('food',), 'client',
     "can you do 60 lunch boxes for our office party on Friday? 🍱",
     [_r('Yes!', "60 boxes delivered on time. the office manager wants you every month 🤩", sanity=-2, cash=0.35),
      _r("That's too many for us", "ok! next time maybe 🙂", lesson="Turning down work you can't deliver well is better than doing it badly.")]),

    # --- shops ----------------------------------------------------------------------------------
    ('pockets', ('shop',), 'staff',
     "caught a guy putting 4 chocolate bars in his jacket 🍫 he says he 'forgot he had pockets'",
     [_r('Let him pay and go', "he paid. for 2. we compromised 🙃", cash=0.02),
      _r('Ban him', "banned. he now waves at us through the window every morning", rep=-1)]),
    ('bulk_deal', ('shop',), 'supplier',
     "buy 3 months of stock now and get 15% off 📦 offer ends Friday",
     [_r('Buy in bulk', "the storeroom is FULL. you can't open the door, but the margins look great", cash=-1.0, cost=[-0.4, -0.4, -0.4],
         lesson="Bulk discounts save money but lock up cash you might need. Only buy what you'll sell before it goes off."),
      _r('Normal orders', "suit yourself. the discount will miss you")]),
    ('expired', ('shop',), 'staff',
     "found a whole shelf of stuff that expired LAST WEEK 😬",
     [_r('Bin it, check the rest', "binned. checked everything. found a yoghurt from the before-times", cost=0.15, rep=1),
      _r('Mark it half price', None, chance={
          'p': 0.5,
          'yes': {'cash': 0.05, 'say': "sold out. people love a bargain. nobody read the dates"},
          'no': {'rep': -3, 'say': "a customer read the date. out loud. to everyone"}})]),
    ('what_sells', ('shop',), 'staff',
     "the cheap ones sell 5x faster than the fancy ones 📊 want me to stock more cheap ones?",
     [_r('Stock what sells', "cheap ones flying off the shelf 🚀 the fancy ones are jealous", demand=[0.08, 0.08],
         lesson="Watch what actually sells. Stock follows customers, not your own taste."),
      _r('Keep the fancy ones', "the fancy ones remain fancy. and unsold.")]),

    # --- beauty ---------------------------------------------------------------------------------
    ('no_show', ('beauty',), 'staff',
     "the 10am client didn't show. 3rd time this month 😤 that's a whole morning gone",
     [_r('Take deposits from now', "deposits on. no-shows dropped. one aunty called it 'disrespectful' 😂", cost=[-0.1, -0.1], demand=-0.04,
         lesson="Deposits protect your time. An empty chair is money you never get back."),
      _r('It happens', "it happened again at 2pm", cost=0.1)]),
    ('bridal', ('beauty',), 'customer',
     "wedding in 2 weeks!! 👰 hair AND makeup for me and 8 bridesmaids??",
     [_r('Book it!', "booked. the bride cried (good tears). the aunties cried (unclear)", sanity=-2, cash=0.4),
      _r("We're full", "ok 😢 my cousin will do it. pray for me", rep=-1)]),
    ('new_skill', ('beauty',), 'staff',
     "clients keep asking for a new style we don't do 👀 there's a weekend course for it",
     [_r('Pay for the course', "certified ✨ first three clients already booked it", cash=-0.4, demand=[0.06, 0.06, 0.06, 0.06],
         lesson="Training raises what you can sell and charge. It's an investment, not a cost."),
      _r('Maybe later', "ok. the place in town does it now. just saying 👀")]),
    ('oil', ('beauty',), 'staff',
     "clients keep asking to BUY the hair oil we use 💆 should we sell it at the till?",
     [_r('Sell it at the till', "the oil is outselling haircuts. a little. it's fine", cash=-0.1, demand=0.06,
         lesson="Add-on sales grow revenue from customers you already have, the cheapest growth there is."),
      _r("We're a salon, not a shop", "noted. (sells it secretly to her friends instead)")]),
    ('bad_cut', ('beauty',), 'customer',
     "this is NOT what I asked for 😭 and I have a date TONIGHT",
     [_r('Fix it, free', "fixed. they sent a thumbs up and a selfie 😍", sanity=-1, rep=2),
      _r("It's what you asked for", None, chance={
          'p': 0.4,
          'yes': {'say': "they looked again. 'ok actually it's fire'"},
          'no': {'rep': -3, 'say': "they're telling everyone at the bus stop"}})]),

    # --- services -------------------------------------------------------------------------------
    ('machine_died', ('service',), 'staff',
     "our main machine just died mid-job 💀 repair guy says fix it or buy a better one",
     [_r('Repair it', "fixed. it makes a new noise now, but it works", cash=-0.3),
      _r('Buy a better one', "new one is twice as fast. the old one is now a plant stand", cash=-0.8, cap=[0.15, 0.15, 0.15, 0.15],
         lesson="Better equipment raises how much work you can take on. Worth it if you're turning work away.")]),
    ('late_job', ('service',), 'customer',
     "you said 9am. it is 11am. where ARE you?? 😡",
     [_r('Apologise + 10% off', "they calmed down. and tipped your guy, somehow", cash=-0.08, rep=1),
      _r('Traffic, sorry', "'traffic' 🙄 (they've left a review about 'traffic')", rep=-2)]),
    ('contract', ('service', 'farm', 'online'), 'client',
     "we'd like you every week for the next 2 months 🤝 but at 20% off your usual price",
     [_r('Sign it', "contract signed. steady work, smaller margin, fewer surprises",
         demand=[0.08, 0.08, 0.08, 0.08, 0.08, 0.08, 0.08, 0.08], cost=[0.03, 0.03, 0.03, 0.03, 0.03, 0.03, 0.03, 0.03],
         lesson="Steady contracts trade margin for certainty. Good when you have spare capacity, bad when you're full."),
      _r("We're busy enough", "ok, maybe next quarter 🙂")]),
    ('referral', ('service', 'beauty'), 'customer',
     "you did my sister's place and she won't SHUT UP about you 😂 can you do me Saturday?",
     [_r('Yes, Saturday!', "booked. word of mouth is the best advert there is", sanity=-1, cash=0.15, rep=1),
      _r("Saturday's full, sorry", "ok, I'll wait. (she is waiting. loyally)")]),
    ('damage_claim', ('service',), 'customer',
     "your guy broke my vase 😠 it was my grandmother's. who's paying for this?",
     [_r("We'll pay for it", "paid. they sent a long voice note. it ended with 'thank you'", cash=-0.3, rep=2,
         lesson="Accidents happen in every service business. This is what business insurance is for."),
      _r('Prove it was us', None, chance={
          'p': 0.5,
          'yes': {'say': "the cat did it. there's video. the cat looks smug"},
          'no': {'rep': -3, 'cash': -0.3, 'say': "there's video. it was us. we paid AND looked bad"}})]),

    # --- venues ---------------------------------------------------------------------------------
    ('double_booked', ('venue',), 'staff',
     "we double-booked Saturday 😱 a wedding AND a 40th birthday",
     [_r('Move one, refund + gift', "the birthday moved to Sunday. they got free cake. crisis averted 🎂", cash=-0.3),
      _r('Squeeze both in', None, chance={
          'p': 0.3,
          'yes': {'cash': 0.2, 'rep': 2, 'say': "the birthday crashed the wedding. everyone danced. LEGENDARY"},
          'no': {'rep': -5, 'say': "two DJs. one hall. it was war. both families want refunds"}})]),
    ('noise', ('venue',), 'neighbour',
     "your music shook my wall until 2am 😤 I have a baby AND a lawyer",
     [_r('Soundproof + end earlier', "foam panels up. the baby sleeps. the lawyer stood down", cash=-0.3, rep=1),
      _r("It's a venue. That's the job", None, chance={
          'p': 0.5,
          'yes': {'say': "they bought earplugs. peace, of a kind"},
          'no': {'cost': 0.5, 'say': "the county sent a noise notice. and a fine"}})]),
    ('group_booking', ('venue',), 'client',
     "we want 30 people for a team-building day 💼 what's your best price?",
     [_r('10% off for the group', "booked! 30 people did trust falls. 28 were caught", cash=0.45),
      _r('Full price', None, chance={
          'p': 0.5,
          'yes': {'cash': 0.55, 'say': "they paid full price. 'you're worth it' 🙌"},
          'no': {'say': "they went elsewhere 'for budget reasons'"}},
          lesson="A group discount can be worth it when the space would otherwise sit empty.")]),
    ('reviews_ask', ('venue', 'food', 'beauty'), 'staff',
     "we're 4.1 stars online 😩 the place up the road is 4.6. they ask EVERY customer for a review",
     [_r('Ask every customer', "we asked. people are nice when you ask 🥹 4.4 and climbing", rep=3, demand=0.04,
         lesson="Most happy customers never leave a review unless you ask. Your rating is your shop window."),
      _r("Reviews don't matter", "a couple walked past, checked their phone, and kept walking")]),
    ('dead_tuesday', ('venue', 'food'), 'staff',
     "Tuesdays are dead 💀 like tumbleweed dead. Tuesday special?",
     [_r('Run a Tuesday deal', "Tuesday is now 'cheap Tuesday'. it's chaos. good chaos", demand=[0.06, 0.06], cost=[0.03, 0.03]),
      _r('Close on Tuesdays', "closed. saved on power and wages. {staff} has a hobby now", cost=[-0.06, -0.06], demand=[-0.03, -0.03],
         lesson="Every open hour costs money. A dead shift can cost more than it earns.")]),

    # --- farms ----------------------------------------------------------------------------------
    ('late_rains', ('farm',), 'staff',
     "rains are late 🌧️❌ the crops look thirsty. we could rent a water pump",
     [_r('Rent the pump', "pump's running. the plants look relieved", cash=-0.3),
      _r('Wait for rain', None, chance={
          'p': 0.5,
          'yes': {'say': "it rained Thursday 🌧️ the plants are thriving. we are thriving"},
          'no': {'demand': [-0.25, -0.15], 'say': "no rain. half the field is crispy"}},
          lesson="Farming is weather risk. Irrigation and crop insurance turn a disaster into a cost.")]),
    ('bugs', ('farm',), 'staff',
     "something is eating the crops 🐛 they are VERY organised",
     [_r('Spray it now', "sprayed. the bugs have relocated next door. sorry, Mr. Kamau", cash=-0.2),
      _r('Try the natural fix', None, sanity=-1, chance={
          'p': 0.5,
          'yes': {'rep': 2, 'say': "the chilli-garlic spray worked AND we can sell it as 'organic' 🌶️"},
          'no': {'demand': -0.2, 'say': "the bugs liked the chilli-garlic. they're thriving"}})]),
    ('market_day', ('farm',), 'staff',
     "big farmers' market on Saturday 🧺 a stall costs money but the crowds are huge",
     [_r('Book a stall', "sold out by 11am. a chef took our number 🧑‍🍳", cash=-0.15, demand=0.2, sanity=-1),
      _r('Skip it', "the stall next to ours would have been a honey guy. he sold out by 10")]),

    # --- online ---------------------------------------------------------------------------------
    ('algorithm', ('online',), 'staff',
     "the algorithm HATES us this week 📉 views are down 70%",
     [_r('Boost a post', "boosted. views back. the algorithm accepts our offering", cash=-0.2, demand=0.15),
      _r('Post more, spend nothing', "posted 3 times a day. views up a bit. I see reels when I close my eyes", sanity=-2, demand=0.05,
         lesson="Your own customer list (emails, a WhatsApp group) protects you from the algorithm's moods.")]),
    ('late_invoice', ('online', 'service'), 'client',
     "invoice will be paid 'next week' 🙏 (they said that 3 weeks ago)",
     [_r('Chase it, firmly', None, chance={
          'p': 0.6,
          'yes': {'cash': 0.4, 'say': "PAID. in full. with an apology emoji 🙏"},
          'no': {'say': "still 'next week'. you've added a late-fee clause for next time"}},
          lesson="A late payer is borrowing from you for free. Put due dates and late fees in writing."),
      _r('Wait patiently', "you waited. they're now paying 'after the holidays'", cost=0.1)]),
    ('scope_creep', ('online',), 'client',
     "love it!! can you just make 'a few small changes'? 🙂 (it is 14 changes)",
     [_r('Quote for the extras', "they agreed to pay for 9 of them. progress", cash=0.2,
         lesson="Agree what's included before you start. Everything after that is paid extra work."),
      _r('Do them free', "done. they now want 'just one more small thing'", sanity=-3, rep=1)]),
    ('courier_lost', ('online',), 'customer',
     "my order says 'delivered' 📦 it was not delivered. unless my door is invisible",
     [_r('Resend it today', "resent. they posted the unboxing and tagged us 🥹", cash=-0.15, rep=2),
      _r('Raise it with the courier', None, chance={
          'p': 0.5,
          'yes': {'say': "found it. it was at the neighbour's the whole time 🙃"},
          'no': {'rep': -3, 'say': "courier says 'not our problem'. customer says it on every platform"}},
          lesson="The customer doesn't care whose fault the courier is. Their parcel is your brand.")]),
    ('big_client', ('online',), 'client',
     "we'd like you on retainer 👔 it'd be half your work, at a 'bulk' rate",
     [_r('Take it', "signed. a LOT more work, a slimmer cut of each job 😬",
         demand=[0.2, 0.2, 0.2, 0.2], cost=[0.15, 0.15, 0.15, 0.15],
         lesson="One big client is a risk: if they leave, half your income goes with them. Keep finding others."),
      _r('Keep it small', "fair. we'll call you for the next project 🙂")]),
    ('copycat', ('online',), 'staff',
     "someone copied our whole product page 😤 same photos, cheaper price",
     [_r('Report it + post', "reported. our post about it got more views than anything we've done 😂", sanity=-1, demand=0.08, rep=1),
      _r('Cut our price to match', "matched. we're both cheaper now. nobody wins", cost=0.25,
         lesson="Race to the bottom on price and the only winner is the customer. Compete on trust instead.")]),
    ('freelancer', ('online',), 'staff',
     "I'm drowning 🫠 can we bring in a freelancer for the next 3 weeks?",
     [_r('Yes, hire one', "hired. they're good, fast, and only slightly too expensive", cost=[0.2, 0.2, 0.2], cap=[0.3, 0.3, 0.3]),
      _r('Push through', "pushed. orders went out. so did my will to live", sanity=-3,
         lesson="When you're at capacity, paying for help can earn more than it costs, if the work is there.")]),
    ('app_down', ('online',), 'staff',
     "website is DOWN 🔥 hosting says it's 'being looked into'",
     [_r('Pay for faster support', "back up in an hour. upgraded the plan while I was at it", cash=-0.15),
      _r('Wait it out', "back up after a day. we lost the orders from today", demand=-0.12, rep=-1,
         lesson="Downtime costs sales. Cheap hosting is expensive on the day it fails.")]),
    ('newsletter', ('online',), 'staff',
     "what if we start an email list? 📧 we own it. no algorithm",
     [_r("Let's do it", "first one sent. 41% opened it. that's apparently amazing", sanity=-1, demand=[0.03, 0.03, 0.03, 0.03, 0.03, 0.03],
         lesson="Customers you can reach for free, any time, are worth more than any ad."),
      _r('Who reads emails', "ok boomer (I'm joking. mostly)")]),
]

# The week's outlook, by what drives it.
MONTH_NOTES = {
    0: 'January: everyone is broke after December',
    3: 'the long rains keep people home',
    4: 'the long rains keep people home',
    7: 'the August holidays',
    11: 'the December rush',
}
GYM_NOTES = {0: 'New Year resolutions', 1: 'resolutions still going (mostly)', 6: 'mid-year slump', 11: 'nobody trains in December'}
