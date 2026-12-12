"""
Everything the cast can text. cast.py picks from these after a week ends, and never sends a line a
player has received in the last 30 days (so add freely: more lines = more variety).

LINES[(character, situation)] = [(body, [reply, reply]), ...]
    character: mom, bestie (Jordan), roommate (Sam), ex (Riley, or your latest ex from the life story),
               partner (whoever you're with, from the life story: app/game/story.py)
    reply: (label, their answer or None, relationship, sanity, cash)
Bodies may use {age} (birthdays) and {what} (the missed bill). Anything may use {ex} / {EX} (the ex's
name), and partner lines may use {kid} (your youngest child's name), {spouse} (husband or wife) and
{fiance} / {FIANCE} (fiancé or fiancée): what your partner calls you.

New lines can go straight into LINES or into the batches at the bottom (merged in on import).

Writing rules: reads like a real text (lowercase is fine, short, emoji sparingly), funny, kind.
"""

LINES = {
    # ------------------------------------------------------------------------------------------ Mom
    ('mom', 'birthday'): [
        ("HAPPY {age}TH BIRTHDAY MY BABY 🎂🎂 I sent you a little something. call me!!", [
            ('Calling now ❤️', "best gift is hearing your voice. (the $50 is also nice)", 6, 5, 50), ('ty mom', "ok. love you. the $50 is for food not 'experiences'", 1, 0, 50)]),
        ("HAPPY BIRTHDAY!! {age} years ago you ruined my sleep forever 🥳 money is in your account", [
            ('Sorry about that ❤️', "worth it. mostly. eat cake", 6, 5, 50), ('you love it', "I do. don't tell your father", 3, 2, 50)]),
        ("my baby is {age}. I'm not crying, I'm cutting onions. at the office. HAPPY BIRTHDAY 🎉", [
            ('Love you mom', "love you more. wear something warm", 6, 5, 50), ('put the onions down', "never. happy birthday", 2, 3, 50)]),
        ("Happy {age}th!! I found your baby photos and sent them to the family group. you're welcome 📸", [
            ('MOM no', "your aunt says you were a very round baby", 6, 5, 50), ('Iconic, honestly', "THAT'S my child", 6, 4, 50)]),
        ("HAPPY BIRTHDAY SWEETHEART. at {age} I already had a sofa. no pressure. here's $50 toward a sofa", [
            ('Sofa fund activated', "good. get a washable one", 6, 5, 50), ('noted, no pressure', "none at all. (some)", 1, 0, 50)]),
        ("{age}!!! blow a candle for me. if you don't have a candle use the toaster. actually don't", [
            ('No toasters were harmed', "good. proud of you", 6, 5, 50), ('too late', "I'm calling the fire department and also you", 2, 2, 50)]),
    ],
    ('mom', 'missed'): [
        ("honey the bank called about {what}?? is everything ok 😟", [
            ("It's handled 😅", "ok... you'd tell me if it wasn't right?", -1, -1, 0), ('...can you spot me $150?', "just this once. and we're talking about a budget at thanksgiving", -4, 0, 150)]),
        ("a letter about {what} came to MY house. why does it have my address 😳", [
            ('Old habits. Sorting it', "sort it before your father opens it", -1, -1, 0), ('...could you cover $150?', "I will. you will be washing my car until you're 40", -4, 0, 150)]),
        ("I had a feeling. a mother knows. is it {what}?", [
            ('How do you DO that', "I can't tell you. fix it ok?", 1, -1, 0), ("It's under control", "your voice is doing the thing. call me", -1, -2, 0)]),
        ("sweetie about {what}. I'm not angry. I'm sitting down.", [
            ('I have a plan', "a plan! on paper? good", 2, 1, 0), ('Please stay seated', "oh no.", -3, -2, 0)]),
        ("your aunt says people who miss {what} end up on the news. I told her to mind her business. but also pay it", [
            ('Paying it, I promise', "that's my kid. aunt can choke on that", 2, 0, 0), ('Which news channel', "not funny. a bit funny", -1, 1, 0)]),
        ("do you need me to remind you about {what}? I can set alarms. many alarms", [
            ('One alarm is enough', "I have set eleven", 1, -1, 0), ("I'm an adult mom", "an adult with a late bill. love you", -2, -1, 0)]),
        ("money stuff happens. {what} will survive until you call me back. right?", [
            ('Calling you tonight', "good. bring your numbers, I'll bring snacks", 5, 3, 0), ('Right. Probably.', "'probably' is not a payment method", -1, -1, 0)]),
        ("I lit a candle for {what}. it's the least I can do. actually it is the least", [
            ('Appreciate the candle', "it's scented. you're welcome", 2, 1, 0), ('Cash would also work', "bold. no", -2, 0, 0)]),
    ],
    ('mom', 'payday'): [
        ("payday!! proud of you. put some in savings ok? ❤️", [('I will mom ❤️', "that's my kid", 3, 0, 0), ('lol no', "I didn't raise you to say lol no to me", -2, 1, 0)]),
        ("is today the money day?? buy one vegetable with it for me", [('Buying a whole broccoli', "a whole one! look at you", 3, 1, 0), ('Fries are a vegetable', "I'm turning this car around", -1, 2, 0)]),
        ("you got paid. I can feel it. don't buy a drone", [('No drones, promise', "or a second drone", 2, 0, 0), ('What about a small drone', "NO", -1, 2, 0)]),
        ("payday tip from your mother: save first, spend what's left. your father does it backwards. look at him", [('Wise woman', "write that down", 3, 0, 0), ('Poor dad', "he's fine. he has me", 1, 1, 0)]),
        ("money's in? remember the electricity is not optional", [('Bills first, I swear', "my work here is done", 3, 0, 0), ('Candles exist', "I'm not raising a pirate", -2, 1, 0)]),
        ("proud of my working child 🥹 treat yourself to one (1) small thing", [('One small thing', "show me a photo", 3, 2, 0), ('Define small', "smaller than you're thinking", 0, 1, 0)]),
        ("I saw an article about emergency funds. I printed it. it's coming in the mail", [("Can't wait to ignore it", "I highlighted it. you can't", -1, 1, 0), ("I've started one", "I'm framing this text", 5, 1, 0)]),
        ("payday! if anyone asks you to 'invest' today the answer is call your mother", [('Noted. Calling first', "perfect. I'm a very good filter", 3, 0, 0), ('Even if it is a sure thing?', "ESPECIALLY then", 1, 0, 0)]),
        ("happy payday. your cousin spent theirs in one afternoon. be better than your cousin", [('Low bar, clearing it', "high jump champion", 3, 1, 0), ('Cousin had fun though', "cousin has no towels", -1, 1, 0)]),
        ("did you pay yourself first? like the lady on the podcast said", [('You listen to podcasts?', "I'm very current. save something", 2, 1, 0), ('I paid the pizza place first', "I'm going to pretend I didn't see that", -2, 2, 0)]),
    ],
    ('mom', 'casual'): [
        ("how do I send a photo. I've sent your aunt a video of the floor for 3 minutes", [('Press the camera button', "which camera. there are two cameras", 3, 1, 0), ('Keep the floor, it is art', "your aunt did say it was calming", 2, 2, 0)]),
        ("are you drinking water. real water. coffee is not water", [('Drinking some now', "good. I can hear you not doing it", 2, 1, 0), ('Coffee is bean water', "I'm mailing you a bottle", 0, 2, 0)]),
        ("I saw someone who looked like you. I waved. it was not you. he waved back. we're friends now", [('Mom you cannot collect strangers', "his name is Devon. he says hi", 2, 3, 0), ('Say hi to Devon', "he asked if you have a pension", 3, 2, 0)]),
        ("what is a 'situationship'. your cousin says they're in one. is it contagious", [('Very. Wash your hands', "I'm calling your cousin", 1, 2, 0), ("It's complicated mom", "everything with you lot is complicated", 1, 1, 0)]),
        ("thumbs up if you're alive 👍", [('👍', "wonderful. now a full sentence", 3, 0, 0), ('Alive and thriving', "thriving! screenshotting this", 4, 1, 0)]),
        ("your old bedroom is now my craft room. I thought you should hear it from me", [('My posters!', "they're safe. one is a coaster", -1, 1, 0), ('Slay, craft queen', "I've made 40 candles. please take some", 4, 2, 0)]),
        ("I made too much food. I'm not asking you to visit. I'm just saying there is lasagne", [('On my way', "bring the containers back this time", 5, 5, 0), ('Save me some', "I'll guard it from your father", 2, 2, 0)]),
        ("do you have a doctor. an actual one. not the internet", [('I have an appointment', "I'm so proud I might faint. good thing you have a doctor", 4, 0, 0), ('WebMD has been great', "oh my goodness", -2, -1, 0)]),
        ("I joined a pottery class. I made a bowl. it is mostly a plate. it is yours", [('I will treasure the plate-bowl', "it leaks. treasure it anyway", 4, 3, 0), ('Is soup allowed', "not even a little", 2, 3, 0)]),
        ("random question: do you still have your passport. don't ask why", [('...why', "no reason. your uncle. don't worry", 1, 0, 0), ("Somewhere. Probably.", "FIND IT", 0, -1, 0)]),
        ("the neighbour's child just bought a flat. I'm only telling you because I'm petty", [('Petty queen', "thank you. I've been practising", 2, 2, 0), ("I'm getting there", "I know. you're the better child anyway", 4, 2, 0)]),
        ("I've learned a new word: 'delulu'. am I using it right: your father is delulu", [('Perfect usage', "I will be using it constantly", 3, 3, 0), ('Please never say it again', "delulu delulu delulu", 1, 3, 0)]),
        ("it's cold. wear a coat. I don't care if it's not cold where you are", [('Coat on', "good child", 2, 0, 0), ("It's 30 degrees", "a light coat", 1, 2, 0)]),
        ("do you want grandma's old blender. it has one speed: violence", [('Yes. Obviously.', "I'll wrap it in a towel for everyone's safety", 3, 2, 0), ('I fear the blender', "wise. grandma did too", 2, 2, 0)]),
        ("I had a dream you were a dentist. just checking you're not a dentist", [('Not that I know of', "ok good. it was stressful. you kept charging me", 2, 2, 0), ('Open wide', "STOP", 3, 3, 0)]),
        ("sending you a recipe. step one is 'caramelise onions'. I know. I know. try", [('Trying tonight', "take a photo of the smoke", 3, 2, 0), ('Step one defeated me', "start with toast then", 1, 1, 0)]),
        ("your father tried to fix the sink. we now have two sinks' worth of water", [('Call a plumber', "he says he IS a plumber now", 2, 3, 0), ('Send video', "sending. he can't know it's you", 3, 3, 0)]),
        ("just checking in. no reason. no agenda. (when did you last call)", [('Calling now', "oh! I wasn't ready. 20 minutes", 5, 4, 0), ('Soon, I promise', "'soon' is not a date", -1, 0, 0)]),
        ("I downloaded an app that tells me where my family is. I deleted it. too much power", [('Thank you for your restraint', "it was very tempting", 3, 2, 0), ('Mom that is chilling', "you were at a taco place. at 1am. that's all I saw", -1, 1, 0)]),
        ("how's work. and don't say 'fine'. 'fine' is a lie word", [('Honestly? Busy', "that's allowed. eat lunch", 3, 2, 0), ('Fine', "I'm putting the kettle on, call me", -1, 0, 0)]),
        ("I've started walking in the mornings. I know every dog's name and no human's", [('Who is the best dog', "Biscuit. no contest", 3, 3, 0), ('Proud of you', "you made my morning", 5, 2, 0)]),
        ("if you ever feel stuck, remember you once got stuck in a laundry basket for an hour and got out", [('Inspirational', "I took photos first", 3, 4, 0), ('You left me in there?', "it was 20 minutes of quiet. I needed it", 2, 3, 0)]),
        ("I'm making a family group chat for recipes only. your uncle has already posted a car", [('Leave him, it is a nice car', "it is. don't tell him", 2, 2, 0), ('Remove him', "I don't know how. send help", 2, 2, 0)]),
        ("quick: is it 'LOL' when someone's hamster dies? I may have sent it", [('MOM', "I thought it was lots of love!!", 2, 4, 0), ('Send flowers. Now.', "on it. never texting again", 3, 3, 0)]),
        ("I kept your first drawing. it's a horse. or a chair. either way, masterpiece", [("It was clearly a horse-chair", "visionary", 4, 3, 0), ('Sell it, I need rent', "never. it's priceless. zero dollars", 1, 1, 0)]),
    ],

    # --------------------------------------------------------------------------------------- Jordan
    ('bestie', 'birthday'): [
        ("HBD 🎉 another year closer to a 401k. drinks on me this weekend", [("I'm holding you to that", "bet. I'll bring my coupon app", 4, 3, 0), ("Can't afford to age", 'none of us can. happy birthday anyway', 2, 1, 0)]),
        ("happy {age}th you ancient creature 🦖 your knees are officially a topic now", [('My knees are fine (crack)', "heard that from here", 3, 3, 0), ('Rude. Accurate.', "that's friendship", 4, 2, 0)]),
        ("it's your birthday so I'm legally required to be nice. you're ok I guess ❤️", [('Frame this', "do not screenshot", 4, 4, 0), ('Say more', "you're pushing it. fine. love you", 5, 3, 0)]),
        ("{age}!!! I got you a gift. it's a surprise. it's me showing up. surprise", [('Best gift (cheap)', "priceless. literally free", 4, 4, 0), ('Bring cake or leave', "demanding at {age}. respect. cake it is", 3, 3, 0)]),
        ("happy birthday!! remember when we said we'd have it together by now 😂", [('Define together', "owning matching socks. neither of us made it", 4, 3, 0), ('Speak for yourself', "oh you have a spreadsheet now. look at you", 1, 2, 0)]),
        ("HBD. I wrote you a poem. roses are red, you're {age} now, I forgot the rest, wow", [('Beautiful. Weeping.', "I'm available for weddings", 4, 3, 0), ('Refund please', "no refunds on art", 2, 2, 0)]),
    ],
    ('bestie', 'rough'): [
        ("you've been quiet this week. you ok?", [('Not really tbh', "ok I'm coming over with snacks. no arguments", 5, 6, 0), ('All good!', "...ok. I'm here if that changes", -1, -2, 0)]),
        ("your last 'haha' had no h's behind it. what's going on", [('It was a rough one', "scream into this chat. I'm ready", 5, 5, 0), ('Haha', "that's worse. I'm calling", 1, 1, 0)]),
        ("emergency friend check. rate your week out of 10 and no lying", [('A solid 3', "3s get ice cream. non negotiable", 4, 5, 0), ('11!! (lie)', "the lie detector is just me and I detect it", 0, 0, 0)]),
        ("I can smell burnout from here. it smells like cold coffee", [('Guilty', "phone down, shoes on, we're walking", 4, 6, 0), ("I'm fine it's fine", "famous last words of a fine person", 0, -1, 0)]),
        ("do you need advice, snacks or silence. pick one, I deliver all three", [('Snacks', "excellent choice. crisps incoming", 4, 5, 0), ('Silence', "...", 3, 4, 0)]),
        ("hey. whatever it is, it's not your whole life. it's a week. a stupid week", [('Needed that', "anytime. I charge in hugs", 6, 6, 0), ('Very stupid week', "the stupidest. we'll get a better one", 4, 3, 0)]),
        ("I'm sending you 14 videos of cats. do not reply until you've watched them", [('The cats healed me', "science", 4, 7, 0), ('I have no time for cats', "everyone has time for cats", -1, 2, 0)]),
        ("when did you last sleep like a person", [('Define person', "horizontal, dark room, no phone. try it", 2, 3, 0), ('Tonight, I promise', "I'll be checking. creepily", 3, 4, 0)]),
        ("you ghosted the meme I sent. now I'm worried. it was a GOOD meme", [("Sorry, rough week", "forgiven. the meme will wait. will you tell me about it", 5, 4, 0), ('It was mid', "ok you're clearly unwell", -2, 1, 0)]),
        ("reminder: you're allowed to be bad at adulting some weeks. I'm bad at it most", [('You really are', "wow. but yes. we're a team of disasters", 4, 5, 0), ('Thank you', "that's what the group chat of two is for", 5, 4, 0)]),
    ],
    ('bestie', 'broke'): [
        ("bro your bank account just called me crying 💀", [('help 😭', "free activities this weekend. I'm thinking park + sad sandwiches", 3, 3, 0), ("I'm fine. Totally fine.", "that's what the titanic said", 0, -1, 0)]),
        ("saw your spending. spiritually. are we ok", [('We are not ok', "ok: pasta night at yours, everyone brings one tomato", 3, 3, 0), ('It was an investment', "in what. in WHAT", 1, 1, 0)]),
        ("your wallet filed a missing persons report", [('For itself, yes', "I'll put up posters", 3, 3, 0), ("It'll turn up", "on payday, briefly", 1, 1, 0)]),
        ("congrats on funding the local economy single handedly", [('Someone had to', "the mayor would like a word", 3, 3, 0), ('No regrets', "some regrets. a few. I can see them", 1, 1, 0)]),
        ("I have a financial plan for you: step one, stop. step two, see step one", [('Revolutionary', "I'll be doing a talk", 2, 2, 0), ('What about treats', "treats are in step three. there is no step three", 2, 2, 0)]),
        ("are we in our broke era? because I have matching outfits for it", [('Broke and iconic', "matching. frugal. unstoppable", 4, 4, 0), ('Speak for yourself', "your last purchase says otherwise", -1, 0, 0)]),
        ("if you need dinner I have rice and a dangerous amount of confidence", [('On my way', "bring a fork. I only have one", 4, 4, 0), ('I have noodles at home', "look at us. chefs", 2, 2, 0)]),
        ("remember that thing you bought? how is it. was it worth the soup diet", [('Worth every sip', "I respect the commitment", 2, 3, 0), ('We do not speak of it', "understood. moment of silence", 3, 1, 0)]),
        ("I'm hosting a 'free things only' weekend. attendance mandatory", [("What's on", "library, sunset, and judging dogs", 4, 5, 0), ('Can I pay to skip', "the whole point has escaped you", -1, 1, 0)]),
        ("your account balance is giving 'minimalist'", [('Aesthetic choice', "very clean. very empty", 3, 3, 0), ('Ouch', "love you. the numbers don't", 1, 0, 0)]),
    ],
    ('bestie', 'social'): [
        ("last night was LEGENDARY 😂 we're never doing that again (we're doing it again)", [('Same time next week?', "my wallet says no. my heart says yes", 4, 2, 0), ('My wallet is in the ER', 'tell it to stay strong', 2, 0, 0)]),
        ("I have your left shoe. I have questions", [('Keep it, I need closure', "I'm putting it on a shelf", 3, 3, 0), ("That's not my shoe", "oh no. then whose shoe is this", 2, 3, 0)]),
        ("we told a stranger our whole life stories. his name is Gary. he follows me now", [('Gary seemed nice', "Gary has opinions about your ex", 3, 3, 0), ('Block Gary', "I can't. he gave us fries", 2, 2, 0)]),
        ("do you remember promising to start a podcast with me", [('I remember nothing', "good because I bought a microphone", 2, 3, 0), ('Episode one drops never', "bold of you to think I'll let this go", 3, 3, 0)]),
        ("my head. my money. my dignity. all gone. 10/10 night", [('Worth it', "say it again but quieter", 3, 2, 0), ('Never again', "see you friday", 2, 2, 0)]),
        ("you sang. loudly. there is footage. it will be used at your wedding", [('Delete it', "it's already in three clouds", 1, 1, 0), ('I was incredible', "you were certainly something", 3, 4, 0)]),
        ("splitwise says you owe me for 'emergency kebab'. it was an emergency", [('Fair, paid', "friendship restored", 3, 0, -12), ("I don't recall the kebab", "the kebab recalls you", -2, 1, 0)]),
        ("I woke up with a traffic cone. we should talk about it", [('Return it quietly', "mission accepted. wearing black", 3, 3, 0), ('Name it', "its name is Colin", 4, 4, 0)]),
    ],
    ('bestie', 'casual'): [
        ("yo if I sell one kidney can we get a boat. hypothetically", [('Both of us sell one. Matching', "that's the friendship I signed up for", 4, 4, 0), ('Absolutely not', "boring. correct. boring", 1, 1, 0)]),
        ("I've been staring at a spreadsheet so long the cells have started to blink", [('Go outside', "what's outside. is it formatted", 2, 2, 0), ('Same, solidarity', "two zombies. one excel", 3, 1, 0)]),
        ("quick vote: is cereal for dinner a cry for help", [("It's a lifestyle", "THANK you", 3, 3, 0), ('Yes. Come eat real food', "you had me at free", 4, 2, 0)]),
        ("I downloaded a language app. I can now say 'the duck is sad' in three languages", [('Is the duck ok', "no. none of them are", 3, 4, 0), ('Useful for travel', "extremely, if you meet a sad duck", 3, 3, 0)]),
        ("rate my new haircut: ●", [('10/10 very round', "it's what the barber chose for me", 3, 3, 0), ('I need a photo', "you couldn't handle it", 2, 2, 0)]),
        ("do you ever think pigeons are just city chickens with trust issues", [('Constantly', "my person", 4, 3, 0), ('Please sleep', "can't. pigeons", 1, 2, 0)]),
        ("I said 'you too' when the waiter said enjoy your meal. I'm moving countries", [('He has a meal sometimes', "that's... actually comforting", 4, 3, 0), ("I'll help you pack", "you're so supportive it's suspicious", 2, 3, 0)]),
        ("we're old now. I got excited about a sponge today", [('Which sponge', "the good kind. with the scratchy side", 3, 3, 0), ('Embarrassing', "you own a favourite mug. don't start", 3, 3, 0)]),
        ("if I text you 'banana' at a party it means rescue me", [('Understood. Banana protocol', "you're the only one I trust with this", 5, 3, 0), ("What if you want a banana", "then I'll say 'the yellow one'", 3, 3, 0)]),
        ("my plant has a new leaf. I'm basically a farmer", [('Congrats farmer', "taking my first harvest in 2041", 3, 3, 0), ('Overwatering it, probably', "how dare you. yes", 1, 1, 0)]),
        ("what's your villain origin story. mine is the self checkout", [('Group projects', "valid. terrifying", 3, 3, 0), ('A printer', "say no more", 4, 3, 0)]),
        ("I joined a gym. I've been once. I'm paying to feel guilty", [("I'll go with you", "oh no. accountability", 4, 3, 0), ('Cancel it', "they require a written essay and my firstborn", 2, 2, 0)]),
        ("send me a song. no skips. I trust you with my commute", [('Sending an absolute banger', "if it's whale sounds I'm blocking you", 4, 4, 0), ("I only have one song", "play it until we both hate it", 2, 2, 0)]),
        ("reminder that we've been friends so long you've seen my frosted tips era", [('I have the photos', "I'll pay for silence", 3, 4, 0), ('We never speak of it', "bless you", 4, 2, 0)]),
        ("I cooked. nothing caught fire. I want a medal", [('🥇', "I'm adding it to my CV", 3, 3, 0), ('What did you make', "toast. ambitious toast", 3, 3, 0)]),
        ("hypothetical: how much to sleep in a furniture store overnight", [('Free if you commit', "meet me by the beds at closing. kidding. mostly", 3, 4, 0), ('Your bail is not in my budget', "that's fair and also hurtful", 1, 2, 0)]),
        ("you free this week or are you doing 'self care' (a nap)", [('Free! Let us do nothing together', "nothing. my favourite", 5, 4, 0), ('Nap. Do not disturb', "respect the nap", 0, 5, 0)]),
        ("my autocorrect changed 'meeting' to 'meatball' in an email to my boss", [('How was the meatball', "he scheduled a follow up meatball", 3, 4, 0), ('Resign immediately', "already packed my desk plant", 2, 3, 0)]),
        ("I've made a bucket list. item one: find a bucket", [('Aim high', "item two is a bigger bucket", 3, 3, 0), ('I have a spare', "see? this is why we're friends", 4, 3, 0)]),
        ("thinking of becoming a morning person. talk me out of it", [('Mornings are a scam', "knew I could count on you", 3, 2, 0), ("Do it. I believe in you", "ugh, support. gross. thank you", 4, 3, 0)]),
    ],

    # ------------------------------------------------------------------------------------------ Sam
    ('roommate', 'casual'): [
        ("who ate my leftovers. I'm not mad. I'm just disappointed", [('Guilty. Buying you dinner', "apology accepted. extra guac", 5, 0, -15), ('Must have been a ghost', "the ghost left a fork in the sink", -4, 0, 0)]),
        ("band practice at ours friday? it'll be quiet I promise", [('Sure, why not', "you're the best. bring earplugs", 4, -3, 0), ('I have work Saturday', "fair. we'll do the acoustic version (still loud)", -1, 0, 0)]),
        ("the dishes have started a civilisation. they have a flag", [('I will negotiate', "bring sponge. and diplomacy", 3, -1, 0), ('Those are your dishes', "some of them are citizens of your plates", -2, 0, 0)]),
        ("I wrote a bass line at 3am and I need you to hear it. now. you're awake right", [('I am NOW', "ok it goes: bwom. bwom bwom. thoughts?", 3, -3, 0), ('Sam it is 3am', "art doesn't have office hours", -3, -1, 0)]),
        ("we're out of toilet paper. this is not a drill", [("Buying the big pack", "a hero. a soft, 3-ply hero", 5, 0, -12), ('Your turn', "I bought the last one. in March. it was a good one", -3, -1, 0)]),
        ("did you move my charger or has it begun walking", [('It is on your head', "...how long have you let me look", 3, 2, 0), ('Not me', "then the flat is haunted by someone with 12% battery", 0, 0, 0)]),
        ("I adopted a cactus. he lives in the bathroom now. his name is Steve", [('Welcome Steve', "he says thanks. through spikes", 4, 2, 0), ('Why the bathroom', "humidity. also drama", 2, 2, 0)]),
        ("the wifi password is now 'doTheDishes2'. you're welcome", [('Subtle', "it's a lifestyle password", 2, 1, 0), ('I am changing it back', "I'll change it to something worse", -2, 1, 0)]),
        ("I cooked. there's smoke. don't panic. panic a little", [('Opening all windows', "you're a good one", 4, -1, 0), ('What did you do', "I asked an egg to be something it wasn't", 2, 2, 0)]),
        ("can my cousin crash on the sofa for 'a night'", [('One night', "define night", 3, -2, 0), ('Absolutely not', "he's already on the sofa. so", -3, -2, 0)]),
        ("I put your name on the rota. you're 'bins' forever", [('I accept bins', "a true leader", 4, 0, 0), ('I demand a vote', "the vote was held. you weren't there", -2, 1, 0)]),
        ("movie night? I have popcorn and a very strong opinion", [("I'm in", "great. no talking during my favourite bit (all of it)", 5, 5, 0), ('Early night', "traitor. I'll narrate it through the wall", -1, 1, 0)]),
        ("the heating is on 28 degrees. was that you. are you a lizard", [('I am a lizard', "respect. split the bill, lizard", 1, 1, -10), ('Turning it down', "my wallet loves you", 3, 0, 0)]),
        ("someone's used my expensive shampoo and now they smell incredible", [('Replacing it, sorry', "forgiven. you do smell amazing", 4, 0, -10), ('I smell like this naturally', "you smell like $14 of coconut", -2, 2, 0)]),
        ("learning the drums. just so you know. in advance", [('Sam. No.', "too late. they arrive tuesday", -2, -2, 0), ('Electric ones? With headphones?', "...ok fine. compromise legend", 4, 1, 0)]),
        ("I left a banana in my bag for 9 days. we need to talk to the bag", [('Burn the bag', "it's been a good bag. it deserved better", 3, 2, 0), ('I will not be involved', "coward. fair", 0, 1, 0)]),
        ("the neighbour knocked. I hid. we're both hiding now. get down", [('Hiding', "excellent. stay low until they give up", 4, 2, 0), ('I will answer it', "if it's about the drums I don't live here", 1, -1, 0)]),
        ("your plant is dying and it keeps looking at me", [('Water it for me?', "done. it forgave me. it hasn't forgiven you", 4, 1, 0), ('It is resting', "it is resting in peace", -1, 1, 0)]),
        ("I made too much curry. help me or it wins", [('Reporting for curry duty', "two spoons, one pot, no mercy", 5, 5, 0), ('Save me a bowl', "I'll write your name on it. in curry", 3, 3, 0)]),
        ("hypothetically if a mug broke and it was your favourite mug", [('SAM', "it died doing what it loved. holding tea", -3, -1, 0), ('Hypothetically you replace it', "hypothetically I already ordered one", 3, 1, 0)]),
        ("do you hear that. no? exactly. I broke the amp", [('Moment of silence', "enjoy it. new one comes friday", 3, 3, 0), ('This is the best day', "wow. noted. writing a song about you", -2, 3, 0)]),
        ("flat meeting. agenda: 1. bins 2. snacks 3. whether soup is a drink", [('Soup is a drink', "sensible. you may stay", 4, 3, 0), ('Soup is a meal', "we have a lot to discuss", 2, 2, 0)]),
        ("I've been in the shower so long I solved a few things", [('Did you solve the water bill', "that was not among them", 1, 1, 0), ('Share the wisdom', "ducks are just boats that eat bread", 3, 3, 0)]),
        ("I labelled my food. I labelled your food too. yours says 'also Sam's'", [('Absolutely not', "worth a try", 1, 2, 0), ('Fine, sharing is caring', "you've made a powerful enemy of your own snacks", 4, 1, 0)]),
        ("the washing machine ate one of my socks and I need to sit with that", [('A moment for the sock', "he was the left one. he knew", 3, 2, 0), ('Check behind the drum', "I'm not going back in there", 1, 1, 0)]),
        ("I told my mum you're 'the responsible one'. don't ruin it. she's visiting", [('Cleaning now', "you're the best fake adult I know", 5, -2, 0), ('You lied to your mother', "a lie of love. hide the cone", 1, 1, 0)]),
        ("quick question: how do you put out a candle that's on a pizza box", [('WATER. NOW', "handled. the box had a good life", 2, -2, 0), ('Why is it on the box', "ambience", 1, 1, 0)]),
        ("our delivery driver knows my name, my order and my emotional state", [('Tip him extra', "he deserves a pension", 3, 1, -5), ('Cook once this week', "bold words from a cereal-for-dinner person", 0, 1, 0)]),
        ("I'm doing a no-spend week. can I borrow everything you own", [('Take the pasta', "a feast. I'll remember this", 4, 0, 0), ('Defeats the point', "the point is MY wallet", -1, 1, 0)]),
        ("there's a spider in the hall the size of a decision. I've moved out", [('Cup and paper, I got this', "I'll write songs about you", 5, -1, 0), ('He pays rent now', "if he does dishes he can stay", 2, 3, 0)]),
        ("I reorganised the fridge by vibes. milk is with the happy things", [('Where are the sad things', "your lettuce. bottom drawer", 3, 3, 0), ('Put it back', "the milk is thriving, leave it", 0, 1, 0)]),
        ("you left the door unlocked. I locked it. then I locked myself out. help", [('Coming', "I'm sitting on the step reflecting", 4, -1, 0), ('Reflect a bit longer', "the neighbour's cat has joined me. we're fine", -2, 2, 0)]),
        ("I'm trying to keep a sourdough starter alive and I've named it after you", [('Honoured', "it's very needy. good name", 3, 3, 0), ('Rename it', "too late. it answers to it", 1, 2, 0)]),
    ],

    # ---------------------------------------------------------------------------------------- Riley
    ('ex', 'casual'): [
        ("u up?", [('...yeah', "lol remember when we... nvm. goodnight", 6, -6, 0), ('Blocked.', None, -15, 4, 0)]),
        ("saw something that reminded me of you. anyway how's life", [('Good actually. You?', "good. good good. very good. ok bye", 4, -3, 0), ('Busy thriving', "wow. ok. thriving. cool", -6, 3, 0)]),
        ("do you still have my hoodie", [('I do. Come get it', "keep it. it looks better on you. ignore that", 6, -4, 0), ('It is a cleaning rag now', "savage. deserved", -8, 4, 0)]),
        ("random but what was the name of that pizza place", [('Tony\'s. Why', "no reason. taking someone. a friend. a hungry friend", 2, -4, 0), ('Google exists', "ok google. rude google", -5, 2, 0)]),
        ("your netflix profile is still on my account. it has been judging my choices", [('Delete it', "I can't. it knows too much", 1, -2, 0), ('It was right to judge', "wow. true though", 3, 1, 0)]),
        ("not to be weird but your dog sends his regards. well. my dog. our dog. the dog", [('Give him a treat', "he misses you. he's the only one. mostly", 5, -3, 0), ('He was never ours', "tell that to his face. you can't. because he's cute", -4, 0, 0)]),
        ("I'm doing really well. just thought you should know. unprompted", [('Happy for you', "oh. that was... nice. suspicious", 5, -1, 0), ('Cool story', "it's a GREAT story", -4, 2, 0)]),
        ("found a photo of us. you have terrible hair in it", [('So did you', "ok yes. we were a matching disaster", 4, -2, 0), ('Burn it', "already framed it. kidding. maybe", -2, 1, 0)]),
        ("my new partner can't parallel park. just saying. no reason", [('Not my problem', "correct. completely correct. bye", -3, 3, 0), ('Neither can you', "WOW. blocked in my heart", -5, 4, 0)]),
        ("happy random tuesday", [('It is friday', "I knew that", 2, 0, 0), ('Happy tuesday', "see this is why it didn't work. you agree too fast", 3, -2, 0)]),
        ("I took up running. mostly away from my problems. you were one", [('Keep running', "personal best today", -3, 3, 0), ('Proud of you honestly', "...don't be nice, it confuses me", 6, -2, 0)]),
        ("can I have the air fryer", [('Absolutely not', "worth a try. you always did love that thing more", -2, 2, 0), ('Fine, take it', "wait really? are you ok??", 6, -2, 0)]),
        ("your song came on. skipped it. then went back. anyway", [("We had a song?", "WOW", -6, -1, 0), ('Still a good song', "it is. unfortunately", 6, -5, 0)]),
        ("my mum asked about you. I told her you moved to antarctica", [('The penguins say hi', "she believed it. she's knitting you a scarf", 3, 2, 0), ('Tell her the truth', "the truth is boring. antarctica has penguins", 1, 0, 0)]),
        ("I'm only texting because I'm at the dentist and bored", [('Floss, {ex}', "you still care. disgusting", 3, 1, 0), ('Do not text under drills', "he's not drilling. yet. oh no", 1, 1, 0)]),
        ("did you take the good scissors", [('Yes. No regrets', "monster. those cut EVERYTHING", -3, 3, 0), ('Check your drawer', "...they were there. we will not discuss this", 2, 2, 0)]),
        ("just so we're clear I won the breakup. I have a plant now", [('I have two plants', "this isn't over", -2, 4, 0), ('Congrats on the plant', "thank you. it's fake. don't tell anyone", 4, 2, 0)]),
        ("I dreamt you apologised. it was beautiful. very unrealistic", [('Sorry for something', "oh my god. is this real", 7, -3, 0), ('Keep dreaming', "I will. nightly. for free", -4, 3, 0)]),
        ("what's your wifi password. asking for no reason from outside", [('{EX}', "joking!! I'm on the bus", 1, -3, 0), ('GetOverIt123', "that one's actually good. rude but good", -4, 4, 0)]),
        ("I saw you liked a photo from 2019. brave", [('Accident', "sure. at 2am. thumbs are wild like that", 3, -4, 0), ('I stand by it', "...it was a good haircut", 6, -3, 0)]),
        ("you left a sock here. one sock. I think it's a message", [('The message is keep it', "I'll treasure the sock", 4, -2, 0), ('Post it', "I'm not paying postage for one sock", -1, 1, 0)]),
        ("we should be friends. like normal people who definitely never cried in a car park", [('Friends. Sure', "great. so normal. loving this", 5, -2, 0), ('Let us not', "yeah no that's smart. ugh. smart", -5, 4, 0)]),
        ("thought you'd like to know the neighbours still hate us. me. hate me", [('They hated me more', "true. you sang in the stairwell", 3, 2, 0), ('Not my neighbours now', "cold. fair. cold", -3, 2, 0)]),
        ("I need a plus one for a wedding. don't. forget I asked", [('Forgotten', "good. great. it's on the 14th if you remember", 2, -3, 0), ('Is there cake', "three tiers. think about it", 5, -4, 0)]),
        ("just finished a self help book. chapter 4 was about you", [('Was I the hero', "you were the 'before'", -3, 2, 0), ('Hope it helped', "...it did actually. thanks", 6, -1, 0)]),
        ("I made your pasta recipe. it's worse when I do it", [('You skip the salt', "SO that's it", 5, -2, 0), ('Some magic cannot be copied', "insufferable. correct", 2, 2, 0)]),
        ("do you ever think about that road trip", [('The flat tyre? Yes', "best worst day", 6, -5, 0), ('Nope', "liar. you still have the keyring", -4, 1, 0)]),
        ("my horoscope said 'reach out'. so. reaching. that's it", [('Your horoscope is messy', "she really is", 3, 0, 0), ('Mine said ignore you', "you made that up. didn't you. DIDN'T YOU", -4, 4, 0)]),
        ("ok last text ever. (not a promise)", [('See you next week', "you know me too well. disgusting", 4, -3, 0), ('Accepted', "oh. you didn't have to accept it THAT fast", -4, 3, 0)]),
        ("I cut my own fringe. I just needed someone to know", [('Send a photo', "never. I'm wearing a hat until spring", 4, 2, 0), ('We have all been there', "...that was weirdly kind", 5, 0, 0)]),
    ],
    # ------------------------------------------------------------------------- Your partner
    # Milestones are sent the moment they happen (story.apply_choice); the rest after a week ends.
    ('partner', 'met'): [
        ("hey it's me 😊 just wanted to say I had a really good time", [('Me too. Again soon?', "yes. obviously. pick a day", 6, 3, 0), ('Who is this', "...the person you just spent 3 hours with??", -3, 2, 0)]),
        ("ok I'm home. that was fun. you're fun. this is me being chill about it", [('Very chill. Same', "great. two chill people. texting at midnight", 6, 3, 0), ('You are not chill', "I'm extremely not chill. goodnight", 4, 3, 0)]),
        ("saved your number as 'do not text first'. texting first anyway", [('Rules are for cowards', "exactly. what are you doing saturday", 6, 3, 0), ('Respect the rules', "too late. rules broken. you're stuck with me", 3, 2, 0)]),
        ("random question: favourite snack? asking for a future date reason", [('Anything with cheese', "noted. building a whole plan around cheese", 6, 2, 0), ('Surprise me', "dangerous. ok", 4, 2, 0)]),
    ],
    ('partner', 'committed'): [
        ("so we're official 🥹 I changed my status. and told my mum. and my group chat. sorry", [('Tell the whole city', "already drafted the billboard", 6, 4, 0), ('That was fast', "I've been waiting WEEKS. let me be dramatic", 3, 2, 0)]),
        ("my person. that's you. just checking it still sounds right", [('Sounds perfect', "ok good I'm grinning at the bus stop", 7, 4, 0), ('Say it again', "my person 🫶", 6, 4, 0)]),
        ("first official thing as a couple: argue about where to eat. go", [('Your choice', "wrong answer, I never know", 3, 2, 0), ('Chicken place', "THIS is why we work", 5, 3, 0)]),
    ],
    ('partner', 'engaged'): [
        ("WE'RE ENGAGED. I keep looking at my hand. I can't stop", [('Me neither', "we're going to be so annoying about this", 7, 5, 0), ('Look at the road', "I'm on the bus, it's fine. LOOK AT IT", 5, 4, 0)]),
        ("my aunt has already asked about the wedding budget. I said 'love is the budget'", [('Love does not pay the venue', "ugh. spreadsheet tonight?", 6, 3, 0), ('Iconic answer', "she was not impressed", 4, 3, 0)]),
        ("{fiance}. I've said it out loud eleven times today", [('Twelve', "{FIANCE}", 6, 4, 0), ('Practise on me', "hi {fiance}. ok I'm done. not done", 6, 4, 0)]),
    ],
    ('partner', 'married'): [
        ("good morning to my {spouse} and nobody else. still feels unreal", [('Married people text this?', "married people text this. get used to it", 7, 5, 0), ('Good morning spouse', "ugh I love that word", 7, 5, 0)]),
        ("we're married!! also the caterer wants the last payment. romance", [('Paying it now', "hero. legend. spouse", 6, 2, 0), ('Romance is dead', "romance is alive, it's just invoiced", 4, 3, 0)]),
        ("thank you for marrying me. that's the whole text", [('Thank you for saying yes', "🥹 stop. no don't stop", 8, 5, 0), ('Best decision ever', "I'm screenshotting this for future arguments", 6, 4, 0)]),
    ],
    ('partner', 'baby'): [
        ("look at {kid} sleeping. I can't believe we made a whole person", [('Best thing we ever did', "I cried at a nappy. this is my life now", 7, 5, 0), ('Do not wake them', "I'm whispering by text", 5, 4, 0)]),
        ("{kid} grabbed my finger and now I'd fight a bear for them", [('Same. Bears beware', "team parents", 7, 5, 0), ('Please avoid bears', "fine. but I would", 5, 4, 0)]),
        ("we have a baby. we have NO sleep. we have a baby though", [('Worth it', "worth it. send coffee", 6, 3, 0), ('Your turn tonight', "...it is my turn. ok. ok", 4, 2, 0)]),
    ],
    ('partner', 'casual_dating'): [
        ("thinking about you. that's it. that's the text", [('Thinking about you too', "ok stop I'm blushing at work", 5, 3, 0), ('Bold move', "I'm a bold person. sometimes", 3, 2, 0)]),
        ("saw a dog that looked like you. it's a compliment. it was a very handsome dog", [('Send the dog', "📸 see?? twins", 4, 3, 0), ('I will take it', "you should. top tier dog", 3, 2, 0)]),
        ("friday plans? I found a free outdoor film thing", [('Free? I am in', "a person of culture and budgets. love that", 5, 3, 0), ('I have plans', "oh ok. next time then", -3, 0, 0)]),
        ("my friends want to meet you. no pressure. they've already made a group chat about you", [('I am terrified. Yes', "they'll love you. probably", 5, 2, 0), ('Not yet', "fair. I'll tell them you're mysterious", -2, 0, 0)]),
        ("I made your playlist the soundtrack to my commute. it's 40% bangers 60% why", [('The why is the point', "you're so weird. I like it", 4, 3, 0), ('Only bangers next time', "I'll grade it again friday", 3, 2, 0)]),
        ("are we doing a 'good morning' text thing now? because good morning", [('Good morning ☀️', "ok we're doing it. cute. disgusting", 5, 3, 0), ('Too early for feelings', "noted. good morning anyway", 1, 1, 0)]),
        ("tried to cook the thing you made. it's on fire. metaphorically. also slightly literally", [('Coming over', "bring the fire extinguisher and garlic bread", 5, 3, 0), ('Order pizza', "already did. you're very wise", 3, 2, 0)]),
        ("I told my mum about you and she said 'finally'. so that's where we are", [('Your mum gets it', "she wants to feed you. be warned", 5, 2, 0), ('Finally what', "finally someone nice. her words", 4, 3, 0)]),
    ],
    ('partner', 'casual_together'): [
        ("what do we have for dinner. and please don't say 'food'", [("I'll cook tonight", "you're the best person I've ever met", 5, 2, 0), ('Food', "I'm divorcing you. not really. maybe", -1, 2, 0)]),
        ("can we have a no-phones night. just us, bad tv and snacks", [('Yes please', "phones in the drawer at 8. I'm serious", 6, 4, 0), ('After this one video', "that's what you said yesterday", -2, 0, 0)]),
        ("I looked at our budget and we're actually doing ok?? proud of us", [('Team us', "team us. let's save for a trip", 6, 3, 0), ('Do not jinx it', "too late. jinxed. still proud", 3, 1, 0)]),
        ("you left the wet towel on the bed again. I love you. move it", [('Moving it now', "my hero. a towel hero", 3, 1, 0), ('The towel lives there', "the towel will be evicted", -3, 1, 0)]),
        ("random reminder that I like you. even when you snore", [('I do not snore', "you sound like a motorbike. a cute one", 5, 3, 0), ('Like you more', "impossible. we've been over this", 5, 3, 0)]),
        ("your mum called me to ask if you're eating. are you eating", [('Yes, tell her yes', "she said she doesn't believe either of us", 3, 2, 0), ('Define eating', "I'm bringing you lunch. don't argue", 5, 1, 0)]),
        ("I want to plan something nice for us this month. cheap but nice", [('Picnic at our spot?', "perfect. I'll bring the good blanket", 6, 4, 0), ('Too busy this month', "oh. ok. next month then", -4, -1, 0)]),
        ("we need to talk about the electricity bill. not in a scary way. in a boring way", [("Let's look at it tonight", "romance is reading bills together", 4, 1, 0), ('Sounds scary', "it's boring. I promise. mostly", 1, 0, 0)]),
        ("I'm proud of you. you've been working so hard", [('That means a lot', "I mean it. now rest", 6, 4, 0), ('You too', "we're very proud of each other. gross", 5, 3, 0)]),
        ("do you want to grow old together or just old separately in the same house", [('Together, obviously', "good. I'm buying matching slippers", 6, 3, 0), ('Same house is fine', "romantic. truly", -2, 2, 0)]),
    ],
    ('partner', 'parents'): [
        ("{kid} said a new word today. it was 'no'. they're definitely yours", [("That's my kid", "it's OUR kid. and they said it to me", 5, 3, 0), ('They are definitely yours', "ok they're both of ours. help", 4, 3, 0)]),
        ("school pickup is at 3. who's doing it. not me. please not me", [("I've got it", "I owe you one. or seven", 5, 1, 0), ('Rock paper scissors', "fine. I'll lose on purpose", 3, 2, 0)]),
        ("{kid} wants a party with a bouncy castle. I said 'ask your other parent'. good luck", [('Small party, no castle', "you're the bad cop now. congratulations", 3, 1, 0), ('Castle it is', "our wallet is crying", 4, 2, 0)]),
        ("can we get a babysitter friday. I miss you. the grown-up version of you", [('Booking one now', "date night!! I'm wearing real shoes", 6, 4, 0), ('Too expensive', "ok. couch date then. still counts", 1, 0, 0)]),
        ("{kid} drew our family. you have six arms. accurate honestly", [('I wish I had six arms', "same. we'd finally get dinner done", 4, 3, 0), ('Frame it', "it's already on the fridge", 5, 3, 0)]),
        ("I did the maths on school fees for next year. we should talk. with snacks", [("Tonight, with snacks", "a budget date. how romantic", 5, 1, 0), ('I trust your maths', "that's not how money works, love", 2, 0, 0)]),
    ],
    ('partner', 'payday'): [
        ("payday!! savings first, then dinner? I'll cook", [('Savings first', "look at us being adults", 5, 2, 0), ('Dinner first', "you're a bad influence. a cute one", 2, 2, 0)]),
        ("money's in. let's not do the thing where it's gone by the 20th", [('Budget tonight', "deal. I'll bring the spreadsheet", 4, 1, 0), ('No promises', "...I'm hiding your card", -1, 2, 0)]),
        ("treat for us this payday? one small thing", [('One small thing', "ice cream. the good one", 5, 3, 0), ('Save it', "boring. correct. ok", 2, 0, 0)]),
    ],
    ('partner', 'rough'): [
        ("you seemed off this week. do you want to talk or do you want snacks and silence", [('Talk', "I'm here. take your time", 7, 5, 0), ('Snacks and silence', "on my way. bringing the big blanket", 6, 4, 0)]),
        ("hey. I know things are a lot right now. I'm on your side", [('Thank you. Really', "always. we'll figure it out", 7, 5, 0), ("I'm fine", "ok. I'll be here when you're not fine", 2, 1, 0)]),
    ],
    ('partner', 'broke'): [
        ("rough month money-wise? we can do free stuff for a bit. I like free stuff", [('Free stuff month', "park walks, library dates. I'm thrilled", 5, 3, 0), ('I am embarrassed', "don't be. it's us", 4, 2, 0)]),
        ("I can cover groceries this week. don't argue. you'd do it for me", [('Thank you ❤️', "that's what we do", 5, 3, 0), ('I will pay you back', "you will not. ok fine, with hugs", 3, 2, 0)]),
    ],
    ('partner', 'birthday'): [
        ("happy {age}th birthday to my favourite person 🎂 I planned something. don't ask", [("I'm asking", "you're getting a cake and a surprise. that's all", 7, 5, 0), ('I will not ask', "good. wear shoes you can walk in", 6, 4, 0)]),
        ("{age}! you look great for someone who complains about their back", [('My back is fine', "you groaned getting off the sofa", 5, 4, 0), ('Thanks I think', "happy birthday ❤️ dinner's on me", 6, 4, 0)]),
    ],
    ('partner', 'distant'): [
        ("can we talk tonight? I feel like we're not really talking lately", [("Yes. Let's talk", "thank you. I just miss us", 8, 2, 0), ("I'm busy tonight", "you're always busy lately", -6, -2, 0)]),
        ("it's fine. everything's fine. I'm fine.", [('Is it fine though', "no. it's not. can we fix it", 6, 1, 0), ('Ok good', "...ok.", -6, -2, 0)]),
        ("I made dinner. you didn't come home. it's in the fridge", [('Sorry. I should have called', "you should have. thank you for saying it", 5, 1, 0), ('Work ran late', "it always does now", -5, -2, 0)]),
        ("do you still want this? I need to know", [('Yes. I want us', "then show me. please", 8, 2, 0), ('I don\'t know', "that's an answer too", -10, -4, 0)]),
    ],
}

# Added 219 more lines, added to the lists above.
MORE_LINES = {
    # ------------------------------------------------------------------------------------------ Mom
    ('mom', 'birthday'): [
        ("happy birthday!! I have posted you on my WhatsApp status with 14 flower stickers 🌸🌸", [
            ('Mom the stickers 😭', "they're for blessings. $50 sent too", 6, 5, 50), ('Iconic. Thank you', "my status got 9 views. you're famous", 3, 3, 50)]),
        ("I was in labour with you for 19 hours. anyway happy {age}th 🎂 here's $50", [
            ('Worth every hour ❤️', "debatable. but yes. happy birthday", 6, 5, 50), ('Is this a guilt trip', "it's a birthday card with facts", 2, 2, 50)]),
        ("happy birthday! I asked the church to pray for you. I may have mentioned your finances", [
            ('Thank you mom ❤️', "pastor says you're in his top 10. $50 sent", 6, 5, 50), ('You told the CHURCH?', "they love you. $50 sent, don't be dramatic", 2, 1, 50)]),
        ("HAPPY {age}!! I sent a voice note. it's 6 minutes of me looking for the button. listen anyway", [
            ('Listened to all 6 mins ❤️', "the last 4 seconds are the important part. love you", 6, 5, 50), ('Listened at 2x speed', "I am not a chipmunk. happy birthday. $50 sent", 2, 2, 50)]),
        ("happy birthday 🎉 at {age} I had a mortgage AND you. just saying. no pressure. some pressure", [
            ('Love you, no comment', "love you too. here's $50 toward one of those", 6, 5, 50), ('Bread was cheaper then', "ok fine. that's true. happy birthday", 2, 1, 50)]),
        ("the cake shop asked what to write on your cake. I said 'finally {age}, call your mother'", [
            ('Calling right now 🎂', "the cake worked!! $50 in your account", 6, 5, 50), ('Please tell me you did not', "it's in blue icing. eat it. $50 sent", 3, 3, 50)]),
    ],
    ('mom', 'missed'): [
        ("why is a man from a bank calling ME about {what}. he was very polite. I hated it", [
            ('Sorting it today', "good. he called me 'madam'. I felt old", -1, -1, 0), ('...can you lend me $150?', "fine. but I'm telling this story at every wedding", -4, 0, 150)]),
        ("I don't want to say I told you so about {what}. so I'll sing it. 🎵 I told you sooo 🎵", [
            ('Beautiful voice', "thank you. now pay it", 1, 1, 0), ('Point taken', "my work is done. call me", 1, 0, 0)]),
        ("your father says 'let them learn'. I say 'let them eat'. what happened with {what}", [
            ('Just a bad month', "bad months end. call me tonight", 2, 0, 0), ('Can you cover $150?', "don't tell your father. or your siblings. or anyone", -4, 0, 150)]),
        ("I prayed about {what}. God said you need a spreadsheet", [
            ('God is right', "He usually is. I'll help you make one", 3, 1, 0), ('God said that?', "in so many words. I'm paraphrasing", 0, 1, 0)]),
        ("I'm not panicking about {what}. I've just cleaned the whole house twice. for normal reasons", [
            ('Mom, I have a plan', "tell me the plan slowly", 2, 1, 0), ('Clean it a third time', "I am. it's not working", -2, -1, 0)]),
        ("so I heard about {what}. no I won't say from who. (your sibling)", [
            ('Snitch', "they love you. they were worried", 0, 0, 0), ('Paying it this week', "good. I'll tell the snitch", 2, 1, 0)]),
        ("when I was your age I kept money in a sock. maybe a sock would help with {what}", [
            ('Sock savings, starting now', "a clean sock. please", 2, 1, 0), ('Can I borrow the sock?', "it has $150 in it. it's yours. this once", -4, 0, 150)]),
        ("darling. {what}. we need to talk. bring a pen", [
            ('Pen ready', "that's my sensible child", 3, 0, 0), ('I do not own a pen', "this explains so much", -2, 1, 0)]),
    ],
    ('mom', 'payday'): [
        ("payday!! send me a photo of your savings. not your shopping. your SAVINGS", [('Photo of savings sent', "I'm showing everyone at church", 3, 1, 0), ('Here is my new shoe', "the shoe is very nice and I am very disappointed", -2, 2, 0)]),
        ("I heard it's payday. your rent heard too. say hi to your rent first", [('Rent paid first', "my landlord-proof child", 3, 0, 0), ('Rent can wait a day', "rent cannot wait. rent never waits", -2, 0, 0)]),
        ("payday reminder: the money that 'disappears' is called food delivery", [('I deleted the app', "I'm so proud I'm speechless", 4, 0, 0), ('It is self care', "self care is cooking rice", -1, 2, 0)]),
        ("congratulations on payday. don't send money to anyone who says they're a prince", [('Not even one prince?', "NOT EVEN ONE", 2, 2, 0), ('Only you, mom', "good answer. but I'm fine. save it", 4, 1, 0)]),
        ("payday!! I'm not asking for anything. but the water tank is making a noise", [('Sending something small', "you didn't have to. the tank thanks you", 5, 1, -20), ('Ask dad to look at it', "your father 'looked at it'. now it makes two noises", 1, 2, 0)]),
        ("in my day we got paid in an envelope and we FELT the money. you lot tap phones. tap carefully", [('Tapping very carefully', "good. one tap at a time", 3, 1, 0), ('Tap tap tap', "I heard that. I heard every tap", -1, 2, 0)]),
        ("happy payday! remember, you are not rich. you are briefly less broke", [('Brutal. Accurate.', "I love you. budget", 3, 2, 0), ('Let me have this', "one day. you get one day", 1, 2, 0)]),
        ("payday. put 10% away. if 10% is too much, 5%. if 5% is too much we need to talk", [('Doing 10%', "who raised such a genius. me", 4, 1, 0), ('We need to talk', "I'm free at 7. bring bank statements", 1, 0, 0)]),
        ("are you paid? your cousin just called me asking for a 'small loan'. you are NOT paid", [('I am very much not paid', "perfect. I taught you well", 3, 2, 0), ('How small is small', "it's never small. never", 1, 1, 0)]),
        ("money came in? thank God, then your boss, then call your mother. in that order", [('Calling you third', "correct order. I'm waiting", 4, 2, 0), ('Why is boss second', "he signs your payslip. I signed your birth certificate", 2, 2, 0)]),
    ],
    ('mom', 'casual'): [
        ("good morning 🌅🌺🙏 (I sent that picture to the whole family. you're the only one who didn't reply)", [('Good morning mom 🌺', "THANK you. your uncle sent a thumbs up. lazy", 4, 2, 0), ('Seen it', "'seen it' is not a reply, it's a confession", -1, 1, 0)]),
        ("forward this to 10 people or you'll have bad luck. I'm only sending it because I love you", [('Mom that is a chain message', "I don't make the rules. forward it", 2, 2, 0), ('Forwarded to 10 people', "good. your luck is safe. so is mine", 3, 2, 0)]),
        ("who is that person in your status photo. I zoomed in. I zoomed in a LOT", [('A friend, mom', "a friend with very nice teeth", 2, 2, 0), ('Stop zooming', "I'll stop when you introduce us", 1, 2, 0)]),
        ("have you eaten? and don't say 'I ate yesterday'", [('I had a real meal', "describe it. in detail", 3, 1, 0), ('I ate yesterday', "I'm sending food by bus", 1, 2, 0)]),
        ("I've joined marketplace. I bought a chair I don't need from a man called Kevin. he was lovely", [('Mom, no more chairs', "there's a second chair coming", 2, 3, 0), ('Kevin sounds trustworthy', "he gave me a discount for my smile", 3, 3, 0)]),
        ("your aunt has started a business selling 'healing water'. if she calls, you're busy", [('Thanks for the warning', "she called me 'a customer'. her own sister", 3, 3, 0), ('How much is the water', "do NOT encourage her", 1, 2, 0)]),
        ("I've learnt how to send voice notes. you will now be getting voice notes", [('I love your voice notes', "then you'll love the 12 coming now", 4, 2, 0), ('Please, text is fine', "too late. I've discovered my voice", 1, 2, 0)]),
        ("my phone says 'storage full'. I deleted your father to make space. kidding. I deleted his photos", [('Brutal 😂', "he's in the cloud now. like an angel", 3, 4, 0), ('Delete the 900 sunsets', "never. every sunset is different", 2, 3, 0)]),
        ("did you lock your door. I had a feeling. lock it again", [('Locked twice', "good. now check the gas", 2, 0, 0), ('You live 300km away', "and yet I KNOW", 1, 2, 0)]),
        ("the news says young people buy avocados instead of houses. stop eating avocado", [('Avocado ban accepted', "proud. you'll have a house by Tuesday", 2, 2, 0), ('Avocados are $1 mom', "and a house is many avocados. think", 1, 2, 0)]),
        ("your father bought a smart watch. it tells him to stand up. he argues with it", [('Who is winning', "the watch. by a lot", 3, 4, 0), ('Let him live', "he asked it for a loan", 2, 3, 0)]),
        ("I googled your name. someone with your name won a marathon in Canada. please exercise", [('That is not me', "clearly. you get tired on stairs", 2, 3, 0), ('I will run tomorrow', "I'll believe it when I see photos", 3, 1, 0)]),
        ("I'm coming to visit next weekend. don't clean. (clean)", [('Cleaning now', "good. I'll still find something", 4, -1, 0), ('Already spotless', "I'm bringing gloves to check", 2, 0, 0)]),
        ("why does your phone go straight to voicemail. are you in a tunnel. for 3 days", [('Phone died, sorry!', "charge it. buy two chargers", 3, 1, 0), ('Yes, a long tunnel', "a funny child. call me", 1, 2, 0)]),
        ("everyone at your cousin's wedding asked when you're getting married. I said 'career'. focus harder", [('Focusing harder', "good. I need a better answer by Christmas", 2, 1, 0), ('Tell them I am a nun', "your aunt believed it. she's praying for you", 3, 4, 0)]),
        ("is it normal that my phone talks to me. it just said 'how can I help'", [('You pressed the button', "I pressed nothing. it's haunted", 3, 3, 0), ('Ask it the weather', "it said 22 degrees. I'm wearing a coat anyway", 3, 3, 0)]),
        ("I've put some food in a container for you. the container comes back. this is a legal agreement", [('I return containers', "you have 7 of mine. I've counted", 3, 2, 0), ('What container', "the blue one. it's family. bring it home", 1, 1, 0)]),
        ("take your vitamins. I bought you some. they're the size of a remote control", [('Choking on one now', "chew. no don't chew. swallow bravely", 3, 2, 0), ('Thank you, really', "you're welcome. take two", 4, 1, 0)]),
        ("the power went off and I called you before I called the electricity people", [('I am honoured', "you're my emergency contact for everything. sorry", 4, 2, 0), ('Call them first next time', "I tried. they don't say 'hi mum'", 2, 2, 0)]),
        ("you sound tired. how do I know? a mother knows. also you used no exclamation marks", [('Tired but ok!!!', "too many. now I'm worried", 2, 1, 0), ('Very tired honestly', "sleep early. no phone. I'm watching", 4, 3, 0)]),
        ("your grandmother asked if you're still 'doing computers'. I said yes. are you", [('Basically, yes', "great. she says come fix her TV", 2, 2, 0), ('Tell her I am a doctor', "she's already told the whole village", 2, 3, 0)]),
        ("I've found someone nice for you. very respectful. owns cows. just one coffee", [('I can find my own', "can you though. evidence suggests not", 1, 2, 0), ('How many cows', "eleven. and a tractor. think about it", 3, 3, 0)]),
        ("I had you on speakerphone at the market last time. everyone liked you. the tomato lady says hi", [('Hi tomato lady', "she gives me discounts now because of you", 4, 3, 0), ('Mom, why speaker', "I don't know which button is which, darling", 2, 2, 0)]),
        ("I ate the cake you said was 'for sharing'. I shared it with myself", [('Respect', "it was lovely. I'm a little sick", 3, 3, 0), ('That was for my friend', "your friend can buy a cake. I'm your mother", 1, 2, 0)]),
        ("your dad and I are learning TikTok dances. he pulled a muscle. we're trending in the house", [('Send the video', "never. it's evidence", 3, 4, 0), ('Stretch first, dad', "he says he's an athlete. he's lying on the floor", 3, 3, 0)]),
    ],

    # --------------------------------------------------------------------------------------- Jordan
    ('bestie', 'birthday'): [
        ("HBD!! I couldn't afford a gift so I got you a gift idea: a gift", [('Thoughtful. Cheap. Iconic', "it's the thought that costs nothing", 4, 3, 0), ('I wanted the gift', "next year. maybe. no", 2, 2, 0)]),
        ("happy {age}th. we're officially too old to go out past 11 and too young to admit it", [('Pyjamas at 10?', "pyjamas at 9. we're elegant", 4, 3, 0), ('Speak for yourself', "you yawned at 8:40 last friday", 3, 3, 0)]),
        ("happy birthday to the only person who knows ALL my passwords. this is a threat. love you", [('Your secrets are safe', "and yours are safe with me. mostly", 5, 3, 0), ('Changing them all now', "I'll guess them in a minute", 3, 2, 0)]),
        ("{age}! I made you a birthday playlist. it's mostly songs we cried to in 2019", [('Already crying', "mission accomplished", 4, 4, 0), ('Add one banger please', "one banger. among the tears", 3, 3, 0)]),
        ("happy birthday!! I set a reminder 3 days ago and still nearly forgot. that's love", [('So much love', "the most. the absolute most", 4, 3, 0), ('NEARLY forgot?!', "nearly. the key word is nearly", 2, 2, 0)]),
        ("birthday dinner is on me. by 'on me' I mean I'll split it 50/50 very enthusiastically", [('Enthusiastic splitting, yes', "the best kind. booking a table", 4, 3, 0), ("Then it's on me", "a {age} year old buying me dinner. growth", 3, 2, 0)]),
    ],
    ('bestie', 'rough'): [
        ("I made you a playlist called 'it's not that deep'. listen. then call me", [('Listening now', "track 4 is just me saying 'you got this'", 5, 6, 0), ('It IS that deep', "ok. then I'm coming over", 5, 4, 0)]),
        ("you've been 'busy' for 2 weeks. busy is a lie. come for tea", [('Okay, tea', "kettle's on. the good biscuits are out", 5, 6, 0), ('I really am busy', "fine. tea next week. I'll be checking", 0, -1, 0)]),
        ("on a scale from 'fine' to 'eating cereal in the dark', where are we", [('Cereal in the dark', "turn a light on. I'm coming with real food", 5, 5, 0), ('Fine-ish', "fine-ish is a cry for help in my language", 2, 2, 0)]),
        ("I'm not saying you need a nap. I'm saying I'm bringing you a blanket and leaving", [('Nap accepted', "blanket service. 5 stars please", 4, 6, 0), ('I do not need a nap', "you typed that at 4pm with three typos", 1, 2, 0)]),
        ("whatever happened this week: I'm on your side. even if you were wrong. ESPECIALLY then", [('I might have been wrong', "still on your side. tell me everything", 5, 5, 0), ('I was right', "I knew it. fight me, everyone", 4, 4, 0)]),
        ("go outside for 5 minutes. look at a tree. report back", [('The tree is nice', "trees are always nice. that's their whole job", 3, 5, 0), ('No trees here', "look at a pigeon then. same energy", 2, 3, 0)]),
        ("you're doing better than you think. I've seen you parallel park. you can do anything", [('That was one time', "and it was beautiful. you're capable", 5, 5, 0), ('Needed that', "anytime. I'm a therapist with snacks", 5, 5, 0)]),
        ("drop everything. we're going for a walk. you can complain the whole way", [('Complaining walk, yes', "my favourite kind. bring water", 5, 6, 0), ('Too tired to walk', "then I'll bring the walk to you. it's soup", 3, 4, 0)]),
        ("if anyone upset you this week I need names. I won't do anything. I'll just stare at them", [('Thanks for staring', "I'm a very intense starer. you know this", 4, 4, 0), ('It was me, I upset me', "then I'm staring at you. with love", 5, 4, 0)]),
        ("reply with one emoji for how you feel. no words needed", [('🫠', "melting. understood. soup incoming", 5, 5, 0), ('🙂', "that's the scariest emoji there is. calling", 2, 2, 0)]),
    ],
    ('bestie', 'broke'): [
        ("my banking app sent me a notification that just said 'oh'. how's yours", [("Mine said 'why'", "we're in this together. noodles tonight?", 3, 3, 0), ('Mine is thriving', "lies. I can hear it sobbing", 1, 0, 0)]),
        ("I've done the maths. if we skip brunch for a year we can afford one brunch", [('Worth it', "the most expensive eggs of our lives", 3, 3, 0), ("Let's cook brunch", "chef era. I'm bringing eggs", 4, 3, 0)]),
        ("are you broke-broke or 'I can still afford coffee' broke", [('Broke-broke', "ok. coffee at mine. free. with sympathy", 4, 4, 0), ('Coffee broke', "fake broke. I'm not feeding you", 1, 1, 0)]),
        ("new rule: if either of us says 'treat yourself' the other one hides their card", [('Deal. Hiding it now', "under the sofa? I'll find it", 3, 3, 0), ('But I deserve it', "you deserve rent paid", 1, 1, 0)]),
        ("I walked past a shop and thought of you. then I remembered you can't afford shops", [('Painfully true', "window shopping saturday. windows are free", 3, 3, 0), ('Rude but correct', "I say it because I love you. and I've seen your statement", 2, 2, 0)]),
        ("we should start a side hustle. selling what though. our opinions?", [('Opinions, $5 each', "first one free: stop buying candles", 3, 3, 0), ('Nobody wants those', "true. ok I'll keep mine free", 2, 2, 0)]),
        ("your 'small purchases' add up. I added them up. I'm worried", [('How bad', "you could have bought a goat", 1, 0, 0), ('Do not add them up', "too late. it's a slideshow now", 1, 1, 0)]),
        ("broke friends club meets tonight. agenda: free samples at the supermarket", [('I will bring a bag', "a professional. respect", 4, 4, 0), ('That is embarrassing', "says the person who can't afford the cheese", 1, 1, 0)]),
        ("I'm lending you my streaming password as emotional support", [('This is true friendship', "don't watch ahead on my show. I'll know", 4, 4, 0), ('I already have three', "you're broke because of the streaming", 1, 1, 0)]),
        ("payday is in 9 days. we just have to survive on vibes and toast", [('Toast tonight', "with butter. we're not animals", 4, 3, 0), ('I have no bread', "I'll bring bread. you bring vibes", 3, 3, 0)]),
    ],
    ('bestie', 'social'): [
        ("how did the bill come to $340. who ordered the 'fancy water'. it was you. it was me", [('It was both of us', "we're very hydrated though", 3, 2, 0), ('Never again fancy water', "it tasted like regular water but expensive", 2, 1, 0)]),
        ("you told the DJ it was your birthday. it was not your birthday. we got free cake though", [('Cake is cake', "the lie fed six people", 4, 4, 0), ('I feel so guilty', "it's in the past. with the cake", 2, 2, 0)]),
        ("I found a photo from last night of you explaining crypto to a bouncer", [('He was interested', "he invested $20. we owe him $20", 3, 3, 0), ('Delete it now', "it's my lockscreen. sorry", 2, 2, 0)]),
        ("last night you said 'one drink' four times. I counted. it was six drinks", [('Maths was hard last night', "maths is always hard for you", 2, 2, 0), ('I meant one at a time', "technically correct. infuriating", 3, 3, 0)]),
        ("someone added us to a group chat called 'NEVER AGAIN 2.0'. there was a 1.0", [('Leave the group', "can't. you're the admin", 2, 3, 0), ('Bring on 3.0', "I'm terrified and I'm in", 4, 3, 0)]),
        ("my taxi driver last night now knows my whole family history. and yours", [('Did he give 5 stars?', "he gave us a discount. and life advice", 3, 3, 0), ('Same driver as mine?', "we share a therapist and he drives a Prius", 3, 4, 0)]),
        ("why is there a receipt for '1x hat' in my pocket. do you own a hat now", [('I own a hat now', "you look great in it apparently. there are photos", 3, 3, 0), ("Let's split the hat", "half a hat is $9", 3, 1, -9)]),
        ("you hugged the security guard goodbye and said 'see you next week'. he looked so happy", [('We are friends now', "he waved at me this morning. we're regulars", 4, 4, 0), ('Oh no', "it was wholesome. relax", 2, 2, 0)]),
    ],
    ('bestie', 'casual'): [
        ("my landlord said 'we need to talk' so I packed my bags and wrote a will", [('What did he want', "to say happy new year. I'm unpacking", 3, 3, 0), ('Can I have your shoes', "you can have the left one", 3, 3, 0)]),
        ("I replied 'love you too' to my boss. he said 'thanks'. I'm moving to the mountains", [('He said THANKS?!', "he THANKED me. what does that mean", 4, 4, 0), ('I will visit you', "bring warm socks and a new identity", 3, 3, 0)]),
        ("do you think fish know they're wet", [('Deep. Go to bed', "can't. fish", 2, 2, 0), ('They suffer in silence', "you get me", 4, 3, 0)]),
        ("my screen time was 9 hours a day this week. it said 'down 2%'. we're healing", [('Small wins', "healing at 2% a week. done by 2030", 3, 3, 0), ('Mine was 11 hours', "we need a camping trip with no signal", 3, 2, 0)]),
        ("someone at work microwaved fish. there's a meeting about it. I've never been happier", [('Take notes', "taking minutes. very detailed. thriving", 4, 4, 0), ('Was it you', "...the meeting is at 3. pray for me", 3, 3, 0)]),
        ("I've started saying 'per my last email' out loud in real life", [('Unhinged. Iconic.', "I said it to my mum. she hung up", 3, 4, 0), ('Seek help', "per my last text: no", 2, 3, 0)]),
        ("is it weird to be scared of my washing machine. it walks during the spin cycle", [('It is plotting', "it moved a metre today. I'm hiding", 3, 3, 0), ('Level it', "level it HOW. with what tools", 2, 2, 0)]),
        ("my weekend plans: lie on the floor. maybe sit up. we'll see", [('Join you on the floor', "two floors, one dream", 4, 4, 0), ('Do something fun', "the floor IS fun. you've never tried it", 2, 3, 0)]),
        ("I'm doing a 30 day fitness challenge. day 1. again. for the 4th time", [('Day 1 is the best day', "honestly the energy is unmatched", 3, 3, 0), ("I'll do it with you", "oh no. now I have to do day 2", 4, 3, 0)]),
        ("I just paid $6 for a coffee and I'm going to pretend that's normal", [('Very normal', "thank you for lying to me", 3, 2, 0), ('That is lunch money', "it was lunch. emotionally", 2, 2, 0)]),
        ("my uncle sent me a 'business opportunity'. it's a pyramid. like the actual shape, in the pdf", [('Run', "running. he's already following me on linkedin", 3, 4, 0), ("What's at the top", "him. and a clip art lamborghini", 3, 4, 0)]),
        ("google maps told me to 'turn around when possible'. it's been a rough year", [('Even maps knows', "the maps were right. again", 3, 3, 0), ('Turn around then', "life has no u-turns. the supermarket does", 2, 2, 0)]),
        ("I bought a plant, named it, it died. bought another. same name", [('Respect the legacy', "Gerald II will live. maybe", 3, 3, 0), ('Stop naming them', "naming them is the only part I'm good at", 2, 2, 0)]),
        ("I ran for a bus, missed it, and the driver WAVED at me. waved", [('Unforgivable', "I'm writing to the council", 3, 3, 0), ('Good cardio though', "the cardio was humiliation", 3, 3, 0)]),
        ("we need a holiday. I've priced it. we can afford a weekend in my cousin's spare room", [('Book it', "he says no visitors on tuesdays. weird", 4, 4, 0), ('Save for a real one', "a sensible friend. annoying. ok", 3, 2, 0)]),
        ("I accidentally liked my crush's photo from 2017. I'm deleting my account and my face", [('Unlike it NOW', "they already got the notification. it's over", 3, 3, 0), ('Own it. Like more', "chaos. I love it. doing it", 3, 4, 0)]),
        ("did you know you're supposed to wash your pillow. like, the actual pillow", [('Since when', "since always apparently. we're animals", 3, 3, 0), ('I wash mine', "liar. don't lie on a thursday", 2, 2, 0)]),
        ("I just used 'whom' correctly in a text and nobody noticed. telling you so someone knows", [('So proud of you', "finally, recognition", 4, 3, 0), ('Whom cares', "you used it wrong on purpose and I'm hurt", 3, 4, 0)]),
        ("I'm making a vision board. so far it has a dog and a dishwasher", [('Dream big', "a dog AND a dishwasher. the dream", 4, 3, 0), ('Add a house', "can't afford the glue for that", 3, 3, 0)]),
        ("my neighbour's wifi is called 'StopStealingMyWifi'. I'm connected right now", [('Change your ways', "I've changed nothing. great signal", 3, 3, 0), ('What is the password', "it was 'password'. they knew", 3, 4, 0)]),
    ],

    # ------------------------------------------------------------------------------------------ Sam
    ('roommate', 'casual'): [
        ("I put a sign on the fridge: 'if you take it, replace it'. someone took the sign", [('It was me. Sorry', "you took the SIGN?? respect", 3, 2, 0), ('The flat is cursed', "it's in your room. I can see it", -2, 1, 0)]),
        ("I found a cockroach. I named it Ronald. I'm not killing Ronald. you do it", [('Ronald must go', "a brave soldier. he went under the cooker", 4, -1, 0), ('Ronald stays', "he brought friends. this is your fault", -2, -1, 0)]),
        ("why is there a single shoe in the freezer", [('Long story', "I have time and ice cream", 3, 3, 0), ('That is not mine', "it's my size. I'm scared", 2, 1, 0)]),
        ("the landlord texted 'we need to talk about the walls'. what did we do to the walls", [('The poster tape', "the walls lost paint. we'll lose the deposit", -1, -2, 0), ('I will handle him', "my hero. take biscuits. he likes biscuits", 4, 0, 0)]),
        ("I've started a compost bin. it's under the sink. it's alive", [('Get it outside', "it doesn't want to go. it's grown attached", 2, 1, 0), ('Proud of you, eco hero', "thank you. please don't open it", 3, 2, 0)]),
        ("I used your toothbrush. once. it was dark. I'm sorry and also disgusted", [('Buy me a new one', "bought two. you're welcome", 2, -1, 0), ('Throw yours away too', "now we're both toothbrushless. bonding", 1, 1, 0)]),
        ("the electricity bill is 3x normal. someone's been running a heater in their room", [('It was me. Splitting it', "honesty. I forgive the heater", 4, 0, -15), ('Must be the fridge', "the fridge doesn't own a heated blanket", -3, 0, 0)]),
        ("we have mice. one of them looked at me with zero respect", [('Calling pest control', "thank you. the leader is called Kevin", 4, 0, -10), ('Get a cat', "the landlord said no pets. the mice said yes", 1, 1, 0)]),
        ("I'm having a few people over. a few. like 25. tops", [('25 is not a few', "then it's a gathering. a respectful one", 1, -2, 0), ('Invite me then', "obviously. you're bringing chairs", 4, -2, 0)]),
        ("I've decided to wake up at 5am from now on. you'll hear me. you'll hear me living", [('Please live quietly', "the blender will be quiet. ish", 1, -1, 0), ('Good luck with that', "day 1 went great. day 2 I slept til noon", 3, 2, 0)]),
        ("someone's been eating my yoghurt and leaving the spoon in the fridge like a signature", [('I am the spoon bandit', "confession accepted. buy yoghurt", 3, 0, -5), ('The ghost again', "the ghost has a favourite flavour now", -2, 1, 0)]),
        ("the sink is making a noise like a ship going down. do we call someone or just leave", [('Calling a plumber', "the hero this flat needed", 4, 0, -20), ('Pour hot water in it', "ok it's louder now. why is it louder", 0, -1, 0)]),
        ("a video said plants grow faster if you talk to them. I've been talking. they look worried", [('Speak nicer to them', "I told them I loved them. one fell over", 3, 3, 0), ('What are you saying', "mostly 'grow, cowards'", 2, 3, 0)]),
        ("my mum is calling the flat landline. we don't have a landline. how", [('Just answer it', "she wants to know if you're eating", 3, 3, 0), ('Unplug everything', "unplugged. she's calling the neighbour now", 2, 3, 0)]),
        ("the toilet roll is on 'under' instead of 'over'. we need to talk about the toilet roll", [('Over, obviously', "finally, a civilised person", 4, 2, 0), ('Under is correct', "I'm packing my bags", -2, 2, 0)]),
        ("the flat smells like burnt toast and I haven't made toast. am I having a stroke", [('That is my candle', "your candle is called 'toasted marshmallow'? why", 2, 2, 0), ('Check the toaster', "it's unplugged. the flat is just like this now", 1, 2, 0)]),
        ("I accidentally ordered 40 rolls of toilet paper. good news: we're set until 2028", [("I'll pay for half", "a fair and soft deal", 4, 1, -10), ('Store it in your room', "my room is a toilet paper fort now", 1, 2, 0)]),
        ("there's a bird in the flat. it came through the window. it's on your bed. it's comfortable", [('Opening the window', "it's leaving. it's not leaving. it's leaving", 3, 1, 0), ('Charge it rent', "it paid in feathers", 2, 3, 0)]),
        ("I need you to pretend we're a couple for 10 minutes. my ex is downstairs", [('Coming, darling', "Oscar-worthy. you held my hand like a stranger", 4, 2, 0), ('Absolutely not', "fine. I'll hide in the bathroom like a normal person", -2, 1, 0)]),
        ("guess who fixed the wobbly table. not me. I put a book under it", [('Which book', "your favourite. it's level now", 2, 2, 0), ('Engineering genius', "I also fixed the chair. with tape", 3, 2, 0)]),
        ("I've been learning to cook from 15-second videos. the videos lied", [('What did you make', "something brown. it was meant to be pink", 3, 3, 0), ('Order in, my treat', "you're a legend. I love you", 5, 2, -12)]),
        ("the smoke alarm has been chirping for 3 days and I've become one with it", [('Changing the battery', "the silence is deafening. thank you", 4, 2, 0), ('It is a pet now', "I've named it Chirpy. it's fine", 1, -2, 0)]),
        ("someone broke the shower head. not saying who. it was me. I was hanging from it", [('Why were you hanging', "pull ups. it looked strong", 3, 3, 0), ('You are buying a new one', "fair. ordered. it's purple", 2, 1, 0)]),
        ("I found $5 in the sofa. finders keepers. but it's technically your sofa", [('Keep it, finders keepers', "a generous king. buying chips", 4, 2, 0), ('Split it', "deal. you get the coins", 2, 1, 2)]),
        ("I'm on a cleaning spree. if you see your stuff in a box, that's love", [('Thank you!!', "you're welcome. found 3 of your socks", 4, 2, 0), ('Where is my stuff', "in the box labelled 'yours?'", 1, 0, 0)]),
        ("the downstairs neighbour left a note: 'please walk softer'. I've been tiptoeing for 2 days", [('Join the tiptoe club', "we're ballerinas now", 3, 2, 0), ('We walk normally', "you walk like a horse in boots", 1, 2, 0)]),
        ("my mum is visiting this weekend. please hide the 14 empty bottles of whatever that was", [('Hiding them now', "a legend. and a liar", 5, -1, 0), ('Those are yours', "that's... fair. hide them anyway", 1, 1, 0)]),
        ("I've been gaming for 11 hours. what day is it. what year", [('It is Saturday', "the sun went up and down twice. I trust you", 3, 2, 0), ('It is 2031', "I knew it. I missed so much", 3, 3, 0)]),
        ("can I borrow your iron. I need to look like I have my life together for one hour", [('Take it', "you saved my interview", 4, 1, 0), ('Return my shirt first', "the shirt? it lives in my room now", 2, 1, 0)]),
        ("I joined the building's group chat by accident. they're arguing about parking. it's war", [('Mute it', "can't. I'm the admin now somehow", 3, 3, 0), ('Who is winning', "flat 4B. she has a spreadsheet", 3, 4, 0)]),
        ("the oven light has been on for 2 days. I'm scared to open it. something's in there", [("Open it, I'm with you", "it was a pizza from tuesday. RIP", 3, 2, 0), ('Leave it on', "it's warm. I think it's growing", 0, 1, 0)]),
        ("I bought a guitar. I can play one chord. you'll hear it often", [('Learn a second chord', "no promises. but one is a lot", 2, 1, 0), ('One chord, many songs', "exactly. ALL songs are this chord now", 3, 2, 0)]),
        ("did you leave the gas on. no? good. I just wanted to scare you", [('Why would you do that', "you needed adrenaline. you're welcome", -2, 1, 0), ('I am checking anyway', "wise. paranoid. both", 2, 0, 0)]),
    ],

    # ---------------------------------------------------------------------------------------- Riley
    ('ex', 'casual'): [
        ("I'm in therapy now. you came up. a lot. like, every session", [('Hope it helps', "it does. she's on your side sometimes. weird", 5, -2, 0), ('Tell her I said hi', "she says you have 'a pattern'", -3, 2, 0)]),
        ("saw your new haircut on your story. it's nice. I hate it", [('Thank you, I think', "you're welcome. I'm unfollowing", 2, 1, 0), ('Stop watching my stories', "I'm not watching. I'm studying", -3, 3, 0)]),
        ("your mum still likes my posts. I'm keeping her in the breakup", [('Fine, keep her', "she's sending me recipes now", 3, 2, 0), ('She likes everyone', "no. she likes ME", -2, 3, 0)]),
        ("random question: did you ever pay back the $20 for those movie tickets", [('Sending $20 now', "wait really? ok we're even. emotionally too", 4, 2, -20), ('That was a gift', "it was a LOAN. I have the receipt", -3, 2, 0)]),
        ("I'm at our restaurant. I mean the restaurant. it's not ours anymore. I'm not crying", [('Order the garlic bread', "I did. two. one for the memories", 5, -3, 0), ('Enjoy your meal', "thanks. table for one. it's fine", -2, 0, 0)]),
        ("my new partner does the thing you did with the socks. I'm in hell", [('Ha. Enjoy', "you two would get along. terrifying", -2, 3, 0), ('Sorry about that', "...you never apologised for the socks before", 4, -1, 0)]),
        ("what was our old wifi password. it was something embarrassing. I need it for an account", [('BabyBoo4Ever', "...please never say that again", 2, 2, 0), ('Reset your password', "fine. no need to be rude about it", -2, 1, 0)]),
        ("I'm cleaning my flat and found your toothbrush. what do I do with it. it's a symbol", [('Throw it away', "throwing it away. slowly. dramatically", -1, 2, 0), ('Keep it for guests', "that's disgusting. I'm keeping it", 3, -2, 0)]),
        ("my friends say I need closure. what's closure. can I buy it", [('Closure is $49.99', "fair price. I'll take two", 3, 2, 0), ("You don't need closure", "...that's annoyingly wise", 4, 0, 0)]),
        ("I saw your car at the supermarket and hid behind the bananas for 10 minutes", [('I saw you', "I KNEW you saw me. I'm moving", 3, 1, 0), ('The bananas say hi', "they hid me well. good bananas", 3, 3, 0)]),
        ("did you keep the playlist we made. asking because I just added a song", [('What song', "'we are never ever getting back together'. no reason", -3, 3, 0), ('Deleting it', "ok. it's still on my phone. forever", -2, 2, 0)]),
        ("I need a job reference and you're the only person who's seen me be responsible", [('Writing you one', "omg thank you. don't mention the fish tank", 6, -1, 0), ('Ask your mum', "my mum says I'm 'unreliable'. she's harsh", -3, 2, 0)]),
        ("not that you asked, but I got promoted. I'm a manager now. I manage people. like you", [('Congrats, really', "thanks... you're being nice again. stop", 5, -1, 0), ('God help them', "they love me actually. they fear me", -3, 3, 0)]),
        ("are you going to the wedding? I need to know what to wear. not to look good. just because", [('Wear the blue thing', "you remember the blue thing. ok", 4, -3, 0), ('Wear anything. Not going', "great. me neither. I'm going", -2, 2, 0)]),
        ("my cat misses you. he sits by the door. he's never done that for me", [('Give him a treat', "he only wants YOUR treats. traitor", 4, -2, 0), ('Cats do that for food', "you're probably right. let me have this", 1, 1, 0)]),
        ("I'm watching that show you recommended. it's great. I hate that you were right", [('I am always right', "you were right twice. in 3 years", -1, 3, 0), ('Season 2 is better', "don't talk to me about season 2. I'm on 1", 4, -1, 0)]),
        ("I'm not jealous. just curious. who was that you were with at the market", [('My cousin', "ok. great. great cousin", 3, 1, 0), ('None of your business', "you're right. it's not. (who)", -4, 2, 0)]),
        ("I still have your spare key. I could post it. or throw it into the ocean. your call", [('Post it please', "fine. it's coming with a note", 2, 1, 0), ('Throw it in the ocean', "the fish have keys now. iconic", 2, 3, 0)]),
        ("I'm writing a song about someone who never replaced the toilet roll. it's you", [('Send me the song', "it's 4 verses. all about the roll", 4, -1, 0), ('Write about someone else', "it's not personal. it's art. it's personal", -3, 2, 0)]),
        ("I saw a couple arguing in IKEA and laughed so hard because it was us", [('That wardrobe never shut', "we built it upside down. I still have it", 5, -3, 0), ('We were terrible', "the worst. it's comforting somehow", 3, 0, 0)]),
        ("I have a date tonight. I'm telling you so you can feel something", [('I feel happy for you', "oh. I wanted jealousy. ok", 4, -1, 0), ('Have fun', "you're not supposed to say that", -2, 2, 0)]),
        ("hey. sorry for how I acted when we broke up. that's all. no reply needed", [('Thank you for saying that', "...ok. this feels weird and good", 7, -2, 0), ('Water under the bridge', "a big bridge. but ok", 4, 1, 0)]),
        ("I deleted all our photos. then went to 'recently deleted' and restored them. I'm normal", [('Very normal', "thank you. I needed to hear it", 3, -2, 0), ('Delete them again', "you can't tell me what to do. but ok", -2, 3, 0)]),
        ("I'm buying a house. well. I'm looking at houses online at 2am. same thing", [('Same thing', "thank you for supporting my delusion", 3, 1, 0), ('Go to sleep', "the houses don't sleep. neither do I", 2, 1, 0)]),
        ("your friend just matched with me on a dating app. I panicked and sent 'hi'", [('Unmatch, please', "unmatched. we will never speak of it", 2, 2, 0), ('Go for it, honestly', "what? no. why are you being mature", 3, -2, 0)]),
        ("are you still mad about the thing I did at your sister's party", [('Which thing', "...there were several. good point", -2, 2, 0), ('I forgot about it', "you're a better person than me. annoying", 4, 0, 0)]),
        ("ok honest question: was I the problem", [('Both of us, honestly', "...that's fair. that's really fair", 6, -2, 0), ('Yes', "ok. honestly? also yes", -6, 4, 0)]),
        ("my mum still has our photo on her fridge. she says it 'goes with the magnets'", [('Your mum is a legend', "she asks about you every Sunday", 4, -1, 0), ('Make her take it down', "I tried. she says it's 'aesthetic'", 1, 2, 0)]),
        ("I just saw a dog that looked exactly like you. a sad dog. I'm projecting", [('Was it a cute dog', "...yes. annoyingly", 4, -1, 0), ('Go home', "going home. with the sadness", -2, 2, 0)]),
        ("new year, new me. old number though. hi", [('Hi, new you', "new me says hi. old me also says hi", 3, -2, 0), ('Blocking old number', None, -12, 3, 0)]),
    ],

    # ------------------------------------------------------------------------- Your partner
    ('partner', 'met'): [
        ("I've told 3 friends about you already. that's normal. right? say it's normal", [('Very normal. I told 5', "ok I'm grinning like an idiot", 6, 3, 0), ('That is a lot of friends', "they asked! I'm a sharer", 3, 2, 0)]),
        ("ok I googled you. you came 3rd in a spelling bee in 2015. I'm impressed", [('I was robbed', "you were. 'necessary' is hard", 5, 3, 0), ('Stop googling me', "fine. but I saw the trophy", 3, 2, 0)]),
        ("is it too soon to say I miss your laugh already. it is. forget I said that", [('Not too soon', "ok I'm screaming into a pillow", 6, 3, 0), ('A bit too soon', "noted. I'll wait until Tuesday", 3, 2, 0)]),
        ("my friends want a full report on our date. what grade should I give you", [('A+, obviously', "A+. you lost a point for the shoes", 6, 3, 0), ('Grade on a curve', "on that curve you're a solid 9", 4, 3, 0)]),
    ],
    ('partner', 'committed'): [
        ("I put your toothbrush next to mine. this is the most romantic thing I've ever done", [('Toothbrush couple', "we're basically married now", 6, 3, 0), ('Bold move', "I'm bold. I bought you a towel too", 5, 3, 0)]),
        ("official couple rules: we share fries but NOT the last one", [('Agreed. Last fry is war', "a fair and binding treaty", 5, 3, 0), ('Last fry is mine', "this is our first fight", 3, 2, 0)]),
        ("my mum wants to meet you. she's already planning the menu. it's 7 courses", [('I will bring an appetite', "bring two. she's very serious", 6, 2, 0), ('Seven?!', "it was 9. I negotiated", 4, 3, 0)]),
    ],
    ('partner', 'engaged'): [
        ("my mum is already making a guest list. it has 400 people. I know 12 of them", [('We said small wedding', "I told her. she laughed", 5, 2, 0), ('Invite all 400', "our budget just fainted", 4, 2, 0)]),
        ("hi {fiance}. I've told the barista, the bus driver and a dog that we're engaged", [('How did the dog react', "very supportive. wagged", 6, 4, 0), ('Who is next', "the postman. tomorrow. I've planned it", 5, 3, 0)]),
        ("wedding venue quotes are in. I've had to lie down. can we just elope to the beach", [('Beach it is', "flip flops for everyone. romantic and cheap", 6, 4, 0), ("Let's make a budget", "a budget. so mature. I love you", 6, 2, 0)]),
    ],
    ('partner', 'married'): [
        ("you're my {spouse}. I'm going to say it at every opportunity. the cashier knows", [('Say it louder', "I said it to the parking machine", 6, 4, 0), ('The cashier is worried', "she congratulated us. I'm thriving", 6, 4, 0)]),
        ("married life update: we've argued about whose turn it is to buy toilet paper for 20 minutes", [('I will buy it', "the most romantic thing yet", 6, 2, 0), ("It's definitely yours", "I'm getting it. but I'm sulking", 3, 2, 0)]),
        ("I tried to update my details at the bank. they need 9 documents. marriage is paperwork", [('Love is paperwork', "love is a photocopier. romantic", 5, 3, 0), ("I'll come with you", "my {spouse}. my hero. bring snacks", 7, 4, 0)]),
    ],
    ('partner', 'baby'): [
        ("{kid} just did the biggest poo in the history of the world. I'm so proud and so scared", [('That is my kid', "your kid. definitely your kid", 5, 4, 0), ('Your turn to change it', "rock paper scissors. best of 3", 4, 3, 0)]),
        ("{kid} smiled at me. the doctor says it's gas. I say it's love", [('It is love', "it is DEFINITELY love", 7, 5, 0), ('It was gas', "you're dead to me. it was love", 4, 4, 0)]),
        ("I just spent 20 minutes watching {kid} breathe. is this my life now", [('Our life now. Worth it', "worth every minute. you do the next 20", 7, 4, 0), ('Go to sleep', "I can't. what if they do something cute", 5, 3, 0)]),
    ],
    ('partner', 'casual_dating'): [
        ("someone at this party asked if I'm seeing someone. I said 'kind of'. we need to talk about 'kind of'", [("Let's drop 'kind of'", "ok then we're seeing each other. officially. ish", 6, 3, 0), ("'Kind of' is nice", "I'll ask again in a week", 1, 0, 0)]),
        ("are you a cat person or a dog person. this is very important for our future", [('Dog person', "phew. our future is safe", 5, 3, 0), ('Cat person', "we can work with this. I think", 3, 2, 0)]),
        ("I ate the snack you left in my bag. I'm sorry. it was delicious", [('Buy me another one', "two. I'll buy two. as an apology", 4, 3, 0), ('It was for you anyway', "you're too nice. suspicious", 6, 3, 0)]),
        ("the couple in this movie are arguing about the exact thing we argued about. we're famous", [('Who won in the movie', "they did. so I won", 4, 3, 0), ('Call me tonight', "already dialling", 6, 3, 0)]),
        ("you've gone quiet for 3 hours. are you ok or just a normal person with a job", [('Normal person with a job', "good. me too. I'm just clingy", 4, 2, 0), ('Sorry, crazy day', "no stress. send a meme when you can", 4, 3, 0)]),
        ("I called my boss 'babe'. it was meant for you. I'm moving to another country", [('Which country, I will visit', "somewhere with no bosses", 4, 4, 0), ('What did they say', "'noted'. I'm dying", 4, 4, 0)]),
        ("I'm learning to cook your favourite food. it's a disaster. I'm doing it anyway", [('I will eat it with love', "holding you to that. bring antacids", 6, 3, 0), ("Let's cook it together", "a cooking date. cheaper than a restaurant. in", 6, 4, 0)]),
        ("can I keep your hoodie. I'm not giving it back. this is a formal notice", [('It is yours now', "officially stolen. romantically", 5, 3, 0), ('Rent is $5 a week', "I'll pay in kisses. deal", 4, 3, 0)]),
    ],
    ('partner', 'casual_together'): [
        ("you snored so loud last night the neighbour's dog barked back. you had a conversation", [('What did we say', "I think you agreed on the rent", 4, 3, 0), ('That was you', "it was NOT me. I have a recording", 3, 3, 0)]),
        ("we need to talk. no, not like that. about whose turn it is to do the dishes. it's yours", [('Doing them now', "the sexiest thing you've ever done", 5, 1, 0), ('It is definitely yours', "I'm doing them. but I'm sulking loudly", 2, 1, 0)]),
        ("I've organised the fridge by colour. don't touch it. it's art now", [('A masterpiece', "thank you. the cheese is in the yellow section", 4, 3, 0), ('Where is the milk', "white section. obviously", 3, 2, 0)]),
        ("let's be one of those couples who wake up at 5 to run. kidding. let's sleep till 11", [('Sleep till 11 it is', "a power couple of naps", 5, 4, 0), ("Let's actually run", "ok. once. then we sleep", 4, 2, 0)]),
        ("we need a new mattress. I've researched 47 mattresses. you have to choose", [('The cheapest good one', "practical. romantic. sexy", 5, 2, 0), ('You pick', "you'll regret that. it's a waterbed", 2, 2, 0)]),
        ("confession: I've been watching our show without you. I'm 3 episodes ahead", [('How could you', "I'll rewatch them with you. pretending", 3, 2, 0), ('I am 5 episodes ahead', "this relationship is built on lies", 3, 4, 0)]),
        ("your socks are in the living room again. they're staring at me. they're judging me", [('Moving them now', "thank you. they've been rehomed", 4, 1, 0), ('They are decorations', "they're a biohazard", 1, 2, 0)]),
        ("going to the supermarket. any requests. be reasonable. no lobster", [('Just bread and milk', "so low maintenance. I love it", 4, 2, 0), ('Lobster please', "I'll get you a fish finger. close enough", 3, 3, 0)]),
        ("I just looked at you and thought 'I'd give them my last fry'. that's love", [('I would give you mine', "we're disgustingly in love", 6, 4, 0), ('Prove it tonight', "ordering fries right now", 5, 3, 0)]),
        ("I've been sleeping on 10% of the bed for a year. we need to talk about your starfish", [('Sorry. Starfish retiring', "thank you. I've missed my side", 4, 3, 0), ('The starfish is free', "the starfish is getting a sofa", 2, 3, 0)]),
    ],
    ('partner', 'parents'): [
        ("{kid} asked where babies come from. I said 'the supermarket'. your turn to fix it", [('I will fix it', "good luck. they want to go to the supermarket now", 4, 3, 0), ('Supermarket is fine', "they want a sibling from aisle 4", 3, 3, 0)]),
        ("{kid} put my phone in the toilet. it was a 'swimming lesson'", [('Rice. Lots of rice', "it's in rice. I'm in rice. we're all in rice", 3, 1, 0), ('Very creative child', "creative and expensive", 3, 2, 0)]),
        ("the teacher says {kid} is 'very confident'. that means loud. parents' evening is thursday", [('Gets it from you', "ok. fair. I'll take that", 4, 3, 0), ('I will come too', "thank you. I need backup", 5, 2, 0)]),
        ("{kid} only eats yellow food now. I've made a yellow dinner. I'm tired", [('Yellow dinner, love it', "corn, cheese and despair", 4, 2, 0), ('Hide veg in it', "I hid a pea. they found it. they're furious", 4, 3, 0)]),
        ("I just heard {kid} say 'oh for goodness sake' exactly like you. we're doomed", [('Proud moment', "proud and terrified", 4, 3, 0), ('That is YOUR phrase', "it's OURS. we made a mini us", 4, 3, 0)]),
        ("{kid} needs a costume for school tomorrow. tomorrow. they told me at 9pm", [('Cardboard and glue', "we're building a robot at midnight. romantic", 5, 1, 0), ("Buy one, I'll pay", "a hero. our wallet is crying", 4, 2, -15)]),
    ],
    ('partner', 'payday'): [
        ("payday!! I've made a budget. it has columns. it has colours. it's beautiful", [('Show me the colours', "the green column is savings. small but proud", 5, 2, 0), ('I fear columns', "the columns love you. sit down", 3, 1, 0)]),
        ("money's in. I moved some to savings before we could spend it. who am I", [('A genius', "a genius in love. budget date tonight?", 5, 2, 0), ('A monster', "a responsible monster. you're welcome", 3, 2, 0)]),
        ("it's payday. let's not do the thing where we buy a random lamp", [('No lamps, promise', "no lamps. maybe a rug. no", 4, 2, 0), ('It was a nice lamp', "it was a $90 lamp. it's in the cupboard", 2, 2, 0)]),
    ],
    ('partner', 'rough'): [
        ("I ran you a bath. there's a snack on the side. no phone allowed. this is mandatory", [('Thank you. Really', "you deserve it. take your time", 7, 6, 0), ('Can I have my phone', "no. I've hidden it. you'll survive", 5, 4, 0)]),
        ("whatever's going on, you don't have to explain. just come home. I made tea", [('Coming home', "kettle's still warm. so am I", 7, 5, 0), ('I need some space', "ok. I'm here when you want me", 3, 2, 0)]),
    ],
    ('partner', 'broke'): [
        ("I made a list of free things to do this month. #1 is 'judge strangers' dogs'. I'm excited", [('Number 1 is my favourite', "every weekend. it's free", 5, 4, 0), ('This is humiliating', "it's not. it's us being smart", 3, 1, 0)]),
        ("I put $20 in the jar for groceries. don't thank me. thank me later. with a hug", [('Hug incoming', "the best payment", 6, 3, 0), ('I will pay it back', "with a hug. I said", 4, 2, 0)]),
    ],
    ('partner', 'birthday'): [
        ("happy {age}! I've planned your day. it involves cake, a nap and absolutely no emails", [('Perfect day', "you deserve it. I'm excited", 7, 5, 0), ('What about work emails', "deleted. I'm your boss today", 6, 4, 0)]),
        ("{age} looks good on you. I'd tell you every day but you'd get arrogant", [('Tell me every day', "ok fine. you're gorgeous. done", 7, 4, 0), ('Too late, arrogant now', "I knew it. happy birthday ❤️", 6, 4, 0)]),
    ],
    ('partner', 'distant'): [
        ("I feel like I've been talking to your phone more than to you lately", [("You're right. Phone off", "thank you. I just want us back", 7, 2, 0), ('I am just tired', "I know. I'm tired too", -5, -2, 0)]),
        ("I cancelled my plans tonight so we could hang out. you didn't reply", [("I'm so sorry. Tonight?", "ok. let's try", 6, 1, 0), ('I forgot', "you forgot. that's the problem", -6, -3, 0)]),
        ("do you remember the last time we laughed together? I'm trying to remember", [('Let me fix that', "ok. I'd like that a lot", 7, 2, 0), ('We laugh all the time', "do we though", -5, -2, 0)]),
        ("I'm not angry. I'm just sad. and I want to fix it", [("Let's fix it together", "together. that's all I wanted", 8, 2, 0), ('Nothing is wrong', "...that's what worries me", -7, -3, 0)]),
    ],
}
# Added 62 more lines, taking the cast to 500 lines.
LAST_LINES = {
    ('mom', 'casual'): [
        ("I've discovered 'last seen'. you were online at 2am. what were you doing at 2am", [('Reading. Very educational', "reading what. read a budget", 2, 2, 0), ('Mom, privacy', "privacy is for people who sleep", 1, 2, 0)]),
        ("your aunt sent a video saying onions in your socks cure everything. I've done it. I smell like a salad", [('Take the onions out', "I'm committed now. day 2", 2, 3, 0), ('Has it cured anything', "my feet are cured of being nice", 3, 4, 0)]),
        ("I typed 'how to make my child call me' into Google. it said 'call them'. so. ring ring", [('Calling now', "the internet works!!", 5, 4, 0), ('Google is wise', "Google picks up its phone", 1, 1, 0)]),
        ("I bought a new phone. I don't know my new number. what's my number", [('Check your settings', "which settings. there are 400", 2, 2, 0), ("You're texting me from it", "oh. clever child. what is it though", 3, 3, 0)]),
        ("someone added me to 'Class of 1989 Reunion'. I have to lose 10kg by saturday", [('You look great mom', "liar. sweet liar. thank you", 5, 3, 0), ('Go and show off', "I'm wearing the red dress. they'll suffer", 4, 3, 0)]),
        ("why do you young people say 'no cap'. what cap. wear a cap, it's sunny", [('It means no lie', "then no cap: wear a cap", 3, 3, 0), ('Never say it again', "no cap no cap no cap", 2, 3, 0)]),
        ("I write your horoscope every morning now. today's says 'avoid spending'. they all say that", [('You write my horoscope?', "the stars and I agree. stop spending", 3, 4, 0), ('The stars are right', "I am the stars", 3, 3, 0)]),
        ("your father says 'it is what it is' about everything now. including the burnt rice", [('It is what it is', "don't you start", 2, 3, 0), ('Hide the pot from him', "he burnt the hiding place", 2, 3, 0)]),
        ("I'm at the bank. the young man helping me looks 12. is everyone 12 now", [('He is probably 25', "then I'm 200. thank you", 3, 3, 0), ('Ask for his mom', "I did. she works here too", 3, 4, 0)]),
        ("do you still use the blanket I gave you. be honest. I can tell when you lie, even by text", [('Every night ❤️', "I knew it. it's a good blanket", 5, 3, 0), ('The dog uses it', "you have a DOG?? since when", 2, 2, 0)]),
        ("I left you a voicemail. it's important. it's about the weather", [('Listening now', "rain on tuesday. take an umbrella", 3, 2, 0), ('Just text me mom', "I prefer my voice. it has love in it", 2, 2, 0)]),
        ("I tried online shopping. I ordered 1 tomato and they brought 12 kilos. I'm opening a shop", [('Make sauce for me', "already making it. bring a big bag", 4, 3, 0), ('Return the tomatoes', "you can't return tomatoes. they know too much", 2, 3, 0)]),
        ("I made friends with the supermarket security guard. he says you should call me more", [('Tell him I will', "he says 'prove it'", 3, 2, 0), ('Stop recruiting people', "I have a network now. everywhere", 2, 3, 0)]),
        ("reminder: it's an aunt's birthday on friday. you don't know which aunt. I'll tell you friday", [('Which aunt??', "the one who gave you the ugly jumper", 2, 2, 0), ('I will call all of them', "smart. cover all bases", 4, 2, 0)]),
        ("a lady on the bus was wearing my coat. the same coat. we didn't speak. we're enemies now", [('Who wore it better', "me. obviously. she wore it wrong", 3, 4, 0), ('Make peace, mom', "never. next week I'm wearing a hat", 2, 3, 0)]),
    ],
    ('mom', 'payday'): [
        ("payday! I'm not saying buy land. I'm just saying your uncle bought land and now he's insufferable", [('Land fund starting', "a land owner! like your grandfather", 4, 1, 0), ('I want to be insufferable', "save first. then be insufferable", 3, 2, 0)]),
        ("you got paid? quick, before it goes. pay your bills. I'll wait", [('Bills paid. Waiting', "look at you. who taught you that. me", 4, 1, 0), ('Give me a minute', "the minute is costing you", 0, 1, 0)]),
        ("happy payday 💰 don't let your friends talk you into a 'small' night out. small nights are big", [('One quiet dinner only', "a quiet dinner. a wise child", 3, 1, 0), ('Already planned it', "then plan a budget too", 0, 1, 0)]),
        ("payday idea: open a savings account and pretend it doesn't exist", [('Account is invisible', "perfect. don't look for it", 4, 1, 0), ('I would find it', "then I'll hide it with my recipes", 1, 2, 0)]),
    ],
    ('mom', 'missed'): [
        ("I'm not disappointed about {what}. I've just made you a budget worksheet. it's laminated", [('Laminated?!', "it's waterproof. so are your excuses. use it", 2, 1, 0), ('Thank you mom', "that's the spirit. week one starts today", 3, 1, 0)]),
        ("your sibling paid all their bills on time this month. I'm just mentioning it. about {what}", [('Low blow, mom', "I'm a fair mother. this is fair", 0, 0, 0), ("I'll catch up", "I know. don't tell your sibling I said that", 2, 1, 0)]),
        ("ok. deep breath. {what}. talk to me. I have tea and no judgement. some judgement", [('It was a bad month', "bad months happen. we'll fix it", 3, 2, 0), ('Can you lend me $150?', "only because I love you. I'm writing it down", -4, 0, 150)]),
    ],
    ('bestie', 'casual'): [
        ("I got a 'we miss you' email from a gym I went to once. they're lying", [('They miss your money', "they miss my $40 a month. heartbreaking", 3, 3, 0), ('Go back for them', "I'll go back when they apologise", 3, 3, 0)]),
        ("hot take: adulting is just googling 'how to' 40 times a day", [("Today: 'how to boil egg'", "a tough one. proud of you", 3, 3, 0), ('Mine is how to do taxes', "advanced level adulting. respect", 3, 3, 0)]),
        ("I waved back at someone who wasn't waving at me so now I'm just. waving at a building", [('Wave like you meant it', "the building waved back. I'm part of it now", 3, 4, 0), ("We've all done it", "comforting. still mortified", 3, 3, 0)]),
        ("my phone autocorrected 'running late' to 'running naked'. sent it to my manager", [('Did they reply', "'see you soon'. what does that MEAN", 3, 4, 0), ('New job time', "already updating my CV", 3, 3, 0)]),
        ("I just realised I have to cook dinner every night. for the rest of my life. who signed me up", [('Cereal counts', "cereal for dinner club. members: us", 3, 3, 0), ('Come eat at mine', "I'll be there at 7. with nothing", 4, 3, 0)]),
        ("someone at work said 'let's circle back' and I nearly walked into the sea", [("Let's circle back to the sea", "beautiful. see you at the beach", 3, 4, 0), ('Corporate is a cult', "and I'm their newest member. help", 3, 3, 0)]),
        ("my mum asked if I'm 'on the Facebook'. she's on it more than me. she has 900 friends", [('Mine sends me minions', "mine sends 'good morning' flowers. daily", 3, 4, 0), ('Accept her request', "I did. she commented 'who is this' on my photo", 3, 4, 0)]),
        ("I'm making a 5 year plan. step 1: get out of bed. we're on track", [('Ambitious', "step 2 is coffee. we'll see", 3, 3, 0), ("What's step 2", "I'll tell you in 5 years", 3, 3, 0)]),
    ],
    ('bestie', 'broke'): [
        ("we're in our 'I'll pay you back on friday' era and it's only tuesday", [('Friday is so far away', "friday is a myth", 3, 3, 0), ("I'll pay you back friday", "say it again. I like hearing it", 2, 2, 0)]),
        ("the cashier said 'card declined' so loud the whole shop went quiet. pray for me", [("It's happened to me too", "thank you. I live in the shop now", 4, 4, 0), ('Pay with cash next time', "what is cash. I have 2 coins and a button", 2, 2, 0)]),
        ("I opened my banking app and it asked 'are you sure?'. even the app knows", [('It is being kind', "it's being honest. which is worse", 3, 3, 0), ('Close the app slowly', "closed. never opening it again. until payday", 3, 3, 0)]),
    ],
    ('roommate', 'casual'): [
        ("I've been on a 'clean as you go' journey. I've gone. the mess hasn't", [('The kitchen remembers', "the kitchen is holding a grudge", 2, 2, 0), ("I'll help you clean", "a true flatmate. I'll do the tough pans", 4, -1, 0)]),
        ("I found a frying pan under my bed. I don't remember putting it there. it's yours", [('Keep it, it found you', "it's my pan now. it's healing", 2, 2, 0), ('Why under the bed', "I don't know. I don't want to know", 2, 3, 0)]),
        ("why is the bathroom light flickering like a horror movie", [("I'll change the bulb", "a hero. I'll hold the torch", 4, 0, 0), ("It's ambience", "it's possession. I'm sleeping at my mum's", 0, 1, 0)]),
        ("I've ordered a microphone. for a podcast about our flat. episode 1 is about you", [('Return the microphone', "it's already here. it's beautiful", -1, 1, 0), ('Episode 1: the bins', "an instant classic. recording tonight", 3, 3, 0)]),
        ("rent is due tomorrow. reminding you. not because I'm worried. because I'm terrified", [('Sending it now', "thank you. the landlord thanks you", 4, 1, 0), ('Same, terrified', "let's be terrified together and pay it", 2, 0, 0)]),
        ("I bought a fancy coffee machine. it's $3 a pod. we can't afford coffee anymore", [('Return it', "but it makes me so happy", 1, 1, 0), ('One pod a week', "a coffee budget. smart. sad", 3, 1, 0)]),
        ("my alarm went off 14 times this morning. I'm sorry. I'm also still asleep", [('Put it across the room', "then I'll sleep across the room", 2, 1, 0), ('Alarms are for quitters', "I like your energy. I'm late", 1, 2, 0)]),
        ("my mum's coming for lunch sunday. you're invited. you have to be. she likes you more", [("I'll be there", "great. wear the nice shirt. the one I borrowed", 5, 2, 0), ("I'm busy sunday", "she'll be so sad. I'll say you have a cold", -2, 1, 0)]),
    ],
    ('ex', 'casual'): [
        ("I'm at your favourite bakery and they asked 'the usual?'. I said yes. what is your usual", [('Cinnamon roll', "it's delicious. I hate that", 4, -2, 0), ('Enjoy the surprise', "it's a sourdough. a whole one", 2, 2, 0)]),
        ("your sister followed me on instagram. is this a trap", [('Definitely a trap', "I knew it. unfollowing", 1, 2, 0), ('She just likes you', "...she always did. I miss her", 3, -2, 0)]),
        ("just so you know, I still have the pizza cutter. the good one. I use it every week", [('Enjoy the cutter', "every slice is a little bit about you", 3, -2, 0), ('I want it back', "come and get it. kidding. no I'm not", -3, 2, 0)]),
        ("I made the pasta you always said was too salty. it's too salty. you were right", [('Told you', "I know. I'm saying it to the pasta", 2, 2, 0), ('Add more garlic', "garlic. always more garlic. I remember", 4, -2, 0)]),
        ("my therapist says to stop texting you. this is my last text. (see you thursday)", [('See you thursday', "thursday. same time. ugh", 3, -2, 0), ('Listen to your therapist', "she'll be so proud. bye. bye. ok bye", -2, 3, 0)]),
        ("I bought a plant and named it after you. it's thriving. unlike us", [('Water it', "every day. it gets more attention than you did", 3, -1, 0), ('Rude but fair', "it's a cactus. it fits", 2, 3, 0)]),
        ("my new partner asked who taught me to make coffee like this. I said youtube. it was you", [('Credit is due', "fine. you get one credit", 4, -2, 0), ('YouTube is honoured', "ok I'll tell them. no I won't", 2, 2, 0)]),
        ("your favourite band is touring. I bought one ticket. I'm going alone to suffer", [('Enjoy the suffering', "I'll cry at the slow one. you know the one", 3, -2, 0), ('Sell me the ticket', "never. it's my therapy", -2, 2, 0)]),
    ],
    ('partner', 'casual_together'): [
        ("I just found my missing earring in your shoe. how. HOW", [('I have no idea', "your shoes are a black hole", 3, 3, 0), ('Shoes are a safe place', "keep it there then. it's safer than with me", 3, 2, 0)]),
        ("we've been together so long I've started doing your laugh. it's a problem", [('Do it for me', "hahahHAHAhaa. see? that's you", 5, 4, 0), ('My laugh is normal', "it sounds like a goose falling downstairs", 3, 4, 0)]),
        ("our fridge has 3 open jars of the same jam. we need to communicate better", [('Jam meeting tonight', "agenda: jam. snacks provided", 4, 3, 0), ('Jam is love', "jam is 3 jams. it's chaos", 3, 3, 0)]),
        ("you said 'let's just get one thing'. we left the shop with 14 things and a lamp", [('The lamp was needed', "we have 4 lamps. we live in a lamp shop", 3, 3, 0), ('Never trust me in shops', "your trolley privileges are revoked", 3, 2, 0)]),
        ("I made the bed and found 3 of your socks, a charger and a biscuit. explain the biscuit", [('The biscuit was for later', "later is now. it's mine", 4, 3, 0), ("I don't know that biscuit", "a stranger biscuit. I'm scared", 3, 3, 0)]),
    ],
    ('partner', 'casual_dating'): [
        ("is it weird that I've already planned next weekend and the one after", [('I planned 3 weekends', "two planners. we're doomed. in a good way", 6, 3, 0), ('Bit soon?', "you're right. just next weekend then", 2, 1, 0)]),
        ("my roommate says I smile at my phone too much now. it's your fault", [('Sorry not sorry', "keep it up then", 5, 3, 0), ('Tell them to mind it', "I did. they asked for your name", 4, 3, 0)]),
        ("I found a cheap concert friday. it's a cover band. they cover bands I've never heard of", [("Perfect. I'm in", "a romantic mystery concert", 5, 3, 0), ('Can we just get pizza', "pizza AND the mystery band", 4, 3, 0)]),
        ("what are you doing right now. no reason. you're just my favourite distraction", [('Distracting you back', "best part of my day", 5, 3, 0), ('Working, sadly', "boo. work. ok. text me at lunch", 3, 1, 0)]),
    ],
    ('partner', 'parents'): [
        ("{kid} told the teacher we eat 'brown soup' every night. it's stew. the school called", [('It IS brown soup', "it's stew. I'm offended", 3, 3, 0), ("I'll call them back", "tell them it's a family recipe", 4, 2, 0)]),
        ("{kid} wants a puppy. I said ask your other parent. so. good luck", [('No puppy', "bad cop again. congratulations", 3, 1, 0), ('Maybe a goldfish', "a goldfish called Puppy. compromise", 4, 3, 0)]),
        ("I stepped on a lego and said a word. {kid} repeated the word. to grandma", [('Oh no', "grandma laughed. then she said it too", 4, 4, 0), ('Hide the lego', "the lego is everywhere. we live in lego now", 3, 2, 0)]),
        ("{kid} asked why we're always tired. I said 'because of you'. they said 'thank you'", [('They are not wrong', "tired and thanked. that's parenting", 5, 4, 0), ('Nap tonight, both of us', "after bedtime. if bedtime happens", 4, 3, 0)]),
    ],
}
# --------------------------------------------------------------------- Mom's Freedom (app/game/mom.py)
# Once you've decided to help Mom retire, her texts follow her stage:
#   stage_<stage>: what her life is like now (in place of some casual texts)
#   reached_<stage>: the week she moves up a stage; slipped: the week she goes back a stage
#   allowance: a payday when your allowance reached her; missed_allowance: a payday it didn't
MOM_FREEDOM_LINES = {
    ('mom', 'stage_working'): [
        ("just finished a double. I sat down in the car and woke up 40 minutes later. the car is very comfortable", [('Mom please rest', "I'm resting now. in the car. still", 3, -1, 0), ('Is the car ok?', "the car is thriving. I am not", 2, 1, 0)]),
        ("Mrs Patel in room 4 asked if I'm your sister. I'm keeping her", [('Mrs Patel has taste', "she gets extra pudding now", 3, 2, 0), ('Is she ok? Eyesight-wise?', "rude. she's perfect", 1, 2, 0)]),
        ("they asked me to cover nights again. I said yes before my mouth checked with my knees", [('Your knees said no', "my knees never get a vote", 2, -1, 0), ("I'm working on it, Mom", "working on what, baby?", 4, 1, 0)]),
        ("I bought new work shoes. the lady said they're for people who stand 12 hours. I said I'm her", [('Proud of those shoes', "they're ugly. they're beautiful", 3, 1, 0), ('You deserve slippers', "one day. in a garden", 4, 1, 0)]),
        ("Gloria brought soup to the night shift. we ate it standing up. 2am soup is the best soup", [('Tell Gloria hi', "she says hi and eat a vegetable", 2, 1, 0), ('Sit down for soup', "sitting is for the weak and the retired", 2, 0, 0)]),
        ("don't worry about me. I'm only telling you I'm tired so you know I'm a real person", [("I know. I'm on it", "on what? stop being mysterious", 4, 1, 0), ('Get some sleep', "after this shift. and the next one", 2, -1, 0)]),
        ("a patient told me I have kind hands. then he asked for my pension number. hospitals are wild", [('Do NOT give him that', "I gave him a biscuit instead", 3, 2, 0), ('Kind hands though', "kind tired hands", 3, 1, 0)]),
        ("my feet are speaking to me in a language I don't understand. it sounds like swearing", [('Feet in hot water tonight', "doctor child. yes ma'am", 3, 2, 0), ('Same, honestly', "you're too young for feet like mine", 1, 1, 0)]),
    ],
    ('mom', 'stage_no_nights'): [
        ("I slept 8 hours. in a row. at NIGHT. is this what people have been doing this whole time", [('Welcome to sleep', "I feel like a new woman. a rested one", 4, 3, 0), ('Every night now', "every night!! I'm going to bed at 9 like a baby", 4, 3, 0)]),
        ("I saw the sunrise from my bed instead of the car park. it's prettier from the bed", [('You earned that sunrise', "we earned it, baby", 5, 3, 0), ('Send a photo', "it's blurry. I was crying a bit", 4, 2, 0)]),
        ("I made breakfast. like a normal person. eggs at 7am instead of crackers at 4", [('Eggs!', "two eggs. I'm going wild", 3, 2, 0), ('Proud of you', "proud of YOU. I'm just eating eggs", 5, 3, 0)]),
        ("Gloria is jealous I'm off nights. I bring her soup now. the circle of soup", [('Gloria next', "you can't retire the whole hospital, baby", 4, 2, 0), ('Soup karma', "soup karma is real", 3, 2, 0)]),
        ("I watched a whole film without falling asleep. I don't know how it ends because I've never seen the end of a film", [('How did it end?', "they kissed. then a dog. lovely", 3, 3, 0), ('Watch another', "I'm on number three. I'm a critic now", 3, 3, 0)]),
        ("I have bags under my eyes still but they're smaller bags. carry-on size", [('Upgrade complete', "next stop: no bags", 3, 3, 0), ('You look great, Mom', "liar. sweet liar", 4, 2, 0)]),
    ],
    ('mom', 'stage_part_time'): [
        ("choir update: I'm an alto now. I didn't know I was an alto. I've been an alto my whole life", [('Alto queen', "I'm the loudest alto. they love me. mostly", 4, 3, 0), ('Concert when?', "next month. front row. bring tissues", 4, 3, 0)]),
        ("it's tuesday and I'm not at work. I keep checking my watch like someone's going to tell on me", [('Nobody is telling', "the watch knows", 3, 3, 0), ('Enjoy your tuesday', "I'm having a tuesday nap. scandalous", 4, 3, 0)]),
        ("I went to the market in the MORNING. everyone there is retired. they think I'm young. I love it", [('You ARE young', "I'm 'market young'. it's a category", 4, 3, 0), ('Make some friends', "I've got three. one sells cheese", 3, 3, 0)]),
        ("three days a week and I still come home tired. but the good tired. the 'I did a thing' tired", [('Good tired is good', "it's the best tired", 3, 2, 0), ('Two days next?', "don't push your luck. ok maybe", 4, 2, 0)]),
        ("I planted tomatoes. I've named them. don't ask me their names. ok one is named after you", [('Which one?', "the tall one that leans. no offence", 4, 3, 0), ('Grow strong, tomato me', "it's doing better than you, sweetie", 3, 3, 0)]),
        ("I had lunch with your aunt on a WEEKDAY. we were very loud. a waiter moved tables", [('Legends', "he came back for the dessert order", 3, 3, 0), ('Sorry, waiter', "the waiter loves us. he's scared but he loves us", 2, 3, 0)]),
        ("I found a hobby. it's called 'not answering the work phone on my day off'", [('Best hobby', "I'm very good at it", 4, 3, 0), ("Teach me", "you're too young. answer your phone", 2, 2, 0)]),
    ],
    ('mom', 'stage_retired'): [
        ("good morning!! here's my garden 🌱 it's 6am. I'm up anyway. 30 years of shifts don't leave your body", [('Beautiful 🌱', "the beans say thank you", 3, 2, 0), ('Mom it is 6am', "the garden doesn't care what time it is", 2, 1, 0)]),
        ("I've joined a walking group. we walk 2km and then eat cake. it's mostly a cake group", [('Cake group is valid', "we're thinking of dropping the walk", 3, 3, 0), ('Walk the extra km', "you're not the boss of the cake group", 2, 3, 0)]),
        ("I took a trip to see your aunt. on a TUESDAY. I'm drunk with power", [('Have fun!', "we went to the beach. I put my feet in. my feet cried", 4, 3, 0), ('Bring me something', "a stone. it's a nice stone", 3, 2, 0)]),
        ("Gloria finally retired too. we're doing a crossword together every morning. we argue a lot", [('Tell Gloria congrats', "she says you did good, baby. I agree", 5, 3, 0), ("Who's winning?", "me. Gloria says it's her. it's me", 3, 3, 0)]),
        ("someone at church asked what I do now. I said 'whatever I want'. she looked so jealous", [('As you should', "I'm saying it to everyone", 4, 3, 0), ('Iconic answer', "I practised it in the mirror", 3, 3, 0)]),
        ("I sleep in until 7 now. SEVEN. your grandmother would be ashamed. she'd also be so happy", [('She would be proud', "she would. she'd want some cake too", 5, 3, 0), ('7 is still early mom', "don't push me", 2, 3, 0)]),
        ("I'm learning to paint. I painted you. I'll show you when it stops looking like a potato", [('Show me the potato', "you asked for it 🥔", 4, 4, 0), ('Can\'t wait', "you'll wait. the potato needs work", 3, 3, 0)]),
        ("I don't want you thinking I just sit around. today I reorganised the spice rack. by vibe", [('By vibe?', "cinnamon goes with paprika. trust me", 3, 3, 0), ('Living the dream', "I am. you did that", 5, 3, 0)]),
        ("I went past the hospital today and waved at it. like an ex. a big tiring ex", [("You're free!", "free and waving. bye hospital", 4, 3, 0), ('Did it wave back?', "an ambulance honked. I'll count it", 3, 3, 0)]),
    ],
    ('mom', 'reached_no_nights'): [
        ("I told my manager no more nights. she said ok. OK! I've been afraid of that word for 10 years. thank you baby", [("You deserve it", "we both do. come for dinner. at a NORMAL hour", 8, 4, 0), ('Told you', "you did. I'm still shaking a bit", 6, 3, 0)]),
        ("my last night shift is done. I walked out at 7am and everyone else was going IN. I felt like a celebrity", [('You ARE a celebrity', "Gloria clapped. I cried in the car. normal", 8, 4, 0), ('Go to bed!', "going. and tonight I'll go to bed AGAIN", 6, 3, 0)]),
    ],
    ('mom', 'reached_part_time'): [
        ("I'm part time now. three days. I don't know what to do with a wednesday. teach me how to wednesday", [('Nap. Eat. Repeat.', "nap at 2pm on a wednesday. criminal. I love it", 8, 4, 0), ('Call me on wednesdays', "every wednesday. you'll regret this", 8, 3, 0)]),
        ("I handed in the form today. part time. the HR lady asked who's helping me and I said 'my baby' and she cried", [('Now I am crying', "we're all crying. it's a crying office", 8, 4, 0), ("Proud of you, Mom", "proud of YOU. I just signed a form", 7, 3, 0)]),
    ],
    ('mom', 'reached_retired'): [
        ("I'm retired. I'm actually retired. I keep saying it out loud to the kettle. thank you, my baby. I don't have the words", [('You gave me everything first', "stop. I'm ugly crying on the bus", 10, 6, 0), ('Enjoy every second', "every second. starting with this nap", 9, 5, 0)]),
        ("they gave me a cake that says HAPPY RETIREMENT GLORIA. Gloria is still working. I'm keeping the cake. I love you", [('Save me a slice', "you get the 'HAPPY'. I'm keeping 'RETIREMENT'", 10, 6, 0), ('Iconic. Love you too', "you did this. I'm framing the cake", 10, 5, 0)]),
    ],
    ('mom', 'slipped'): [
        ("I picked up a few shifts again. don't be sad. I know things are tight. we'll get back there", [("I'll get us back there", "I know you will. eat something", 3, -2, 0), ("I'm sorry, Mom", "nothing to be sorry for. I'm proud of you", 4, -3, 0)]),
        ("the hospital called and I said yes. it's only for a while. I'm still your retired mom in my heart", [('Only for a while', "only for a while. promise me you'll look after you too", 3, -2, 0), ('I let you down', "never say that to me again", 4, -3, 0)]),
        ("back on some nights. Gloria says welcome back like it's a party. it is not a party", [('It will be temporary', "I believe you, baby", 3, -2, 0), ('Tell Gloria to stop', "she's brought soup. I'll let her live", 2, -1, 0)]),
    ],
    ('mom', 'allowance'): [
        ("your money came in. I paid the light bill and bought one nice tea. a fancy one. with a string", [('Buy two next time', "two teas! who am I", 4, 2, 0), ('Fancy tea mom', "I'm drinking it slowly so it lasts", 4, 2, 0)]),
        ("baby the money came. you don't have to. but you did. thank you", [('I want to', "I know. that's why I'm crying in the shop", 5, 2, 0), ('Always', "always. I'm writing that down", 5, 2, 0)]),
        ("I got your allowance. I put some in the jar for your birthday. don't argue. it's my jar", [("Mom that's for you!", "it's my jar. my rules", 3, 2, 0), ("Can't argue with the jar", "nobody argues with the jar", 3, 2, 0)]),
        ("payday for you is payday for me now. weird. nice weird. thank you sweetheart", [('Nice weird', "the nicest weird", 4, 2, 0), ("We're a team", "the best team. we need jackets", 5, 2, 0)]),
    ],
    ('mom', 'missed_allowance'): [
        ("hi baby. the money didn't come this month. it's ok. are YOU ok? that's the important bit", [('Tight month, sorry', "don't be sorry. eat properly. I'll be fine", 2, -2, 0), ("I'll sort it", "I know you will. look after you first", 2, -1, 0)]),
        ("no allowance this month. I'm not cross. I'm just checking you're not eating noodles for dinner again", [('...noodles', "I KNEW it. I'm sending soup", 1, -1, 0), ("I'm fine, really", "your 'really' is your dad's 'really'. I don't believe it", 1, -2, 0)]),
        ("I noticed the money didn't come. I'm only mentioning it so you don't think I didn't notice. I always notice", [("You always notice", "I'm your mother. it's the job", 1, -1, 0), ('Next month, promise', "no promises. just look after yourself", 2, -1, 0)]),
    ],
}

# ----------------------------------------------------------- Life milestones (app/game/milestones.py)
# nudge_<milestone>: you're close (the first reply opens the screen to do it; {left} is what's left)
# hit_<milestone>: the week you hit it. ('ex', 'noticed'): your ex heard ({what} = what you did)
MILESTONE_LINES = {
    ('mom', 'nudge_emergency_fund'): [
        ("how much do you have saved for a rainy day. I'm asking because it's raining. also in general", [('Show me my savings', "good. {left} more and you can sleep at night. like me. I never sleep", 2, 0, 0), ('It rains less these days', "climate change is not a savings plan", 0, 0, 0)]),
        ("your aunt's boiler broke and she had nothing put away. I'm not saying anything. I'm saying {left}", [("What's {left}?", "what you're short of three months' cushion. I did the maths. I always do the maths", 2, 0, 0), ('Mom stop doing my maths', "never", 0, 0, 0)]),
        ("you're nearly at three months of rainy-day money. {left} to go. I'm so proud I could put it in a jar", [('Checking it now', "that's my baby", 3, 1, 0), ("It'll get there", "it will. just don't buy a jet ski", 1, 0, 0)]),
        ("a cushion isn't for sitting on. it's for when life kicks you. you're {left} from a proper cushion", [('Show me the cushion', "this is the most sensible thing you've ever said", 2, 0, 0), ('I like sitting on cushions', "you're impossible", 0, 1, 0)]),
    ],
    ('mom', 'hit_emergency_fund'): [
        ("you have three months of money put aside. THREE MONTHS. I'm telling everyone at church", [('Please tell only some people', "too late. the pastor knows", 5, 3, 0), ('Tell them all', "I've made a newsletter", 5, 3, 0)]),
        ("I checked: you could lose your job tomorrow and still pay rent until spring. I've never been so relaxed. I'm lying down", [('Enjoy the lie down', "I'm lying down for both of us", 5, 3, 0), ("Don't jinx my job", "touching wood. I'm touching your old crib", 4, 3, 0)]),
        ("rainy day money: DONE. you're more prepared than your father has ever been. don't tell him I said that", [('Our secret', "our secret. I've told your aunt", 5, 3, 0), ('Dad has a torch though', "the torch has no batteries", 4, 3, 0)]),
    ],
    ('mom', 'nudge_debt_free'): [
        ("how much do you still owe. all of it. I want to light a candle for each loan", [('Show me my loans', "{left}. that's a lot of candles. and also not that many. you're nearly there", 2, 0, 0), ("Don't light candles", "too late. the house smells of vanilla and debt", 0, 1, 0)]),
        ("you're {left} from owing nobody anything. do you know how rare that is. I'd frame it", [('Paying some off now', "frame ready. nail in the wall", 3, 0, 0), ('One day', "one day soon, baby", 1, 0, 0)]),
        ("I paid off my last loan when I was 38 and I danced in the kitchen. you're {left} from your kitchen dance", [('Show me what I owe', "I'm warming up my dancing legs", 3, 1, 0), ('I dance anyway', "not the debt-free dance. it's different", 1, 1, 0)]),
    ],
    ('mom', 'hit_debt_free'): [
        ("you owe NOBODY anything. no bank. no shop. nobody. I'm dancing in the kitchen for you", [('Dance for both of us', "I pulled something. worth it", 6, 4, 0), ('Send me a video', "absolutely not. it's sacred", 5, 3, 0)]),
        ("debt free!!! I lit one candle per loan and then blew them all out. it felt incredible", [("That's beautiful, Mom", "it was. the smoke alarm went off", 6, 4, 0), ('Fire safety Mom', "the alarm was clapping", 5, 3, 0)]),
        ("I want you to stand in front of a mirror and say 'I owe nothing'. then never let anyone talk you into a sofa on credit", [('I owe nothing 😌', "who taught you this. oh right. me", 6, 4, 0), ('Not even a sofa', "especially not a sofa", 5, 3, 0)]),
    ],
    ('bestie', 'nudge_first_investment'): [
        ("ok you've got a safety net now. which means money just sitting there. money should have a job like you do", [('Show me investments', "look at you. a capitalist. a tiny one", 2, 0, 0), ('My money is resting', "your money is unemployed bro", 0, 1, 0)]),
        ("hot take: your savings are bored. put a little in a fund and let it do push-ups for you", [("Ok, let's look", "funds before fun. who even are you", 2, 1, 0), ('Push-ups are for people', "money push-ups. compound interest. look it up", 0, 1, 0)]),
        ("everyone at work is talking about index funds and I nodded like I knew. you should actually do it so one of us knows", [('Showing myself the funds', "report back. I'll keep nodding", 2, 1, 0), ('We can both nod', "a nodding duo. tragic", 0, 1, 0)]),
        ("your future self texted me. said 'tell them to start investing'. weird number. but they seemed rich", [('Fine. Show me', "future you says thanks. they have a boat", 2, 1, 0), ('Future me can wait', "future you is crying on the boat", 0, 0, 0)]),
    ],
    ('bestie', 'hit_first_investment'): [
        ("WAIT you own stocks now?? you're a shareholder. you own part of a company. do you get free stuff", [('No free stuff', "what is even the point. jk proud of you", 5, 3, 0), ('I get dividends', "say dividends again. slower", 5, 3, 0)]),
        ("my best friend is an INVESTOR. I'm telling people I know an investor. you have to wear a suit now", [('No suit', "a hoodie investor. iconic", 5, 3, 0), ('Suit ordered', "send a picture or it didn't happen", 4, 3, 0)]),
        ("congrats on your first investment!! check it once a month, not every hour. I know you. every hour", [("I've checked 9 times", "it's been 20 minutes", 4, 3, 0), ('Once a month. Promise', "I'll believe it when I see it", 5, 2, 0)]),
    ],
    ('bestie', 'nudge_mom_freedom'): [
        ("you're {left} away from retiring your mom. that's the most wholesome sentence I've ever typed", [("Let's finish it", "go go go. she deserves a garden", 2, 1, 0), ('Working on it', "I'll get a cake ready", 1, 1, 0)]),
        ("your mom told my mom she might stop working soon. she said it's because of you. I'm not crying you are", [('Show me where she is', "she's SO close. {left} to go", 3, 1, 0), ("You're crying", "I'm absolutely crying", 2, 1, 0)]),
        ("imagine your mom's face when she retires. now imagine it {left} from now. ok that sounded better in my head", [('Show me her plan', "the plan is: mom on a beach", 2, 1, 0), ('Got it, Jordan', "rooting for you both", 1, 1, 0)]),
    ],
    ('roommate', 'nudge_first_home'): [
        ("not to be dramatic but you've nearly saved a house deposit. {left} to go. are you leaving me for a mortgage", [('Show me homes', "I'll start packing your stuff. slowly. sadly", 2, 0, 0), ("I'd never leave you", "you would and you should", 1, 1, 0)]),
        ("the landlord put the rent up again. you know who doesn't have a landlord? people who own houses. {left} more", [('Looking at homes now', "bring me with you. I'm small", 2, 0, 0), ('Landlords are fine', "ours has a jet ski", 0, 0, 0)]),
        ("you looked at a house listing for 20 minutes last night. I saw. you're {left} off the deposit. just do it", [('Show me the listings', "I knew it. you're nesting", 2, 1, 0), ('I was looking at kitchens', "for YOUR house", 1, 1, 0)]),
    ],
    ('partner', 'nudge_first_home'): [
        ("I keep thinking about having our own place. our own walls. we're {left} from a deposit", [("Let's look together", "I've already got a shortlist. don't be mad", 4, 1, 0), ('Soon, I promise', "I'll keep the shortlist warm", 2, 0, 0)]),
        ("I want a kitchen where we can both stand at the same time. {left} more and that's real", [('Show me homes', "two people. one kitchen. no elbows", 4, 1, 0), ('Elbows are romantic', "elbows are not romantic", 2, 1, 0)]),
        ("random: if we had a garden what would we grow. I'm asking because we're {left} from a deposit", [("Let's go look", "tomatoes and a hammock. obviously", 4, 1, 0), ('Mostly weeds', "honest. I love you", 2, 1, 0)]),
    ],
    ('mom', 'nudge_first_home'): [
        ("you're {left} from a deposit on your own place. I'm not saying buy one. I'm saying I've picked curtains", [('Show me homes', "the curtains are yellow. you'll love them", 2, 0, 0), ('No yellow curtains', "we'll see", 0, 1, 0)]),
        ("your cousin pays rent and complains. you could own your walls. {left} more. I'm just a mother saying things", [("I'll look at homes", "I'll bring a plant when you move in", 2, 0, 0), ('I like renting', "you like having a landlord? ok", 0, 0, 0)]),
        ("own place? {left} to the deposit. I'd sleep better. you'd sleep better. the bank would sleep fine either way", [('Show me what I can get', "that's my sensible baby", 2, 0, 0), ('Banks never sleep', "exactly. so you should", 0, 1, 0)]),
    ],
    ('roommate', 'hit_first_home'): [
        ("you BOUGHT A HOUSE. I'm so happy for you. I'm also going to cry into the sofa you're leaving me", [('Keep the sofa', "the sofa and I will grieve together", 5, 3, 0), ('Come for dinner', "every friday. I'm bringing my bass", 5, 3, 0)]),
        ("homeowner!! so who do I complain to about the hot water now. oh right. you. you're the landlord of yourself", [("I'm my own landlord", "be nice to yourself. fix your own boiler", 5, 3, 0), ('Housewarming saturday', "I'll bring the speaker. sorry neighbours", 5, 3, 0)]),
    ],
    ('partner', 'hit_first_home'): [
        ("we have keys. OUR keys. to OUR place. I keep putting them in the door just to feel it", [('Let me try', "it opens for you too. it's ours", 7, 4, 0), ("Don't break the lock", "I'm gentle with our lock", 6, 4, 0)]),
        ("first night in our own place. no landlord. no roommate. just us and too many boxes", [('Best night', "best night. pizza on the floor", 7, 4, 0), ('Unpack tomorrow', "unpack never. we live in boxes now", 6, 4, 0)]),
    ],
    ('mom', 'hit_first_home'): [
        ("my baby owns a HOME. I'm coming with a plant and yellow curtains. you can't stop me", [("I can't stop you", "nobody can. I'm on the bus", 6, 4, 0), ('Just the plant', "the curtains are already in my bag", 5, 3, 0)]),
        ("I drove past your new place three times. a neighbour asked if I was lost. I said no, my child owns that house", [('Mom 😭', "I'm going to go past again", 6, 4, 0), ('Come in next time!', "I will. with soup", 6, 3, 0)]),
    ],
    ('ex', 'noticed'): [
        ("saw you {what}. cool. cool cool cool. that's cool", [('Thanks, Riley-type person', "I'm happy for you. mostly", 2, 3, 0), ('Leave me on read', "leaving myself on read", 0, 4, 0)]),
        ("heard you {what}. I also did something. I bought a plant. we're both growing", [('Proud of the plant', "it's dying. but thanks", 2, 3, 0), ("That's nice for you", "it really isn't", 0, 3, 0)]),
        ("my friend says you {what}. I'm not jealous. I'm just texting you about it. at 2am", [('Go to sleep', "can't. thinking about your success", 1, 3, 0), ('Thanks I guess', "you guess. wow", 0, 3, 0)]),
    ],
}
# nudge_<milestone>_warm: the couple of years before a milestone's age (milestones.BY_AGE). Kind, offering
# help, never "you're behind". The first reply opens the screen to do it.
MILESTONE_LINES.update({
    ('mom', 'nudge_emergency_fund_warm'): [
        ("I'm not nagging. I'm offering. want to sit down together and work out a rainy-day pot? {left} would do it. I'll bring biscuits", [("Let's look at it", "biscuits and a budget. my favourite date", 3, 1, 0), ('Maybe next month', "the biscuits will wait. so will I", 1, 1, 0)]),
        ("I had nothing put away at your age and I was fine. but I'd have slept better. you're {left} from sleeping better", [('Show me my savings', "proud of you for even looking", 3, 1, 0), ('You did great, Mom', "I did ok. you'll do better", 2, 1, 0)]),
        ("little and often, baby. even $20 a week. one day you look up and there's {left} less to go", [('Starting today', "that's how it works. little and often", 3, 1, 0), ('$20 I can do', "then do $20. that's enough", 2, 1, 0)]),
    ],
    ('mom', 'nudge_debt_free_warm'): [
        ("want a trick? pay the smallest loan first. one gone feels so good you'll want the rest gone. {left} left", [('Show me the smallest', "that one. kill it. I'll cheer", 3, 1, 0), ('Thanks, Mom', "I learned the hard way so you don't have to", 2, 1, 0)]),
        ("no lecture. I just want you to have a life where every payday is yours. {left} and it is", [("Let's look at my loans", "one at a time. that's all", 3, 1, 0), ('One day', "one day. I'll be there with candles", 1, 1, 0)]),
        ("if the loans are keeping you up, call me. we'll make a plan. plans are less scary than numbers", [('Make a plan with me', "ok. we start with the one that bites hardest", 3, 2, 0), ("I'm ok, promise", "ok. door's always open", 2, 1, 0)]),
    ],
    ('bestie', 'nudge_first_investment_warm'): [
        ("no pressure but I started with like $50 in a fund and it's done more than I have all year. want me to show you what I did", [('Show me', "ok it's not complicated. that's the secret", 3, 1, 0), ('Later, Jordan', "offer stands. forever. I'm loyal", 1, 1, 0)]),
        ("the boring thing about investing is it works better the earlier you start. the fun thing is you don't have to do much", [('Start me off', "a little a month. let it cook", 3, 1, 0), ('Boring is fine', "boring is RICH, baby", 1, 1, 0)]),
        ("you know what's better than an emergency fund? an emergency fund AND money that grows. you've done the hard bit", [("Let's do the next bit", "proud of you. this is the easy part", 3, 1, 0), ('Hard bit done 💅', "the hardest. now let it work", 2, 1, 0)]),
    ],
    ('bestie', 'nudge_mom_freedom_warm'): [
        ("thinking about your mom on her feet all day. you're {left} from getting her off them. want to look at it together", [('Show me her plan', "a bit more a month and she's there", 3, 1, 0), ("I'm doing what I can", "I know. she knows too", 2, 1, 0)]),
        ("even a little more in her fund each payday adds up. your mom's going to cry so hard. good crying", [("Let's look", "this is the best thing you're doing, honestly", 3, 1, 0), ('She cries at adverts', "this will beat the adverts", 2, 1, 0)]),
        ("my aunt retired late and her knees never forgave her. your mom's {left} from never having that problem", [('Show me where she is', "she's so close", 3, 1, 0), ('Tell your aunt hi', "she says hi and buy a cushion", 1, 1, 0)]),
    ],
    ('roommate', 'nudge_first_home_warm'): [
        ("real talk: I'll miss you, but you'd love having your own place. you're {left} from the deposit. want me to look at listings with you", [('Look with me', "I'll judge every kitchen. it's my gift", 3, 1, 0), ("I'm happy here", "and I'm happy you're here. just saying", 2, 1, 0)]),
        ("I priced out what we pay in rent over a few years. we could've bought a boat. a small boat. you're {left} from your own walls", [('Show me homes', "no boats though. focus", 3, 1, 0), ('A boat sounds nice', "you'd get seasick. house", 1, 1, 0)]),
        ("you're the most 'own your own place' person I know. you put coasters under things. {left} more", [("Ok let's look", "coaster people deserve walls", 3, 1, 0), ('Coasters are normal', "coasters are homeowner energy", 1, 1, 0)]),
    ],
    ('partner', 'nudge_first_home_warm'): [
        ("can we make a plan for our own place? not today. just a plan. {left} and we'd have the deposit", [("Let's plan it", "I love a plan. I love you more", 4, 1, 0), ('Plan for next month', "next month then. I'll make a spreadsheet", 2, 1, 0)]),
        ("I don't care how small it is. I just want a door that's ours. we're {left} away", [('Show me what we can get', "small and ours. perfect", 4, 1, 0), ('A door that sticks', "our door can stick. it's ours", 2, 1, 0)]),
        ("if we each put a bit away every payday we'd get there faster than you think. {left}. together", [('Together', "team us. let's look", 4, 1, 0), ('Sounds like a plan', "it's THE plan", 3, 1, 0)]),
    ],
    ('mom', 'nudge_first_home_warm'): [
        ("I'm not pushing. I just want you to have somewhere nobody can put the rent up on you. {left} to a deposit", [('Show me what I can get', "look at you. so grown", 3, 1, 0), ('Renting is ok for now', "for now is fine. I'm only saying", 1, 1, 0)]),
        ("when you're ready, I'll help you look. I'm very good at finding damp. it's a gift. {left} more", [('Help me look', "I'm bringing my damp torch", 3, 1, 0), ('Not ready yet', "whenever you are, baby", 2, 1, 0)]),
        ("own place, own rules. no landlord saying no to your plant collection. you're {left} from it", [('Show me homes', "the plants are cheering", 3, 1, 0), ('My plants are fine', "your plants want a garden", 1, 1, 0)]),
    ],
})

for _batch in (MORE_LINES, LAST_LINES, MOM_FREEDOM_LINES, MILESTONE_LINES):
    for _key, _more in _batch.items():
        LINES[_key] = LINES.get(_key, []) + _more
