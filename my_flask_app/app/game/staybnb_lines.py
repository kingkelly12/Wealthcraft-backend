"""
What Staybnb guests, the neighbour and the landlord say (docs/STAYBNB_SPEC.md, sections 8 and 10).

A guest text is (key, body, [reply A, reply B], when). Each reply:
    label     what you send (fits a reply chip: 30 characters at most)
    response  what the guest says back (None when a chance decides it: see `chance`)
    sanity    applied at once by the texts system
    fx        Staybnb effects, applied to that stay (app/game/staybnb.py, apply_reply):
              stars         change to the stay's review
              extra         money the guest pays you, settled with the stay
              cost          money you spend on it, settled with the stay
              refund        nights refunded
              noise         a noisy night: a renter without permission is likelier to be found out
              lose_stay     the guest vanishes (the off-app payment scam): no money from the stay
              extend        {'nights': n, 'pct': share of the price}: they stay longer
              cancel        the guest cancels (free)
              boost         more demand for the next two weeks (a post that did well)
              late_out      a rushed turnover next time (DIY cleaning costs a bit more sanity)
              lesson        a Staybnb tip sent after your reply
              chance        {'p', 'yes': {fx..., 'say'}, 'no': {fx..., 'say'}}: 'say' is what the guest replies
    when      optional conditions: 'nights_2' (stays of 2+ nights), 'no_parties' (parties not allowed),
              'neighbour' (sent by the neighbour, not the guest)
Guest bodies are written in the guest's own voice; `{name}` is filled in.
"""

GUESTS = [
    ('Amara', '🧳'), ('Wanjiru', '🎒'), ('Kiprop', '🏃'), ('Anthony', '📸'), ('Baraka', '🎧'), ('Zawadi', '🌸'),
    ('Otieno', '🧑‍💻'), ('Nia', '💃'), ('Juma', '🥾'), ('Fatuma', '🧕'), ('Sofia', '🗺️'), ('Liam', '🏄'),
    ('Loise', '🧘'), ('Koome', '📷'), ('Lucas', '🎸'), ('Chloé', '🥐'), ('Mateo', '⚽'), ('Aisha', '✈️'),
    ('Tomás', '🚲'), ('Idris', '🧣'), ('Mohammed', '🕌'), ('Hana', '🍵'), ('Kwame', '🎤'), ('Luigi', '💼'),
    ('Yusuf', '🧭'), ('Njoki', '🎨'), ('Njeri', '📚'), ('Daniel', '🎮'), ('Imani', '🌍'), ('John', '🎬'),
]

# Why they're in town: shown on the calendar when you tap a booking.
TRIPS = [
    'in town for a wedding', 'here for a work conference', 'backpacking East Africa', 'visiting family',
    'on a safari layover', 'a digital nomad (needs the wifi)', 'here for a concert weekend', 'in town for a job interview',
    'on a girls\' trip', 'on a boys\' trip', 'running the city marathon', 'house-hunting in the area',
    'here for a friend\'s graduation', 'between flats (long story)', 'on a work trip, expensing it', 'escaping their roommate',
]

DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']


def _r(label, response, sanity=0, **fx):
    assert len(label) <= 30, label
    return {'label': label, 'response': response, 'sanity': sanity, 'fx': fx}


TEXTS = [
    ('early_checkin',
     "landing at 6am off a red-eye 😩 any chance I can drop my bag early? I'll be quiet. like a ninja. a very tired ninja",
     [_r('Come at 9, I\'ll sort it', "you're an angel. a landlord angel. a landgel 😇", sanity=-1, stars=0.2),
      _r("Check-in's 2pm, sorry", "ok I'll just sit in a café for 8 hours. it's fine. I'm fine. everything is fine", stars=-0.1)], ()),
    ('extra_guest',
     "my cousin just landed and has nowhere to sleep 😬 can she crash one night? she's small. she folds",
     [_r('Sure, +$15 for the night', "deal!! she promises not to judge your playlist", extra=15),
      _r('Sorry, one guest only', "understood. she'll sleep at the airport like a pigeon 🐦", stars=-0.1)], ()),
    ('cold_shower',
     "is the shower meant to be THIS cold or is it a wellness thing 🥶",
     [_r("Plumber's on the way ($40)", "WARM WATER. I'm crying. happy tears. also warm", cost=40, stars=0.2),
      _r('Heater switch, 30 mins first', None, chance={
          'p': 0.6,
          'yes': {'stars': 0.1, 'say': "found the switch. it was labelled. I'm humbled"},
          'no': {'stars': -0.4, 'say': "switch is on. water is still Arctic. sending you a photo of my blue lips 🧊"}})], ()),
    ('pay_offsite',
     "hey can I pay you cash and skip the app? saves us both the fees 😉 I'll send it on M-Pesa right now",
     [_r('Everything goes via Staybnb', "lol ok just checking 👀",
         lesson="Paying off the app is the most common host scam: no platform, no protection, no money."),
      _r('Sure, send it', "sent!! check your phone 📲", lose_stay=True,
         lesson="That 'payment' was a fake SMS, and they cancelled the booking on the app. Keep every payment on the platform.")], ()),
    ('long_stay',
     "ok your place is a vibe. can I stay one more week? student discount? I'm not a student. adult discount?",
     [_r('15% off the extra week', "SOLD. I'm basically your roommate now (I'm not, relax)", extend={'nights': 7, 'pct': 0.85}),
      _r("Full price, it's busy season", None, chance={
          'p': 0.5,
          'yes': {'extend': {'nights': 7, 'pct': 1.0}, 'say': "fine. your place, your rules. my wallet is weeping"},
          'no': {'say': "found somewhere cheaper with a goat in the garden. no offence. the goat is very cute"}})], ('nights_2',)),
    ('party',
     "quick q, would it be a problem if like 4 friends came over tonight. 6 max. 9 tops 🎉",
     [_r('No parties, house rules', "ok ok. quiet night in. we'll whisper-dance", sanity=-1),
      _r('Fine, quiet by 10pm', "you're the best host EVER 🎉🎉🎉 (it was not quiet by 10pm)", noise=True, stars=-0.2)], ('no_parties',)),
    ('lost_keys',
     "update: I'm locked out. it's raining. a cat is judging me 😭 where's the spare key",
     [_r('On my way!', "my hero. the cat is less impressed but that's just cats", sanity=-2, stars=0.3),
      _r('Calling a locksmith ($30)', "the locksmith said 'this happens a lot' which felt personal", cost=30)], ()),
    ('local_food',
     "where do the locals actually eat?? I want the nyama choma your uncle would approve of 🍖",
     [_r('Sending my top 3 spots', "the third one changed my life. I've been 3 times. my jeans are tight", stars=0.2, sanity=1),
      _r('Google is your friend', "wow ok. Google and I will be very happy together", stars=-0.2)], ()),
    ('late_checkout',
     "my flight's at 10pm 😩 can I check out at 4 instead of 11? I'll make the bed SO nice",
     [_r('Sure, safe travels!', "legend. 5 stars loading... ⭐⭐⭐⭐⭐", stars=0.1, late_out=True),
      _r("Checkout's 11, sorry", "ok. me and my suitcase will see the whole city. slowly. with wheels")], ()),
    ('wifi_down',
     "WIFI IS DOWN and I have a job interview on Zoom in 20 minutes 😰😰😰",
     [_r('Use my phone hotspot', "GOT THE JOB. you're getting a fruit basket. a big one", sanity=-1, stars=0.3),
      _r('Restart the router', None, chance={
          'p': 0.7,
          'yes': {'stars': 0.1, 'say': "it worked. I didn't know routers had feelings"},
          'no': {'stars': -0.4, 'say': "turned it off and on. it stayed off. like my career 💀"}})], ()),
    ('review_bribe',
     "so I'll leave you 5 stars if you refund one night 😇 win-win?",
     [_r("That's not how reviews work", "worth a shot 😅",
         lesson="Swapping refunds for reviews breaks the platform's rules, and it gets listings removed."),
      _r('Deal', None, refund=1, chance={
          'p': 0.8,
          'yes': {'stars': 0.5, 'say': "pleasure doing business 🤝⭐"},
          'no': {'stars': -0.5, 'say': "the app flagged my review as 'incentivised' and deleted it. awkward"}})], ()),
    ('neighbour_gate',
     "your guests left the gate open AGAIN. my dog is now on holiday somewhere 🐕",
     [_r("So sorry, I'll remind them", "thank you. the dog came back. he looks rested"),
      _r('Not my problem', "oh it's your problem now. I have your landlord's number", noise=True, stars=-0.2)], ('neighbour',)),
    ('pet',
     "can I bring my dog? he's super well behaved. he's only eaten 2 sofas. lifetime 🐶",
     [_r('Pets ok, +$20 cleaning fee', "he says thank you (he's licking the screen)", extra=20, sanity=-1),
      _r('No pets, sorry', "understood. he'll stay with my mom. she'll spoil him rotten", stars=-0.1)], ()),
    ('cant_find_it',
     "I'm outside. which building is yours? they all look the same. I've walked past the same mango seller 4 times 🥭",
     [_r('Calling you now', "found it!! the mango seller and I are best friends now", sanity=-1, stars=0.2),
      _r('Check the directions I sent', "found it. after 40 minutes. and 3 mangoes", stars=-0.2)], ()),
    ('broken_glass',
     "ok so a glass broke. it jumped. I'm not saying I was dancing but I'm not NOT saying it 💃",
     [_r('No worries, it happens', "you're so chill. adding 'chill host' to my review", cost=5, stars=0.2),
      _r("I'll add $10 to the bill", "fair. RIP glass. you were a good glass", extra=10, stars=-0.2)], ()),
    ('influencer',
     "hi! I'm a travel influencer (4,300 followers 💅). free night in exchange for a post?",
     [_r("Sorry, I don't do free stays", "ok. no post for you then 😤 (I'll probably post anyway, it's cute)"),
      _r('Sure, tag us!', None, refund=1, chance={
          'p': 0.25,
          'yes': {'boost': True, 'say': "the post went semi-viral 🔥 3 people asked for your link"},
          'no': {'say': "the post got 11 likes. 4 were my mom"}})], ()),
    ('heatwave',
     "it's SO hot. is there a fan? I'm melting like ice cream in a matatu ☀️",
     [_r("Fan's in the cupboard", "FOUND IT. I love you. platonically", stars=0.1),
      _r('Buying you one now ($25)', "a NEW fan. for ME. I'm writing you a poem", cost=25, stars=0.3)], ()),
    ('drummer',
     "someone upstairs is practising drums at 2am 🥁 is that part of the experience",
     [_r('Earplugs in the drawer', "earplugs in. now I can hear my own thoughts. they're also loud"),
      _r("I'll go and talk to them", "silence. sweet silence. what did you SAY to them", sanity=-2, stars=0.2)], ()),
    ('emergency',
     "family emergency 😞 I have to leave tomorrow. any chance of a refund for the other nights?",
     [_r('Of course, refund the rest', "thank you so much. really. you're a good human 💚", refund='rest', stars=0.3, sanity=1),
      _r('Sorry, policy is policy', "I understand. it's just a hard week", stars=-0.3)], ('nights_2',)),
    ('smell',
     "what is that smell in the kitchen 👃 it's either a dead mouse or someone's lunch from 2019",
     [_r('Coming to check now', "it was a potato. a very, very old potato. it's gone now. RIP", sanity=-2, stars=0.2),
      _r("Open a window, it'll pass", "windows open. the smell is stronger. I think it's evolving", stars=-0.3)], ()),
    ('towels',
     "can I get more towels? I shower like 3 times a day, it's a lifestyle 🧖",
     [_r('Extras in the closet', "the closet is a towel paradise. 10/10", cost=3, stars=0.1),
      _r('2 towels per guest, sorry', "ok I'll air-dry like a lizard 🦎", stars=-0.1)], ()),
    ('proposal',
     "random but I'm proposing to my partner tonight on your balcony. can you leave some candles? 🥺💍",
     [_r('Candles ready. Good luck!', "THEY SAID YES!!! you're invited to the wedding (not really) (maybe)", cost=15, sanity=1, stars=0.4),
      _r('No open flames, sorry', "fair. we'll use phone flashlights. very romantic. very 2026", stars=-0.1)], ()),
    ('parcel',
     "I ordered something to your address 📦 (a chair. a big chair). is that ok",
     [_r("Sure, I'll watch for it", "you're a saint. the chair is also a saint", sanity=-1, stars=0.1),
      _r("Please don't ship it here", "ok. the chair will have to find its own way in life")], ()),
    ('yoghurt',
     "is the food in the fridge for guests?? asking because I already ate the yoghurt 😬",
     [_r('Help yourself, welcome treat', "best. host. ever. the yoghurt was elite", cost=8, stars=0.3),
      _r('That was MY yoghurt 😐', "I'll buy you a new one. a bigger one. I'm so sorry", sanity=-1, stars=-0.1)], ()),
]

TEXTS_BY_KEY = {t[0]: t for t in TEXTS}

# Reviews, by stars (lowest band first: the first band whose floor the stars reach, from the top).
REVIEWS = [
    (4.95, ["Spotless. The host replied faster than my mom does.", "10/10, would cancel my own flat and move in.",
            "Felt like home, but cleaner than my home.", "I've already told 6 people. Book it before they do."]),
    (4.5, ["Lovely stay. The shower takes a minute, but so do I.", "Great spot, great host, great sleep.",
           "Exactly like the photos, which never happens.", "Would stay again. Already miss the pillows."]),
    (4.0, ["Good value. Bring earplugs.", "Nice place, a few small things.", "Solid. Not life-changing, but solid.",
           "Comfy bed, friendly host, mysterious kitchen smell."]),
    (3.0, ["It was fine. The photos were very optimistic.", "Okay for a night. The pillow and I disagreed.",
           "The host was nice. The wifi was not."]),
    (0.0, ["Not for me. Next time I'm sleeping in the car.", "Let's just say the photos lied."]),
]
HOST_CANCELLED = "The host cancelled this reservation."

LANDLORD = {
    'approved': "Hi. I've read your request about short stays. Fine by me, as long as it's done properly. "
                "From next month I'll add a 10% hosting fee to the rent (${fee}/mo).",
    'refused': "Hi. About the short stays: I'm afraid not. The building insurance doesn't cover it. Please don't list the flat.",
    'warning': "Hello. The neighbours tell me strangers with suitcases keep coming and going. "
               "Your lease doesn't allow short stays. Please stop, or we'll have a problem.",
    'warning_stop': "Thank you. Let's leave it there.",
    'warning_ask': "Send me the details and I'll think about it. Until then, no more guests please.",
    'warning_quiet': "...",
    'eviction': "This is formal notice. You kept running short stays after my warning, so your lease ends in 4 weeks. "
                "Please be out by week {week}.",
    'keys': "The 4 weeks are up. I'll need the keys today. Good luck with the next place.",
}
LANDLORD_WARNING_REPLIES = [
    {'label': "I'll stop hosting", 'response': None, 'sanity': 0, 'fx': {'landlord': 'stop'}},
    {'label': 'Can I ask properly?', 'response': None, 'sanity': 0, 'fx': {'landlord': 'ask'}},
    {'label': 'Say nothing', 'response': None, 'sanity': -1, 'fx': {'landlord': 'quiet'}},
]
