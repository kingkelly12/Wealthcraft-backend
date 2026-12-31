"""
Back-and-forth chats, and what people bring up later (cast.py sends both; memories.py keeps track).

CHATS[(character, situation)] = [chat(body, q(...), q(...)), ...]
    q(label, their answer, [q, q], rel, sanity, cash, remember)
    A q with two more inside it: their answer is itself a question, so the chat goes on. Two to four
    messages from them is plenty. Points come at the end: a whole chat is worth about one ordinary text. remember='topic': they bring it up again some weeks later (RECALLS).

RECALLS[topic] = {character: [chat, ...]}   the first character who's in the player's life says it
CARD_TOPICS[(everyday card key, 'left'|'right')] = topic   choices the cast hears about
MOMENT_TOPICS[moment] = topic   big changes (moments.py) somebody asks about

Same writing rules as cast_lines.py: reads like a real text, short, funny, kind. Labels at most 30
characters. No body may appear twice anywhere (it's how a repeat is recognised). {ex} works everywhere.
"""


def q(label, response, then=None, rel=0, sanity=0, cash=0, remember=None):
    extra = {**({'then': then} if then else {}), **({'remember': remember} if remember else {})}
    return (label, response, rel, sanity, cash, extra)


def chat(body, a, b):
    return (body, [a, b])


CHATS = {
    # ------------------------------------------------------------------------------------------ Mum
    ('mom', 'chat'): [
        chat("quick question. when did you last see a doctor. be honest, I can smell a lie through the phone",
             q('Last year?', "last year. LAST YEAR. what are you waiting for, a letter from your knees?", [
                 q("I'll book one this week", "thank you. I'm writing it on the fridge so it's official", rel=2, remember='doctor_yes'),
                 q('I feel completely fine', "so did your uncle. and then he sneezed and hurt his back", rel=-1, remember='doctor_no')]),
             q('What counts as a doctor?', "a person with a degree. not a video. not a tea", [
                 q("Ok ok, I'll book one", "good. ask them about your posture too", rel=2, remember='doctor_yes'),
                 q('The tea was good though', "the tea was hot water and a leaf. BOOK IT", rel=1, sanity=1, remember='doctor_no')])),
        chat("your father and I are having an argument and you are the judge",
             q('Oh no. Go on', "is it normal to put ketchup on rice. think carefully, one of us raised you", [
                 q('Absolutely not', "HA. I'm reading this to him out loud. he has left the room", rel=3, sanity=1),
                 q('Let the man live', "he's dancing. look what you've done. he's dancing with the bottle", rel=1, sanity=2)]),
             q("I'm not getting involved", "too late. you were born into this. ketchup on rice: yes or no", [
                 q('No. Never', "justice! I knew I raised you right", rel=3, sanity=1),
                 q('...yes', "this family is broken. he says thank you", rel=0, sanity=2)])),
        chat("I found your school report from when you were nine. do you want to hear it",
             q('Read it to me', "'a bright child who talks to the window.' what was at the window", [
                 q('A very good bird', "I KNEW there was a bird. I'm calling your teacher", rel=2, sanity=2),
                 q('Freedom, mum', "you were nine! free from what? snack time?", rel=1, sanity=2)]),
             q('Burn it', "never. it also says you shared your lunch every day. why did I not know this", [
                 q('Tim had no lunch', "well now I'm crying in the hallway. good child. good good child", rel=3, sanity=2),
                 q('I hated the sandwiches', "...I made those with love. and too much butter. fair", rel=1, sanity=2)])),
        chat("are you free on sunday? not a trick question. slightly a trick question",
             q('What do you need?', "someone tall to change a bulb. and to eat three plates of food. mostly the second one", [
                 q("I'll be there", "I'm already chopping onions. it's wednesday", rel=3, sanity=2, remember='visit_yes'),
                 q("I can't this week", "ok. it's fine. I'll sit in the dark with my three plates", rel=-2, sanity=-1, remember='visit_no')]),
             q('Depends on the trick', "the trick is lunch. you come for a bulb and leave with leftovers for a week", [
                 q('Ok that works on me', "it has worked on you since you were six", rel=3, sanity=2, remember='visit_yes'),
                 q('Rain check?', "I'll check the rain. and then I'll check on you", rel=-1, remember='visit_no')])),
        chat("someone from the bank called and asked for my card number. very polite young man",
             q('MUM. You said no, right?', "I said I'd call him back after my programme. should I call him back", [
                 q('Never. Block him', "blocked. he'd have liked my soup, I think. shame", rel=3),
                 q('Call your real bank', "I did it. they said well done for checking. I told them my child is very clever", rel=3, sanity=2)]),
             q('How polite?', "he called me madam TWICE. nobody in this house calls me madam", [
                 q("Scammers are polite, mum", "then I've been too nice to scammers and not nice enough to your father. hanging up", rel=2, sanity=1),
                 q('I can call you madam', "say it at dinner. in front of everyone. and yes I hung up on him", rel=3, sanity=2)])),
        chat("I'm thinking of doing something wild with my hair. nobody else knows yet",
             q('How wild are we talking?', "short. and copper. the lady called it 'autumn CEO'", [
                 q('Do it. Autumn CEO', "BOOKED. if your father faints I'm sending you the photo", rel=3, sanity=2, remember='mom_hair_yes'),
                 q('Maybe sleep on it', "you sound like my own mother. ok. one sleep", rel=1, remember='mom_hair_no')]),
             q("I'm honoured to be first", "you're second. I told the hairdresser. she's the one with the scissors", [
                 q('Then trust the scissors', "you're right. new hair, new me, same rules about shoes in the house", rel=3, sanity=2, remember='mom_hair_yes'),
                 q('Think about it first', "I've had the same hair since before you were born. I've thought about it plenty", rel=1, remember='mom_hair_no')])),
        chat("tell me one good thing that happened this week. just one. I'll wait",
             q('Something small', "small is my favourite size. what was it", [
                 q('A really good sandwich', "that's not small. a good sandwich can carry a whole week", rel=2, sanity=2),
                 q('I slept eight hours', "EIGHT. I'm telling your aunt. she's been stuck on five", rel=2, sanity=2)]),
             q('Honestly? Nothing', "ok. then I'm the good thing. I'm texting you. what was the bad thing", [
                 q('Just tired, mum', "then be tired. tired isn't failing. eat, sleep, and call me when you feel like it", rel=3, sanity=3),
                 q('Money stuff', "money stuff comes and goes. mostly goes. you'll sort it, you always do. and I'm here", rel=3, sanity=2)])),
    ],

    # --------------------------------------------------------------------------------------- Jordan
    ('bestie', 'chat'): [
        chat("hypothetically. if someone matched with their dentist. what does that someone do",
             q('Jordan. No', "the profile says 'loves honest people'. I haven't flossed since school. thoughts", [
                 q('Go on the date', "ok but if there's a silence I'm opening wide out of habit", rel=2, sanity=2, remember='jordan_date_yes'),
                 q('Find a new dentist', "I can't. I have a loyalty card. four stamps", rel=1, sanity=2, remember='jordan_date_no')]),
             q('That someone says hi', "I said 'hey, you've seen me numb'. was that too much", [
                 q('It was perfect', "they replied!!! 'you drooled beautifully'. I'm getting married", rel=3, sanity=2, remember='jordan_date_yes'),
                 q('Delete it immediately', "it's been read. I'm moving to a cave. bring snacks", rel=1, sanity=2, remember='jordan_date_no')])),
        chat("business idea. don't laugh. ok you can laugh once",
             q('Go on then', "a gym. but for napping. 'the rest room'. people pay monthly and feel guilty when they don't go", [
                 q('That... could work', "SEE. nobody cancels a gym. I'm making a logo tonight", rel=3, sanity=2, remember='jordan_idea_yes'),
                 q('Who pays to nap?', "tired people! there are billions of them! you're one of them!", rel=1, sanity=2, remember='jordan_idea_no')]),
             q('Haha. Ok, done', "that was the one laugh. it's umbrellas that text you when you leave them behind", [
                 q("I'd buy three", "you'd lose three. they'd text you from three buses. it's a movie", rel=3, sanity=2, remember='jordan_idea_yes'),
                 q('Batteries in an umbrella?', "ok yes the word 'lightning' did come up in my research", rel=1, sanity=2, remember='jordan_idea_no')])),
        chat("I need you to be honest. are my voice notes too long",
             q('The last was 11 minutes', "that one had CHAPTERS. which part lost you", [
                 q('The bit about the goose', "the goose is the whole point!! ok I'm sending a sequel", rel=2, sanity=2),
                 q('None. I loved it', "this is why you're in my will. you get the goose story rights", rel=3, sanity=2)]),
             q('I play them at 2x speed', "so to you I just sound like a very stressed squirrel", [
                 q('A wise squirrel', "putting that on my profile. 'wise squirrel, open to work'", rel=3, sanity=2),
                 q('Is that not your voice?', "I'm muting you for one hour. starting now. ok I'm back", rel=1, sanity=2)])),
        chat("are we doing a trip this year or are we lying about it in the group chat again",
             q("Let's actually go", "ok budget. are we 'nice hotel' people or 'nine of us in one tent' people", [
                 q('Tent. We are tent people', "I'll bring the speaker. you bring your back pain", rel=3, sanity=2, remember='trip_yes'),
                 q('One nice night only', "one night of robes. then we go home and eat toast for a month. deal", rel=3, sanity=2, remember='trip_yes')]),
             q('Lying, obviously', "tradition. ok which fake place are we not going to this year", [
                 q('Somewhere with a volcano', "perfect. I'm looking at flights I will never book", rel=2, sanity=2, remember='trip_no'),
                 q('Your balcony', "that's not fake. that's free. saturday. bring a chair", rel=3, sanity=2, remember='trip_no')])),
        chat("serious one. my boss gave my idea in the meeting. like it was theirs. word for word",
             q('Did you say anything?', "I said 'great idea'. TO MY OWN IDEA. what do I do", [
                 q('Email it with dates', "calm. legal. terrifying. I'm doing it. you should charge for this", rel=3, sanity=1, remember='jordan_boss_yes'),
                 q('Let it go this once', "ok. but if it happens again I'm presenting in a costume", rel=1, remember='jordan_boss_no')]),
             q('I will fight your boss', "please. they do pilates. you'd lose. but what would you do, for real", [
                 q('Tell them privately', "a grown-up conversation. disgusting. ok, tomorrow", rel=3, sanity=1, remember='jordan_boss_yes'),
                 q('Say nothing, look around', "quietly update the CV and smile. cold. I like it", rel=2, remember='jordan_boss_no')])),
        chat("ok who am I to you. in one emoji. I'm doing a survey",
             q('🐐', "the goat??? or do I smell like a goat. choose your next words carefully", [
                 q('Greatest of all time', "I'm printing this and wearing it to work", rel=3, sanity=2),
                 q('Both can be true', "wow. removing you from the survey. adding you to my prayers", rel=2, sanity=2)]),
             q('🗑️', "a BIN? explain yourself. you have one text", [
                 q('You hold so much for us', "...ok that's actually beautiful. I hate you. I'm tearing up", rel=3, sanity=2),
                 q('You were on fire once', "it was ONE barbecue. and the bin started it", rel=2, sanity=2)])),
        chat("checking in. properly. not the 'haha I'm fine' version",
             q("I'm actually alright", "good. what's the bit you're not saying", [
                 q('Money is a bit tight', "ok. then we do free things for a while. walks. my sofa. judging people's dogs", rel=3, sanity=2),
                 q('Nothing. I promise', "ok, I believe you. offer stands. sofa's always here", rel=2, sanity=2)]),
             q('Not my best week', "thank you for saying it. do you want advice, a distraction, or just company", [
                 q('Distraction please', "ok so a pigeon got on my bus today and it PAID ATTENTION TO THE STOPS", rel=3, sanity=4),
                 q('Just company', "on my way. not talking. bringing crisps", rel=4, sanity=4)])),
    ],

    # ------------------------------------------------------------------------------------------ Sam
    ('roommate', 'chat'): [
        chat("so my band got a gig. an actual one. at a venue with a door",
             q('SAM. When?', "friday week. it's us, then a magician, then karaoke. we're the calm part. will you come", [
                 q('Front row', "bring earplugs. and flowers. mostly earplugs", rel=3, sanity=2, remember='gig_yes'),
                 q("I'm busy that night", "you don't even know which friday. it's ok. I'll dedicate one to you anyway", rel=-2, sanity=-1, remember='gig_no')]),
             q('A door! Fancy', "it locks and everything. we've got four songs. one of them is good. you coming?", [
                 q('For the one good song', "it's third. be there by the second to look casual", rel=3, sanity=2, remember='gig_yes'),
                 q('Send me a video', "a video. of my big night. filmed by a magician. fine", rel=-1, remember='gig_no')])),
        chat("don't be mad. how attached were you to the blue mug",
             q('Were? WERE?', "it had a good life. it fell with dignity. I can glue it or I can buy you a new one", [
                 q('Glue it. It has character', "kintsugi. but with school glue. it's art now. do not put liquid in it", rel=3, sanity=1),
                 q('New one, please', "done. got you one that says 'world's okayest roommate'. it's for me but we can share", rel=2, sanity=1)]),
             q('Not very. Why?', "oh great. then this is a story about a mug and not a crime. tea?", [
                 q('Tea. In what mug?', "...a bowl. we're bowl people now", rel=2, sanity=2),
                 q('What else broke?', "define 'broke'. the shelf is leaning in a new direction", rel=1, sanity=1)])),
        chat("house meeting. in the kitchen. bring your thoughts on the fridge smell",
             q('I thought that was you', "I thought it was YOU. so who has been living with us", [
                 q('Open the back drawer', "found it. it was once a pepper. it has a beard. I named it Kevin and let him go", rel=2, sanity=2),
                 q('We move out. Tonight', "ok I packed my bass and one sock. ready when you are", rel=2, sanity=2)]),
             q('My thoughts are: ew', "motion passed. who's cleaning it. I vote you", [
                 q('Rock paper scissors', "I threw rock. I always throw rock. you knew that. gloves on", rel=2, sanity=2),
                 q("Fine, I'll do it", "you're a hero. I'll play something heroic while you scrub", rel=3, sanity=-1)])),
        chat("I wrote a song about living here. do you want the name or do you want to be surprised",
             q('Tell me the name', "'whose turn is it (the bins)'. it's a ballad. seven minutes", [
                 q('Play it for me', "ok. sit. don't look at me during the bridge. it gets emotional about recycling", rel=3, sanity=2, remember='song_yes'),
                 q('Is it about me?', "verse two is. you're the hero. and also the villain", rel=2, sanity=2, remember='song_no')]),
             q('Surprise me', "ok but if you hear bass at midnight, that's the surprise", [
                 q("I'll stay up for it", "you're the best audience I've ever had. you're the only audience I've ever had", rel=3, remember='song_yes'),
                 q('Surprise me at noon', "noon isn't a rock time. but for you I'll allow it", rel=2, sanity=2, remember='song_no')])),
        chat("do you ever think about how we just... live here. like we're the adults of this flat",
             q('All the time', "who approved this. I bought a sponge yesterday and felt powerful", [
                 q('Sponges are power', "I got the ones with the scratchy side. I'm basically a dad", rel=3, sanity=2),
                 q('I pay bills in pyjamas', "that's leadership. that's what leadership looks like", rel=3, sanity=2)]),
             q("You're the adult?", "I own a drill. well. I know someone with a drill. what do you bring", [
                 q('I own a plunger', "...ok you're in charge", rel=3, sanity=2),
                 q('Vibes', "the flat has enough vibes. the flat needs a plunger", rel=2, sanity=2)])),
        chat("weird question. can I practise a speech on you. my sister's getting married",
             q('Go', "'I've known my sister my whole life.' that's all I have. be brutal", [
                 q('Tell a childhood story', "oh. the time she hid in the washing machine. it's got love, it's got danger. thank you", rel=3, sanity=2, remember='speech_yes'),
                 q('Play the bass instead', "nobody has ever told me that before. usually it's the opposite", rel=3, sanity=2, remember='speech_no')]),
             q('How long is it?', "forty seconds or forty minutes. there's no middle version", [
                 q('Forty seconds', "short. sweet. leave them wanting cake. got it", rel=3, sanity=1, remember='speech_yes'),
                 q('Forty minutes, coward', "I'll need a costume change. I like how you think", rel=2, sanity=2, remember='speech_no')])),
    ],

    # ------------------------------------------------------------------------------------------- Ex
    ('ex', 'chat'): [
        chat("found your hoodie. the grey one. it's been in my car since... well. since",
             q('Can I have it back?', "yes. I could post it. or we could be normal and I hand it over like adults", [
                 q('Post it, please', "ok. I washed it. twice. it doesn't smell like anything any more. neither of us does", rel=-2, sanity=2, remember='hoodie_post'),
                 q('Hand it over, quick hello', "five minutes. a car park. very glamorous. very us", rel=3, sanity=-1, remember='hoodie_meet')]),
             q('Keep it', "it's cold in my flat so thank you. is this weird. it's a bit weird", [
                 q("A bit weird. It's fine", "you were always better at 'it's fine' than me", rel=2),
                 q('Very. Give it to charity', "ok. someone's about to be very cosy and a little heartbroken", rel=-2, sanity=2)])),
        chat("this is random but what was the name of that place with the soup",
             q("The one on the corner?", "YES. it closed. I walked past today and it's a phone shop now", [
                 q('End of an era', "it really was. good soup. good us, sometimes. anyway. have a nice night", rel=2),
                 q('Good. It was too salty', "it was SO salty. we lied to each other for a year about that soup", rel=2, sanity=2)]),
             q("Can't remember, sorry", "liar. you cried in that soup", [
                 q('The soup was spicy', "sure. 'spicy'. it was pumpkin", rel=1, sanity=2),
                 q("Let's not do this", "you're right. sorry. enjoy your evening. eat something warm", rel=-3, sanity=2)])),
        chat("I started seeing someone and I wanted you to hear it from me and not from the internet",
             q('Thank you for telling me', "that went better than the version in my head. in my head you threw something", [
                 q('I threw a sock', "a sock is fair. a sock is very mature", rel=3, sanity=1),
                 q("I'm happy for you", "I can tell you mean it. that's a bit annoying. but thank you", rel=3, sanity=2)]),
             q('The internet told me', "oh no. was it the photo with the canoe", [
                 q('You hate boats', "I STILL HATE BOATS. I'm being brave. please don't tell anyone", rel=3, sanity=2),
                 q('I blocked the canoe', "that's healthy. I'd have blocked the canoe too", rel=-1, sanity=2)])),
        chat("can I ask you something and you just answer it and we never talk about it again",
             q('One question', "was I hard to talk to. at the end. my therapist wants me to ask a real person", [
                 q('Sometimes, yes', "ok. thank you. that's the first honest thing either of us has said in months", rel=2, sanity=2),
                 q('We both were', "that's... kinder than I deserved. ok. never talking about it again", rel=3, sanity=2)]),
             q("Let's not", "fair. it was about the end anyway. you don't owe me the end", [
                 q('Thank you', "you sound well. I hope you are", rel=2, sanity=2),
                 q('Ask someone who does', "wow. ok. that one had a point on it. goodnight", rel=-5, sanity=1)], rel=-1)),
        chat("you still have my charger. I'm not being petty. it's a really good charger",
             q('It was MY charger', "it has my initials on it. in nail varnish. I was ready for this day", [
                 q('Ok. You can have it back', "leave it with the neighbour. tell them it's from 'a friend'. with the quotes", rel=2, sanity=1),
                 q('It lives here now', "enjoy your stolen electricity", rel=-3, sanity=2)]),
             q("It's yours. Come get it", "you gave in too fast. what's wrong with it", [
                 q('It only works at an angle', "THERE it is. keep it. it deserves you", rel=2, sanity=2),
                 q("Nothing. I'm just nice now", "character development. I love that for you. I still want it back", rel=3, sanity=1)])),
    ],

    # -------------------------------------------------------------------------- Your partner, dating
    ('partner', 'chat_dating'): [
        chat("ok three questions. first one: what's your most useless talent",
             q('I can whistle two notes', "at once??? that's not useless, that's a bird. second: what are you scared of that's silly", [
                 q('Automatic doors', "what if they don't open. what if they KNOW. ok I get it. third one I'm asking in person", rel=3, sanity=2),
                 q('Voicemails', "same. a voicemail is a jump scare with manners. third one's for saturday", rel=3, sanity=2)]),
             q('I always pick the slow queue', "that's a curse, not a talent. I'm driving when we go anywhere. second: cat person or dog person", [
                 q('Dog', "correct. third question is where are we taking the imaginary dog on saturday", rel=3, sanity=2),
                 q('Cat', "brave. I respect it. third question is do you want dinner on saturday", rel=3, sanity=2)])),
        chat("my friends want to meet you. all of them. at once. no pressure. some pressure",
             q('What should I know?', "one will ask your star sign, one will ask your salary, one just stares. she's lovely", [
                 q("I'll bring snacks", "you've already won. they can be bought. very cheaply", rel=3, remember='friends_yes'),
                 q('Could we wait a bit?', "of course. I'll tell them you're real and just very busy", rel=1, sanity=1, remember='friends_no')]),
             q('How many is all?', "seven. eight if the one with the drone comes", [
                 q('Bring it on', "I'm wearing something nice so we look like a trailer for a film", rel=3, remember='friends_yes'),
                 q('Two at a time?', "a tasting menu of friends. ok. I can arrange that", rel=2, sanity=1, remember='friends_no')])),
        chat("I have a confession and it's about the film we watched",
             q('You hated it', "I slept through the whole middle. who was the man with the boat", [
                 q('There was no boat', "then I had a really good dream. ok I owe you a film. you pick", rel=3, sanity=2),
                 q('The boat was the hero', "I KNEW IT. wait, are you joking. I can't tell. I like that I can't tell", rel=3, sanity=2)]),
             q('You cried', "ONE tear. at the DOG. how did you see that, it was dark", [
                 q('You held my sleeve', "I did do that. I'd do it again", rel=4, sanity=2),
                 q('I was crying too', "over the dog??? ok this is getting serious, you and me", rel=4, sanity=2)])),
        chat("what's your perfect sunday. mine involves no trousers and a big bread",
             q('Sleep till noon', "acceptable. and then? the afternoon is where people reveal themselves", [
                 q('Market and a long walk', "ok I'm coming. I'll bring a bag for the bread", rel=3, sanity=2),
                 q('More sleep', "a purist. I'll be the one next to you, eating quietly", rel=3, sanity=2)]),
             q('How big is the bread?', "you'd need both arms. it's more of a friend than a bread", [
                 q('I want to meet the bread', "sunday. eleven. wear something you don't mind getting flour on", rel=4, sanity=2),
                 q("I'm jealous of the bread", "don't be. it's got no conversation. you've got loads", rel=3, sanity=2)])),
        chat("I had a weird day and you're the person I wanted to tell. so. hi",
             q('Tell me everything', "somebody at work cried in the lift and I just... held their coffee. was that enough", [
                 q('That was exactly right', "ok. I needed someone to say that. thank you. you're good at this", rel=4, sanity=2),
                 q('Do you need a hug?', "a bit, yes. can I come over. I'll bring the coffee I'm still somehow holding", rel=4, sanity=2)]),
             q('Hi. Weird how?', "good weird and sad weird. do you want the sad one or the good one", [
                 q('The sad one first', "it's smaller now that you asked. funny how that works", rel=4, sanity=2),
                 q('The good one', "a stranger gave me half an orange on the train. I think about it every hour", rel=3, sanity=2)])),
    ],

    # --------------------------------------------------------------------- Your partner, committed up
    ('partner', 'chat_together'): [
        chat("can we talk about money for five minutes. it's not bad. I made a drink for it",
             q('Five minutes. Go', "I think we should each have a bit that's just ours, no questions. and a pot that's both. yes?", [
                 q('Yes. How much each?', "small. enough for silly things. I already know what mine is and you're not allowed to ask", rel=3, sanity=2, remember='pot_yes'),
                 q('One pot for everything?', "that works too. but then you will see how much I spend on candles", rel=2, sanity=1, remember='pot_no')]),
             q('What kind of drink?', "a fizzy one. it's a celebration that we're people who talk about money", [
                 q("Ok. Let's do the sums", "look at us. spreadsheets and bubbles. nobody can stop us", rel=3, sanity=2, remember='pot_yes'),
                 q('Can we do it tomorrow?', "tomorrow. I'm writing it down. in pen", rel=0, remember='pot_no')])),
        chat("I have an interview. I haven't told anyone. I'm telling you",
             q("That's huge. For what?", "a proper step up. I keep thinking they've got the wrong person", [
                 q('They picked you on purpose', "ok I'm writing that on my hand for the waiting room", rel=4, sanity=2, remember='interview_yes'),
                 q('Want to practise with me?', "yes. you be the scary one. use the voice you use with the internet company", rel=4, sanity=1, remember='interview_yes')]),
             q('Do you want it?', "I think so. I'm scared of wanting it. does that make sense", [
                 q('Completely. Go anyway', "go anyway. ok. that's the plan. go anyway", rel=4, sanity=2, remember='interview_yes'),
                 q("It's ok to say no too", "I know. I think I needed to hear both. thank you", rel=3, sanity=2, remember='interview_no')])),
        chat("you did the face yesterday. the 'everything is fine' face. is everything fine",
             q('Mostly', "'mostly' has a whole story in it. do you want to tell it now or on a walk", [
                 q('On a walk', "shoes on. I'll bring your jacket because you'll say you don't need it", rel=4, sanity=3),
                 q('Now. Quickly', "I'm listening. nothing on, no phone. well, this phone", rel=4, sanity=2)]),
             q("It's just my face", "I know your face. I've studied it. I could teach a class", [
                 q('Ok. I was worried', "thank you. next time say it on the day, not the day after. I'm on your side", rel=4, sanity=2),
                 q('What grade do I get?', "top marks for face. needs improvement in telling me things", rel=2, sanity=2)])),
        chat("what would you do if we had a completely free week. no work. no family. no phones",
             q('Somewhere by water', "a lake or the sea. think. this tells me who you are", [
                 q('The sea', "then we'd come home salty and burnt and happy. ok. I'm starting a jar", rel=4, sanity=2, remember='week_yes'),
                 q('A lake', "quiet. cold. nobody selling anything. ok. I'm starting a jar", rel=4, sanity=2, remember='week_yes')]),
             q('Not leave the bed', "a whole week? we'd run out of snacks by tuesday", [
                 q('We could train a snack dog', "this is why I'm with you. the planning", rel=3, sanity=3, remember='week_no'),
                 q('Tuesday we go to the shop', "in pyjamas. as a couple. as an event", rel=3, sanity=2, remember='week_no')])),
    ],

    # ------------------------------------------------- Your partner, while you live together (on top of the above)
    ('partner', 'chat_home'): [
        chat("we need to decide something important. what do we do with the chair",
             q('The haunted chair?', "it's not haunted. it creaks when it's sad. keep it or free it", [
                 q('Free it', "I put it outside with a note. someone took it in four minutes. it's living its best life", rel=2, sanity=2),
                 q('Keep it. It is family', "fine but it gets a cushion. and it does NOT get a name. I named it Gordon", rel=3, sanity=2)]),
             q('I love that chair', "you've never sat in it. you put trousers on it. it's a trouser stand", [
                 q('A beautiful trouser stand', "ok. it stays. but one day guests will need to sit and they'll sit on your jeans", rel=3, sanity=2),
                 q('...ok, it can go', "growth. I'm proud of you. I'm also very fast, it's already outside", rel=3, sanity=2)])),
        chat("small thing. it bothers me a bit when you're on your phone at dinner. just saying it early, while it's small",
             q("You're right. I'm sorry", "thank you for not making it a thing. can we do a basket by the door", [
                 q('Phones in the basket', "deal. and if the basket rings we let it ring", rel=4, sanity=2, remember='phones_yes'),
                 q('Only on weekdays?', "ok, weekdays. I'll take it. we're negotiating like a tiny country", rel=2, sanity=1, remember='phones_yes')]),
             q('I was checking work', "I know. I'm not cross. I just like you more than whoever was emailing", [
                 q('I like you more too', "then put them on mute and tell me about your day", rel=4, sanity=2, remember='phones_yes'),
                 q('Work is busy right now', "ok. then tell me when it's not. I'll be here with the pasta", rel=-2, sanity=-1, remember='phones_no')])),
    ],
}

# Mum only invites you over when you don't live with her.
NEEDS_OWN_PLACE = {"are you free on sunday? not a trick question. slightly a trick question"}


RECALLS = {
    # --- Promises and answers from the chats above ---------------------------------------------------
    'doctor_yes': {'mom': [chat("so. the doctor. the fridge and I have been waiting",
        q("I went. I'm healthy", "thank goodness. taking the note off the fridge. putting a gold star on", rel=3, sanity=2),
        q('...I forgot', "I'm booking it for you. what's your free day. there's no such thing as 'none'", rel=-2, sanity=-1))]},
    'doctor_no': {'mom': [chat("I'm not mentioning the doctor. I'm just saying hello and not mentioning it",
        q("Fine. I'll go, mum", "I didn't say anything! (thank you. I'll sleep tonight)", rel=3),
        q('Hello to you too', "hello. drink water. that's as medical as I'll be", rel=1, sanity=1))]},
    'visit_yes': {'mom': [chat("the bulb you changed is still working. your father says hello to it when he walks in",
        q('Tell the bulb I said hi', "it flickered. it misses you. come again soon", rel=3, sanity=2),
        q("I'll come back for food", "that's the only reason anyone comes back. and it works", rel=3, sanity=2))]},
    'visit_no': {'mom': [chat("I changed that bulb myself in the end. I stood on two chairs. don't tell anyone",
        q('MUM. Call me next time', "ok. there are three more bulbs. I'm calling you now", rel=3),
        q('You are a legend', "I am. my knees are not. come and see us soon", rel=2, sanity=1))]},
    'mom_hair_yes': {'mom': [chat("the hair has been a SUCCESS. the lady at the market asked if I was my own daughter",
        q('Autumn CEO strikes again', "your father keeps opening doors for me. we've been married for decades. suddenly, doors", rel=3, sanity=2),
        q('Send me a photo', "sent you nine. they're all of my forehead. but you can see the colour", rel=2, sanity=2))]},
    'mom_hair_no': {'mom': [chat("I slept on the hair idea. fourteen times. I'm still dreaming in copper",
        q('Then do it, mum', "BOOKED. thursday. there's no turning back", rel=3, sanity=2),
        q('Your hair is lovely now', "that's sweet. it's also what your father said. suspicious", rel=2, sanity=2))]},
    'jordan_date_yes': {'bestie': [chat("update on the dentist: third date. they still flinch when I eat toffee",
        q("I'm so proud of you", "I've flossed 19 days in a row. this is what love does to a person", rel=3, sanity=2),
        q('Is it getting serious?', "they gave me a toothbrush. for THEIR place. you tell me", rel=3, sanity=2))]},
    'jordan_date_no': {'bestie': [chat("had my checkup with the dentist I didn't date. longest thirty minutes of my life",
        q('Did they say anything?', "'you've been grinding your teeth.' YES. SINCE THE MESSAGE", rel=2, sanity=2),
        q('You survived', "I got my fifth stamp. next cleaning is free. was it worth it. yes", rel=2, sanity=2))]},
    'jordan_idea_yes': {'bestie': [chat("remember my idea you said could work? I told my uncle. he wants to put in actual money",
        q('Write everything down first', "you sound like a lawyer in a good way. ok. contract. on real paper", rel=3, sanity=1),
        q('YOUR UNCLE? The goat one?', "he sold the goats. he's liquid. it's happening", rel=2, sanity=2))]},
    'jordan_idea_no': {'bestie': [chat("so I tested the idea you didn't believe in. you were right and I'd like to complain about it",
        q('What happened?', "zero sales. one hug. from my cousin. anyway I've got a new one", rel=2, sanity=2),
        q('At least you tried it', "that's true. most people just talk. I talk AND lose $12", rel=3, sanity=2))]},
    'trip_yes': {'bestie': [chat("ok I opened a trip fund. it has $11 in it. one of us needs to be better at this",
        q("I'll put some in on payday", "we're going to be so sunburnt. I'm so happy", rel=3, sanity=2),
        q('$11 is a start', "$11 is a sandwich and a dream. I'll take it", rel=2, sanity=2))]},
    'trip_no': {'bestie': [chat("someone in the group chat just asked how our trip was. the one we made up. what do I say",
        q('It was life-changing', "said it. they want photos. I'm drawing some", rel=3, sanity=2),
        q('Tell them the truth', "'we stayed home and ate crisps.' they said it sounds perfect. it was, actually", rel=3, sanity=2))]},
    'jordan_boss_yes': {'bestie': [chat("UPDATE. I did what you said about my boss. they apologised. in WRITING",
        q('I knew you could do it', "they put my name on the slide. my name! spelled wrong! but there!", rel=4, sanity=2),
        q('Frame it', "already printed it. it's on the wall next to the kebab receipt", rel=3, sanity=2))]},
    'jordan_boss_no': {'bestie': [chat("my boss did it again. my idea, their mouth. I'm done being quiet",
        q('Say it in the room', "I did. I said 'as I wrote on monday'. you could hear a pen drop. it was my pen", rel=3, sanity=2),
        q('Want help with your CV?', "yes please. what's a fancy word for 'does everything'", rel=3, sanity=1))]},
    'gig_yes': {'roommate': [chat("I keep thinking about the gig. you clapped in the wrong place and it was the best bit",
        q("It wasn't the wrong place", "the magician clapped too. you started something", rel=3, sanity=2),
        q('When is the next one?', "a birthday party. for a seven-year-old. we're learning the shark song", rel=3, sanity=2))]},
    'gig_no': {'roommate': [chat("the gig went well by the way. eleven people. one of them was asleep but in a supportive way",
        q("I'm sorry I missed it", "it's ok. there's another one. there's always another one. that's the band's name now", rel=2),
        q('Eleven is a crowd', "ELEVEN IS A CROWD. thank you. that's what I told my dad", rel=2, sanity=2))]},
    'song_yes': {'roommate': [chat("remember the bins song? the neighbour asked for the lyrics. we have a FAN",
        q('We made it', "she did ask if we could sing it less. but she knew all the words", rel=3, sanity=2),
        q('I want royalties', "you get 10% of the zero dollars and all of the fame", rel=2, sanity=2))]},
    'song_no': {'roommate': [chat("finished that song about the flat. your verse has a key change",
        q('Am I the hero or villain?', "listen for the tambourine. tambourine means villain", rel=2, sanity=2),
        q('Play it tonight', "you asked. nobody has ever asked. I need a minute", rel=3, sanity=2))]},
    'speech_yes': {'roommate': [chat("the wedding speech. your advice. people CRIED. my aunt stood up",
        q('You did it, Sam', "I did it. we did it. my sister wants to send you cake", rel=4, sanity=2),
        q('Good crying?', "mostly good. one was the bill for the flowers", rel=3, sanity=2))]},
    'speech_no': {'roommate': [chat("I took your advice about the wedding. it was a bold choice. nobody will ever forget it",
        q('Is that good or bad?', "the groom's grandma asked for an encore so I'm choosing 'good'", rel=3, sanity=2),
        q("I'm so sorry", "don't be. I've been booked for two more weddings", rel=3, sanity=2))]},
    'hoodie_post': {'ex': [chat("the post says your hoodie was delivered. I hope it still fits. I hope you're ok too",
        q('It does. And I am', "good. that's good. no reply needed to this one", rel=2, sanity=2),
        q('Thanks for sending it', "of course. it was always yours", rel=2, sanity=1))]},
    'hoodie_meet': {'ex': [chat("it was nice seeing you in that car park. you look well. annoyingly well",
        q('You too', "ok let's stop there while we're both being nice", rel=2, sanity=1),
        q('It was a good five minutes', "it was twelve. but yes", rel=3))]},
    'friends_yes': {'partner': [chat("my friends won't stop talking about you. the staring one said 'keep'. she's never said a word before",
        q('I passed!', "with honours. and they finished your snacks in the car", rel=3, sanity=2),
        q('What did drone guy say?', "he has footage. he says you have 'good angles'", rel=3, sanity=2))]},
    'friends_no': {'partner': [chat("my friends still think I made you up. one of them asked if you're a character",
        q('Ok. This weekend', "I'm telling them to dress nicely and act normal. they can only do one", rel=4, sanity=1),
        q('What kind of character?', "tall, mysterious, always busy. I said that's about right", rel=2, sanity=2))]},
    'pot_yes': {'partner': [chat("our shared pot has money in it. I looked at it today and felt like a grown-up in an advert",
        q("We're so good at this", "we are. I also spent my silly money on a tiny hat. for the cactus", rel=3, sanity=2),
        q("Don't look at my silly money", "I'd never. I heard a parcel arrive. I heard nothing", rel=3, sanity=2))]},
    'pot_no': {'partner': [chat("remember the money chat. I'd still like to have it. I've still got the fizzy drink",
        q('Tonight. I promise', "I'm putting two glasses out so you can't escape", rel=3, sanity=1),
        q('Can it wait for payday?', "it can. but the bubbles can't. ok. payday", rel=-1))]},
    'interview_yes': {'partner': [chat("I GOT IT. the job. I read the email four times and then I called you and then I hung up because I was screaming",
        q("I'm SO proud of you", "you told me to go. I went. dinner's on me tonight", rel=5, sanity=4),
        q('Scream again. For me', "I did. a man on the bus clapped", rel=4, sanity=4))]},
    'interview_no': {'partner': [chat("I didn't go for that job in the end. and I feel lighter. is that allowed",
        q('Of course it is', "thank you for not making it a big thing. or a sad thing", rel=4, sanity=2),
        q('The right one will come', "yes. and when it does you can do the scary voice", rel=3, sanity=2))]},
    'week_yes': {'partner': [chat("the jar for our free week is getting heavy. I shake it when I'm sad. it sounds like waves",
        q('How much is in it?', "not telling. enough for the bus there. we might have to live there", rel=3, sanity=2),
        q("I'll add to it tonight", "put it in slowly so I can listen", rel=4, sanity=2))]},
    'week_no': {'partner': [chat("I've been looking at snack dogs. they don't exist. I've been looking at normal dogs and imagining",
        q('What did you name it?', "Biscuit. it can carry one (1) crisp. we'd be so happy", rel=3, sanity=3),
        q('No dogs. Not yet', "'not yet'!!! that's a yes with a hat on. noted", rel=3, sanity=2))]},
    'phones_yes': {'partner': [chat("dinner's been really nice lately. since the phone thing. I just wanted to say I noticed",
        q('I noticed too', "you tell better stories when you can't look them up", rel=4, sanity=2),
        q('The basket misses us', "the basket is thriving. it's got a doily now", rel=3, sanity=2))]},
    'phones_no': {'partner': [chat("I ate dinner with the top of your head again last night. it's a nice head. I'd like the front",
        q("You're right. Phone away", "thank you. there you are", rel=3, sanity=1),
        q('One more busy week', "you said that three weeks ago. ok. one", rel=-4, sanity=-2))]},

    # --- What you did on a card -----------------------------------------------------------------------
    'loan_no': {'bestie': [chat("btw that $50 I asked you for. I sorted it. and you saying no was fair. I've been bad at paying people back",
        q('No hard feelings?', "none. you were honest. that's rarer than $50", rel=3, sanity=2),
        q('I just had a tight month', "I know. next coffee is on me. a small one. I'm healing, not rich", rel=3, sanity=2))]},
    'plants': {'mom': [chat("how are your two plants. I'm asking because I know you and I know plants",
        q('One is thriving', "and the other one is learning. talk to it. I talk to mine. they gossip", rel=2, sanity=2),
        q('We lost one, mum', "it's ok. everybody loses the first one. I've lost a whole garden. try again", rel=2, sanity=1))]},
    'recipe_yes': {'mom': [chat("I showed everyone the photo of the stew you cooked. your aunt zoomed in. she said 'good colour'",
        q('From HER? Wow', "I know. she once called a wedding cake 'brave'. this is big", rel=3, sanity=2),
        q("I'm cooking it again", "'just enough' of everything. you've got it now. it's in your hands", rel=3, sanity=2))]},
    'recipe_no': {'mom': [chat("did you ever listen to my voice note about the stew. it says it's still unplayed. it has a little blue dot",
        q('Listening right now', "skip to minute six. the first five are about the pot", rel=3),
        q('I was saving it', "for what. for the museum? cook the stew, baby", rel=-1))]},
    'dentist_yes': {'mom': [chat("I heard you went to the dentist. by yourself. nobody even chased you",
        q("I'm a responsible adult", "I'm telling the whole family. smile in every photo from now on", rel=3, sanity=2),
        q('It only hurt a bit', "that's what being an adult is. it only hurts a bit, and then there's a bill", rel=2, sanity=2))]},
    'dentist_no': {'bestie': [chat("you know that tooth you keep pretending is fine. you did the wince again today when you had the cold drink",
        q("Ok. I'll book the dentist", "proud of you. small filling now or big drama later", rel=2),
        q('It was a normal wince', "there's no such thing as a normal wince", rel=0, sanity=-1))]},
    'cooking': {'bestie': [chat("so when do I get one of the five meals from that cooking class. I've waited very politely",
        q('Tonight. Bring yourself', "bringing a fork and a review. be nervous", rel=3, sanity=2),
        q('I can only do garlic', "garlic is a personality. I'll bring bread", rel=3, sanity=2))]},
    'bet': {'bestie': [chat("not judging you about that $50 'sure win'. I've done it too. they always say sure",
        q('Never again', "good. next time someone says 'sure' we go for ice cream with the money", rel=3, sanity=2),
        q('The next one is sure', "that's what the last one was. step away from the app, I love you", rel=1, sanity=-1))]},
    'scissors': {'bestie': [chat("your hair's growing back nicely since the kitchen scissors. I can say that now. enough time has passed",
        q('You said it looked good!', "I said it looked 'brave'. listen to the words I use", rel=2, sanity=2),
        q('Never speak of it', "speak of what. I saw nothing. I have one photo", rel=2, sanity=2))]},
    'shelf': {'roommate': [chat("I've been respecting your labelled shelf for weeks now. I'd like that to be noticed",
        q('Noticed. Take one yoghurt', "a YOGHURT. with permission. it tastes completely different", rel=3, sanity=2),
        q('Good. Keep going', "I also labelled mine. it's just a jar of olives. help yourself", rel=2, sanity=2))]},
    'karaoke': {'bestie': [chat("a stranger just stopped me and asked if I'm friends with 'the karaoke one'. that's you. you're the karaoke one",
        q('My public needs me', "same place friday. the microphone has been asking about you", rel=3, sanity=2),
        q('Tell them I retired', "legends always say that before the comeback", rel=2, sanity=2))]},
    'dinner_no': {'bestie': [chat("missed you at my birthday dinner. the fries were $18 and there were nine of them. you were right not to come",
        q("Let me make it up to you", "fries at yours. any number. happy birthday to me", rel=3, sanity=2),
        q('$2 a fry is criminal', "I named each one. they deserved names at that price", rel=2, sanity=2))]},
    'dinner_yes': {'bestie': [chat("still thinking about my birthday dinner. you singing at the waiter. he's asked if we're coming back",
        q('Did he say why?', "he wants to know if we're a band", rel=3, sanity=2),
        q('Same time next year', "tradition. I'm saving up for the fries already", rel=3, sanity=2))]},
    'raise': {'mom': [chat("you asked your boss for more money. on your own. I want to hear exactly what you said. word for word",
        q('My voice shook, mum', "and you said it anyway. that's what brave is. shaky and out loud", rel=3, sanity=2),
        q('I said I was worth it', "my child said THAT? I'm wearing my good shoes today", rel=3, sanity=2))]},
    'sams_party': {'roommate': [chat("found another balloon from the house party. behind the oven. it's still going. it's stronger than us",
        q('Let it live here', "he pays no rent but he's great company", rel=3, sanity=2),
        q('How is it not dead?', "spite, I think. he's seen things. he saw you dance", rel=2, sanity=2))]},
    'flu': {'mom': [chat("half the family is sneezing. did you get your flu shot or did you 'risk it'. I already know",
        q("I'll get it this week", "thank you. it's one little scratch. you used to be so brave for a sticker", rel=2),
        q("I'm invincible", "you're a person with a nose. wear a scarf at least", rel=-1))]},
    'lunch_yes': {'mom': [chat("your chair is still pulled out from sunday lunch. I haven't pushed it back in. it looks nice like that",
        q("I'll be back soon, mum", "bring your washing. I know you want to", rel=4, sanity=2),
        q('Leave it for me', "I'm leaving it. your father put his newspaper on it. I moved the newspaper", rel=3, sanity=2))]},
    'lunch_no': {'mom': [chat("we saved you a plate last sunday. then your father ate it on monday. so there's no plate. but there was one",
        q('Save me one this week', "TWO plates. one is a decoy for your father", rel=3, sanity=2),
        q('Busy times, sorry mum', "I know. you're building a life. just let me feed it sometimes", rel=1))]},
    'ex_coffee': {'bestie': [chat("so are we going to talk about the coffee with {ex} or do I keep pretending I didn't see you",
        q('It was just coffee', "it's never just coffee. it's coffee plus history. you ok though?", rel=2, sanity=2),
        q('It was a mistake', "it was a $14 lesson. come over. I have biscuits and no opinions", rel=3, sanity=2))]},

    # --- When your life changes ------------------------------------------------------------------------
    'm_new_job': {'mom': [chat("so?? the new job?? do they know how lucky they are. did you eat lunch or did you 'grab something'",
        q('I like it so far', "good. be kind to the cleaner and the person who fixes the printer. those are the real bosses", rel=3, sanity=2),
        q("I'm lost most of the day", "everyone is lost for the first month. some people stay lost and become managers. you'll be fine", rel=3, sanity=2))],
        'bestie': [chat("how's the new job. who's the villain. there's always one by the first week",
        q('Someone called Derek', "DEREK. it's always a Derek. tell me everything", rel=3, sanity=2),
        q("I think it's me", "honestly? respect. wear it well", rel=2, sanity=2))]},
    'm_promoted': {'mom': [chat("promoted!! I told the bus driver. I told the woman behind me on the bus. she cried. well, she nodded",
        q('Thank you for believing', "I've believed since you organised your socks by feeling. you were four", rel=4, sanity=3),
        q("It's mostly more meetings", "then sit up straight in them. that's my child in there", rel=3, sanity=2))]},
    'm_job_lost': {'bestie': [chat("hey. thinking about you since the job thing. not going to say 'everything happens for a reason'. it just sucks",
        q('It really does', "yep. ok. today we're sad. tomorrow we fix one line of your CV. one line. deal?", rel=4, sanity=3),
        q("I'll find something", "I know you will. and until then, my sofa and my crisps are your sofa and your crisps", rel=3, sanity=2))],
        'mom': [chat("I'm not calling to ask about work. I'm calling to ask if you've eaten. in that order",
        q("I've eaten, mum", "good. then the rest can be fixed. you've been knocked down before. you were a very wobbly baby", rel=3, sanity=3),
        q('Not really hungry', "soup is coming. don't argue. it's already in the car", rel=3, sanity=2))]},
    'm_moved': {'mom': [chat("how's the new place. is there damp. is there a smoke alarm. is there a window I can wave at",
        q('No damp. Two windows', "TWO. I'll wave at both. I'm bringing you a plant and a mop", rel=3, sanity=2),
        q('The neighbour sings', "is it good singing. if it's good singing, that's a feature", rel=2, sanity=2))]},
    'm_moved_back': {'mom': [chat("it's nice having you home. I'm not saying forever. I'm saying I bought the cereal you like",
        q('Thank you, mum', "there's no shame in coming home. that's what it's for. now move your shoes", rel=4, sanity=3),
        q('Only for a little while', "of course. a little while. I've cleared you a whole shelf for your little while", rel=3, sanity=2))]},
    'm_new_car': {'bestie': [chat("so you have a car now. as your best friend I'd like to formally apply for the front seat",
        q('Application accepted', "I bring snacks, bad directions and one very good playlist", rel=3, sanity=2),
        q('You pay for fuel', "I'll pay in vibes and one (1) car wash", rel=2, sanity=2))]},
    'm_lost_car': {'bestie': [chat("moment of silence for your car. it never judged our singing",
        q('It was a good car', "it was. welcome back to the bus. I saved you the seat with the leg room", rel=3, sanity=2),
        q("I'm saving money at least", "look at you, finding the good bit. walking buddies?", rel=3, sanity=2))]},
    'm_breakup': {'bestie': [chat("day whatever of the breakup. have you drunk water. have you texted them. those are my only two questions",
        q('Water yes, texting no', "elite. that's the hardest combo in the game. I'm so proud of you", rel=3, sanity=4),
        q('Water no, texting yes', "ok give me the phone. I'll hold it. you hold this glass", rel=3, sanity=2))]},
    'm_new_love': {'bestie': [chat("you've been smiling at your phone for a week and it's not at my texts. explain",
        q("I've met someone", "I KNOW. your whole face is doing it. when do I get to be scary at them", rel=3, sanity=2),
        q("It's nothing yet", "'yet'!! I heard 'yet'. I'm buying a hat for the wedding", rel=2, sanity=2))]},
    'm_new_baby': {'mom': [chat("I look at the photos of the baby before I get out of bed. all of them. it takes an hour. are YOU sleeping",
        q('Not even slightly', "I'm coming on saturday. I'll hold the baby, you hold a pillow. no talking", rel=4, sanity=4),
        q('We found a rhythm', "a rhythm! at this stage! your child is a genius. it's from my side", rel=3, sanity=2))]},
    'm_founded': {'bestie': [chat("so you just... started a company. like a person in a documentary. do you have a desk yet",
        q('The desk is a bed', "every documentary starts exactly like this. keep the receipts", rel=3, sanity=2),
        q("I'm terrified", "good. terrified people read the contract. I'm your first fan. do I get a badge", rel=3, sanity=2))]},
    'm_startup_ended': {'mom': [chat("I kept the first message you ever sent me about your company. it's printed. it's in the drawer with your baby teeth",
        q('That means a lot, mum', "you built something from nothing. nobody can take that part", rel=4, sanity=4),
        q("It's over now, mum", "the company is. you're not. there's a difference and I'll say it until you hear it", rel=4, sanity=4))]},
    'm_new_business': {'mom': [chat("my child, a business owner. do you give a discount to mothers. asking for a mother",
        q('For you, always', "good. I'll still pay full price. that's how you support people. but offer it", rel=3, sanity=2),
        q('Everybody pays, mum', "THAT'S my business owner. I'm so proud I could haggle", rel=3, sanity=2))]},
    'm_lost_business': {'bestie': [chat("drove past where your business was. felt weird. how are you doing with it",
        q('Bit sad. Bit relieved', "both allowed. you ran a whole business. I can't run a bath", rel=3, sanity=3),
        q('On to the next thing', "love that. rest first though. the next thing can wait a week", rel=3, sanity=2))]},
}

CARD_TOPICS = {
    ('friend_loan', 'left'): 'loan_no', ('plant_parent', 'right'): 'plants',
    ('mom_recipe', 'right'): 'recipe_yes', ('mom_recipe', 'left'): 'recipe_no',
    ('dental_checkup', 'right'): 'dentist_yes', ('dental_checkup', 'left'): 'dentist_no',
    ('cooking_class', 'right'): 'cooking', ('sure_win', 'right'): 'bet', ('haircut', 'left'): 'scissors',
    ('roommate_snacks', 'right'): 'shelf', ('karaoke_night', 'right'): 'karaoke',
    ('birthday_dinner', 'left'): 'dinner_no', ('birthday_dinner', 'right'): 'dinner_yes',
    ('ask_raise', 'right'): 'raise', ('roommate_party', 'right'): 'sams_party', ('flu_shot', 'left'): 'flu',
    ('sunday_lunch', 'right'): 'lunch_yes', ('sunday_lunch', 'left'): 'lunch_no', ('ex_wants_to_talk', 'right'): 'ex_coffee',
}

# Brought up only while you live somewhere else than Mum's / while you two share a home.
OWN_PLACE_TOPICS = {'visit_yes', 'visit_no', 'lunch_yes', 'lunch_no'}
SHARED_HOME_TOPICS = {'phones_yes', 'phones_no'}

# First match first: the news people ask about soonest.
MOMENT_TOPICS = {
    'job_lost': 'm_job_lost', 'breakup': 'm_breakup', 'startup_ended': 'm_startup_ended', 'new_baby': 'm_new_baby',
    'founded': 'm_founded', 'new_business': 'm_new_business', 'lost_business': 'm_lost_business', 'new_job': 'm_new_job',
    'promoted': 'm_promoted', 'moved_back': 'm_moved_back', 'moved': 'm_moved', 'new_love': 'm_new_love',
    'lost_car': 'm_lost_car', 'new_car': 'm_new_car',
}
