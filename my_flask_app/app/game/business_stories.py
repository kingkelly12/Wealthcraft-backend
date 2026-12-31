"""
Words for growing a business (business_growth.py): your best worker's story, and the local rival.

PERSONAS  who your best worker is. Each has 'about' (the business screen), the body of every part in BEATS, and
          what they say if they stay or go after another offer. They speak as "I", so any name fits.
BEATS     the parts of the story, in order: hello, raise, offer, lead (wants to be manager), bye.
RIVALS    names by kind of business. RIVAL_ARRIVES opens the story, RIVAL_MOVES are what they try next.

Replies use business_lines._r, money in weeks of usual profit. fx['grow'] is what the answer does to the worker or
the rival: {mood, raise, stay, promote, rival}. Text may use {staff} (your best worker), {biz} and {rival}.
"""
from app.game.business_lines import _r

BEATS = ('hello', 'raise', 'offer', 'lead', 'bye')

PERSONAS = {
    'saver': {
        'about': "Saving to build Mum a house. Counts every coin twice, including yours.",
        'hello': "you know why I'm always early? 🧱 I'm building my mum a house. one brick at a time. I've got 212 bricks",
        'raise': "bricks went up again 🧱📈 I've never asked before, but could my pay go up a bit too?",
        'offer': "someone offered me more money to go and work for them 😬 it's 400 bricks a year more. I did the maths",
        'lead': "I already open, close and count the till 👀 make me manager and I'll run {biz} like it's my mum's house",
        'bye': "the roof is ON 🏠😭 Mum moved in on Sunday. I'm going home to run her little shop. thank you for every brick",
        'stays': "I told them no. they don't know my name, you know about the bricks 🧱",
        'goes': "I took it. I'm sorry. it's the house. I left you my good stapler",
    },
    'singer': {
        'about': "Sings through every shift. Records at night, and the customers know all the words.",
        'hello': "a customer said my singing is 'better than the radio' 🎤 the radio was broken, but still",
        'raise': "studio time isn't cheap 🎶 and I bring people in, they come for the chorus. can we talk about my pay?",
        'offer': "a place in town wants me 😳 more money AND a microphone",
        'lead': "I know every customer by name and by favourite song 🎵 let me manage {biz}. I promise not to rap the prices",
        'bye': "a real tour. 9 towns. I'm the opening act's opening act 😭🎤 last week is my last week. front row is yours forever",
        'stays': "I stayed. their microphone was a hairbrush, I checked 🎤",
        'goes': "I've said yes to them. I'll dedicate one to {biz}. it's a sad one",
    },
    'parent': {
        'about': "Two kids, one alarm clock, zero days late. Runs on tea.",
        'hello': "sorry about the glitter ✨ the twins had a school project. it's in my ears. it's in the till",
        'raise': "the twins grew. both of them. at the SAME time 👟👟 is there any room in the budget for a raise?",
        'offer': "I've been offered another job 😕 it pays more and it's near the twins' school",
        'lead': "I get two seven-year-olds out of the door by 7 every day 😌 managing {biz} would be a holiday. let me try?",
        'bye': "we're moving to be near their gran 🥹 the twins made you a card. there is a lot of glitter. I'm sorry in advance",
        'stays': "I'm staying. you never once made me feel bad about a school run 💛",
        'goes': "I have to take it. ten minutes from school is ten minutes. thank you for everything",
    },
    'fixer': {
        'about': "Fixes things that aren't broken yet. Has a drawer of screws and a theory about all of them.",
        'hello': "I fixed the door. and the light. and the thing that hums 🔧 I had four screws left over. don't think about it",
        'raise': "I saved us three repair bills this season 🔧 I'd like one of them, spread over the year. a raise, basically",
        'offer': "someone saw me fix a chair with a spoon and offered me a job on the spot 🥄 it's good money",
        'lead': "I've drawn a diagram of how {biz} could run better 📐 it has arrows. let me be manager and I'll do all the arrows",
        'bye': "I'm opening a repair shop! 🔧 it has a sign and everything. I fixed the sign. my last day is Friday",
        'stays': "I'm staying. their tools were all in the wrong order. I couldn't live like that",
        'goes': "I'm going. I labelled everything, even the four spare screws",
    },
    'dreamer': {
        'about': "Writes business ideas on receipts. One in ten is brilliant.",
        'hello': "idea number 41 💡 what if we were open, but like, MORE. ok that one needs work. I have 40 others",
        'raise': "idea number 58 💡 pay me slightly more. I've tested it on focus groups (my flatmates)",
        'offer': "somebody wants to hire me for my ideas 🤯 they've heard only the good ones",
        'lead': "idea number 73 💡 me, but manager of {biz}. this one is actually a good one, read it again",
        'bye': "idea number 100 is my own company 💡😭 I got a tiny investor. it's my uncle. I'm leaving, and it's your fault for listening",
        'stays': "I turned them down. they said 'we'll circle back' four times in one meeting 😶",
        'goes': "I'm going to try it. idea number 60: always leave the kettle full. so I did",
    },
    'veteran': {
        'about': "Has worked everywhere twice. Gives advice in the form of long stories.",
        'hello': "in 2009 I worked for a man who watered the plastic plants 🪴 you're much better than him. that's the whole story",
        'raise': "I've had eleven bosses 🪑 the good ones never made me ask twice. this is me asking once, about my pay",
        'offer': "boss number nine called. wants me back, and for more money 📞 I said I'd think",
        'lead': "eleven bosses, and I took notes on every one 📓 let me manage {biz}. I know all the mistakes, I've watched them live",
        'bye': "my knees have voted, and I'm retiring 🪑🌅 you were boss number twelve. best of the lot. don't tell nine",
        'stays': "I told nine no. he watered the plastic plants, you know 🪴",
        'goes': "I'm going back to nine. better pay, worse stories. look after yourself",
    },
}

_BEAT_REPLIES = {
    'hello': [
        _r('Tell me more', "ok so. it's a long one. (it was. you're glad you asked)", sanity=1, grow={'mood': 12}),
        _r('Nice. Back to work', "right. yes. working 🫡", grow={'mood': -4}),
    ],
    'raise': [
        _r("Yes. You've earned it", "thank you 🥹 I'm going to pretend I'm not crying at the till", grow={'mood': 20, 'raise': 0.03},
           lesson="A raise is a weekly cost. Set it against what it costs to find, train and wait for someone new."),
        _r('Not right now', "ok. I understand. (is being very quiet)", grow={'mood': -20}),
    ],
    'offer': [
        _r("I'll match it", "you'd do that? ok. I'm not going anywhere 🤝", grow={'mood': 12, 'raise': 0.04},
           lesson="Matching an offer keeps your best person. Paying well before they look around usually costs less."),
        _r("I can't match that", None, grow={'stay': True},
           lesson="When you can't match the money, people weigh up how they've been treated. That part you decide months earlier."),
    ],
    'lead': [
        _r('The job is yours', "I'M THE MANAGER 😭 I've already moved the chairs. I'll set the plan each week, you just check it",
           cash=-1.0, grow={'promote': True, 'mood': 15},
           lesson="Promoting from inside is cheaper than hiring: they know the work, the customers and where the spare key is."),
        _r('Not yet', "ok. when, though? (is making a list titled 'when')", grow={'mood': -12}),
    ],
    'bye': [
        _r('Throw a send-off 🎉', "half the street came. somebody cried on the cake. people still talk about it", cash=-0.15, sanity=2, rep=3),
        _r('Good luck out there', "thank you. for all of it 👋"),
    ],
}


def beat_replies(beat):
    return _BEAT_REPLIES[beat]


RIVALS = {
    'food':    ('Big Bite', 'Two Forks', 'The Hungry Goose', 'Munch Corner', 'Spoon & Son'),
    'shop':    ('Bargain Barn', 'Everything Else', 'Penny & Co', 'Corner Kings', 'The Other Shop'),
    'beauty':  ('Glow Up Studio', 'Shear Luck', 'Mirror Mirror', 'Fresh Heads', 'The Vanity Room'),
    'service': ('QuickFix Crew', 'Done by Five', 'The Handy Lot', 'Speedy & Sons', 'Right Away Ltd'),
    'venue':   ('The Grand-ish', 'Palm Court', 'Club Tropicalia', 'The Blue Hall', 'Sunset Rooms'),
    'farm':    ('Green Acre', 'Happy Cow Fields', 'Sunrise Growers', 'The Muddy Boot', 'Old Mill Farm'),
    'online':  ('ClickyCart', 'Pixel Pals', 'Next Tab', 'Cloud Nine Online', 'Swift & Shiny'),
}

RIVAL_ARRIVES = (
    {'body': "a new place called {rival} has opened to take on {biz} 👀 there's a banner. there are balloons. there is a man dressed as a chicken",
     'replies': [
         _r('Out-serve them', "you learned three regulars' names before lunch. the chicken looked worried 🐔", sanity=-2, rep=2, grow={'rival': -10},
            lesson="You can't stop a rival opening. You can make sure your regulars have no reason to leave."),
         _r("Let's see how it goes", "it's going. they have a queue. some of it is your queue", grow={'rival': 5})]},
    {'body': "{rival} just opened, and their sign says 'better than {biz}' 😤 it's a very big sign",
     'replies': [
         _r("'The original' sign", "yours is smaller, funnier and all over people's phones 📸", cash=-0.15, grow={'rival': -12}),
         _r('Rise above it', "very dignified. their sign has lights now", rep=1, grow={'rival': 3})]},
    {'body': "have you seen {rival}? 👀 they copied {biz}, down to the opening hours. even the typo on your price list",
     'replies': [
         _r('Do something new', "you changed three things. they've copied two. one of those was a mistake on purpose 😌", sanity=-2, grow={'rival': -11}),
         _r('Take it as a compliment', "it's a compliment that sells the same things as you", grow={'rival': 4})]},
)

RIVAL_MOVES = (
    {'key': 'price_cut', 'body': "{rival} just cut prices by a fifth ✂️ the whole street is talking about it",
     'replies': [
         _r('Match them for two weeks', "you matched. they blinked first. it hurt both of you", cost=[0.12, 0.12], grow={'rival': -14}),
         _r('Hold your price', None, chance={
             'p': 0.5,
             'yes': {'grow': {'rival': -10}, 'say': "they ran out by noon and closed early. people came back to {biz} 😌"},
             'no': {'demand': -0.08, 'grow': {'rival': 6}, 'say': "a few regulars went to 'just look'. they are still looking"}},
             lesson="A price cut only works for as long as someone can afford it. Know how long you could, before you join in.")]},
    {'key': 'poach', 'body': "{rival} took {staff} out for lunch 🍽️ a LONG lunch. with dessert",
     'replies': [
         _r('Give {staff} a bonus', "{staff} is staying. and told everyone the dessert was dry", cash=-0.3, grow={'mood': 12, 'rival': -5}),
         _r("Trust {staff}", None, grow={'stay': True},
            lesson="Rivals go for good staff first. How happy they already are decides how that lunch ends.")]},
    {'key': 'review', 'body': "three new one-star reviews on {biz} in ten minutes 🤨 all of them mention how great {rival} is",
     'replies': [
         _r('Report and reply calmly', "two were taken down. your reply to the third has more likes than the review", sanity=-2, rep=1, grow={'rival': -12},
            lesson="Report fake reviews with proof, and answer in public like the calm one. New customers read both."),
         _r('Review them back', None, chance={
             'p': 0.3,
             'yes': {'grow': {'rival': -8}, 'say': "nobody noticed it was you. you feel strange about it"},
             'no': {'rep': -4, 'say': "you posted it from the {biz} account 😶 everyone noticed"}})]},
    {'key': 'party', 'body': "{rival} is giving out free samples all Saturday 🎈 there's a bouncy castle. for a normal Saturday",
     'replies': [
         _r('Run your own offer', "your queue met their queue. your queue was longer 🎉", cash=-0.2, demand=0.06, grow={'rival': -13}),
         _r('Let them have Saturday', "they had Saturday. and a flat bouncy castle by 4", demand=-0.05, grow={'rival': 3})]},
    {'key': 'supplier', 'body': "your supplier says {rival} asked for the same deal as {biz} 📦 should they get it?",
     'replies': [
         _r('Order more, keep the deal', "you're the bigger customer now. {rival} pays full price", cash=-0.25, cost=[-0.05, -0.05], grow={'rival': -11}),
         _r("That's up to you", "they got the deal. your supplier got a second gift basket", grow={'rival': 5})]},
    {'key': 'hours', 'body': "{rival} now opens an hour before you and closes an hour after 🌙 the lights are always on. do they sleep?",
     'replies': [
         _r('Open earlier on busy days', "you caught the early crowd. {rival} looks tired. so do you, but better", sanity=-2, cost=0.06, grow={'rival': -12},
            lesson="Longer hours only pay when enough people come. Add the busy hours, and leave the empty ones to someone else."),
         _r('Keep your hours', "they're open at 5am. their only customer is a pigeon", grow={'rival': 1})]},
    {'key': 'copy', 'body': "{rival} copied your best seller, and gave it a nearly identical name 😐 they've added an extra 'z'",
     'replies': [
         _r('Make yours better', "new and improved. people tried both and came back to yours", cash=-0.15, rep=2, grow={'rival': -13}),
         _r('Tell everyone you were first', None, chance={
             'p': 0.5,
             'yes': {'grow': {'rival': -9}, 'say': "your regulars took it personally. one of them made badges"},
             'no': {'rep': -1, 'grow': {'rival': 2}, 'say': "people read it as arguing. over a 'z'"}})]},
    {'key': 'truce', 'body': "the owner of {rival} is at your door ☕ says it's been a hard month and wants to 'talk about working together'",
     'replies': [
         _r('Hear them out', "you swapped tips over tea. they'll stick to their side of the street", sanity=1, grow={'rival': -12},
            lesson="Rivals can be useful neighbours. Agree on being decent. Never agree on prices: that's illegal in most places."),
         _r('No thanks', "they left the tea. it was good tea", grow={'rival': -2})]},
)

RIVAL_BEATEN = ("{rival} has closed down 🏁 there's a 'thank you' note on the door and the chicken suit is for sale. "
                "Their customers are asking what time {biz} opens.")
RIVAL_LEAVES = "{rival} has moved to another part of town 🚚 no winner, but the street is yours again. They waved. You waved back."
