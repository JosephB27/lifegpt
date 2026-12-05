#!/usr/bin/env python3
"""
Score library search on 160 spoken-style questions. Run it before and after a ranking change or new embeddings.

  python3 data/eval_search.py        # top-1 / top-3 hit counts and ms per question
  python3 data/eval_search.py -v     # also list every question whose first result is not a good one

A hit = the entry title matches the regex next to the question. That is a lenient, hand-written judgement, so
compare runs with each other and read the -v list; the absolute number means little.
TUNE is for trying changes on. HELD is for checking afterwards that the change was not fitted to TUNE.
HARD describes the situation without the words of the title ("blood is spurting out of his leg"), which is
how people talk under stress and where keyword search has the least to go on. Its regexes are stricter.
"""
import re, sys, time

from search import FieldArchive

TUNE = [
    ("how do I purify creek water", r"purif|water treatment|boil|disinfect|safe drinking water"),
    ("how do I stop heavy bleeding", r"bleeding control|control.*bleeding|external bleeding|severe bleeding|deadly bleeding|tourniquet|bleeding and shock|^bleeding$|pressure dressing"),
    ("what do I do for a snake bite", r"snake ?bite"),
    ("how to treat a burn", r"\bburns?\b"),
    ("someone is not breathing what do I do", r"CPR|resuscitation|rescue breathing|airway|breathing"),
    ("how do I start a fire without matches", r"friction|flint|bow drill|fire.?(start|mak|build|craft)|(start|mak|build|light)\w* (a )?fire|fire by"),
    ("how do I build a shelter in the snow", r"snow (cave|shelter|trench)|quinzh|igloo|shelter"),
    ("what are the signs of hypothermia", r"hypothermia"),
    ("how do I treat a broken arm", r"fracture|splint|broken bone|sling"),
    ("can I drink sea water", r"seawater|sea water|water in sea|desalin"),
    ("how do I find north without a compass", r"navigat|direction|north|shadow"),
    ("what plants are safe to eat", r"edib|wild plants|plants? .*food|forag"),
    ("how do I treat diarrhea", r"diarrh|rehydration|dysentery"),
    ("how do I signal for help", r"signal(l)?ing .*(rescue|aircraft|survival)|distress|emergency signals|signals for rescue"),
    ("how long can you live without water", r"rule of threes|dehydrat|water (needs|requirement)|survival priorit"),
    ("what should I do in an earthquake", r"earthquake"),
    ("how do I make a splint", r"splint"),
    ("how do I treat heat stroke", r"heat ?stroke|heat.related|heat (injur|illness|exhaust)"),
    ("is it safe to eat this mushroom", r"mushroom"),
    ("how do you do CPR on a baby", r"CPR|resuscitation"),
    ("my friend is choking", r"chok|airway"),
    ("how do I store food without a fridge", r"preserv|drying|salting|curing|smoking|food storage|canning|cellar"),
    ("how to set a snare for rabbits", r"snare|trap"),
    ("what do I do if I get frostbite on my fingers", r"frostbite|cold injur"),
    ("how do I make a water filter", r"filter|filtration"),
    ("how do I treat an infected wound", r"wound|infection"),
    ("what is the dose of ibuprofen", r"ibuprofen"),
    ("how do I tie a bowline", r"bowline|knot"),
    ("radiation fallout what do I do", r"fallout|radiation|nuclear"),
    ("how do I deliver a baby", r"childbirth|labor|delivery|birth"),
]

HELD = [
    ("how do I treat a sprained ankle", r"sprain|ankle|musculoskeletal"),
    ("what do I do if someone has a seizure", r"seizure|epilep|convuls"),
    ("how do I know if water is safe to drink", r"water (quality|safety|purif|contamin)|drinking water|safe to drink|purif"),
    ("how do I treat a bee sting", r"sting|\bbees?\b|insect bite|anaphyla"),
    ("how do I make a fire in the rain", r"\bfires?\b|firecraft"),
    ("what do I do about a tick bite", r"\bticks?\b|lyme"),
    ("how do I treat shock", r"\bshock\b"),
    ("how do I catch fish without a rod", r"fish"),
    ("someone is having a heart attack", r"heart attack|myocardial|cardiac"),
    ("how do I make a tourniquet", r"tourniquet"),
    ("how can I tell if someone has a concussion", r"concussion|head injur|brain injur"),
    ("how do I clean a wound", r"wound"),
    ("how to treat a dog bite", r"\bbites?\b|rabies"),
    ("how do I keep warm at night without a sleeping bag", r"hypothermia|insulat|cold.weather|warm|shelter|\bbeds?\b|sleeping|clothing"),
    ("what do I do in a tornado", r"tornado"),
    ("how do I make soap", r"soap"),
    ("how do I grow potatoes", r"potato"),
    ("how to sharpen a knife", r"sharpen|knife|knives"),
    ("symptoms of dehydration", r"dehydrat"),
    ("how do I get water in the desert", r"desert|water (procure|collect|find|sourc)|solar still|finding water|water procurement"),
    ("how do I treat poison ivy", r"poison ivy|urushiol|poisonous plant|contact dermatitis"),
    ("what do I do if someone swallowed poison", r"poison"),
    ("how to cross a river safely", r"river|stream|water crossing|ford"),
    ("how do I treat a fever", r"fever"),
    ("how do I make a bow and arrow", r"\bbows?\b|arrow|archery|weapon"),
    ("how do I prevent blisters", r"blister|foot care|\bfeet\b"),
    ("what to do during a flood", r"flood"),
    ("how do I preserve meat", r"preserv|jerky|drying|smoking|curing|salting"),
    ("toothache what can I do", r"tooth|dental"),
    ("how do I treat an allergic reaction", r"allerg|anaphyla"),
]

HARD = [
    # first aid
    ("my friend fell through the ice and cannot stop shivering", r"hypothermia|cold.water immersion|cold injur|falling through ice|ice rescue"),
    ("blood is spurting out of his leg", r"bleeding|hemorrhag|haemorrhag|tourniquet|pressure dressing"),
    ("she got stung and now her throat is swelling shut", r"anaphyla|allergic|\bstings?\b"),
    ("he hit his head and now he is confused and throwing up", r"concussion|head injur|brain injur|head trauma|head wound"),
    ("the bone is sticking out through the skin", r"fracture|broken bone|splint"),
    ("the baby is coming right now and there is no doctor", r"childbirth|^birth$|breech|pregnancy and birth|stages of labor|emergency deliver|delivering a baby|preterm birth"),
    ("my lips are cracked and my pee is very dark", r"(?<!drying and )dehydration|oral rehydration|fluid (loss|replacement)"),
    ("a kid drank bleach", r"poisoning first aid|^poisoning$|poison control|bleach|caustic|corrosive"),
    ("there is something stuck in my eye", r"eye injur|eye.*first aid|first aid.*\beyes?\b|care of the eyes|foreign (bod|object).*eye"),
    ("his skin is hot and dry and he stopped sweating", r"heat ?stroke|heat.related|heat (injur|illness|exhaust|emergenc)|hypertherm"),
    ("my toes are white and numb after walking in the snow", r"frostbite|cold injur|trench foot|immersion foot|frostnip"),
    ("she passed out and fell on the floor", r"faint|syncope|recovery position|unresponsive|loss of consciousness"),
    ("crushing pain in the chest going down the left arm", r"heart attack|myocardial|chest pain|angina|cardiac (arrest|emergenc)"),
    ("one side of his face is drooping and his words are slurred", r"(?<!heat )\bstroke|\bTIA\b|cerebrovascular"),
    ("she is wheezing and cannot catch her breath and has no inhaler", r"asthma|shortness of breath|breathing (difficult|problem|emergenc)|respiratory (distress|emergenc)"),
    ("my diabetic friend is shaky sweaty and confused", r"hypoglyc|diabetic emergenc|blood sugar|insulin shock"),
    ("I stepped on a rusty nail", r"tetanus|puncture|wound care|open wounds|embedded object"),
    ("how do I close a deep cut when there are no stitches", r"wound (care|clos)|open wounds|sutur|(?<!pulmonary )lacerat|stitch"),
    ("red streaks are spreading up my arm from a cut", r"wound infection|infected wound|sepsis|cellulitis|lymphang|blood poisoning|wound care|open wounds"),
    ("his shoulder popped out of its socket", r"dislocat"),
    ("I rolled my foot and now it is swollen and purple", r"sprain|ankle|musculoskeletal"),
    ("how do I move someone who cannot walk", r"rescuing and transporting|(carry|carries|carrying|moving|transporting) (a |an |the )?(casualt|injured|victim|patient)|stretcher|casualty (movement|evacuation|transport)|patient (transport|movement)|lifting and moving|manual carries"),
    ("we pulled him out of the lake and he is not moving", r"drown|CPR|resuscitation|rescue breathing"),
    ("she took a whole bottle of pills", r"(?<!united states )drug overdose|poisoning first aid|^poisoning$|poison control"),
    ("itchy rash after touching a vine with three leaves", r"poison ivy|urushiol|contact dermatitis|poisonous plant|poison oak"),
    ("something bit me in the woodpile and the skin is turning black", r"spider(?! web| mite| lily)|recluse|bites and stings|necrosis$"),
    ("I got stung by something while swimming in the ocean", r"jellyfish|marine (first aid|life|sting|animal|envenom)|venomous fish|dangerous marine|stingray|sea urchin"),
    ("a worm thing is stuck to my leg sucking blood", r"leech"),
    ("my skin is red and peeling after a day in the sun", r"sunburn|sun (exposure|protection|safety)"),
    ("drain cleaner splashed in her eyes", r"eye injur|eye.*first aid|first aid.*\beyes?\b|care of the eyes|chemical (burn|injur|splash)"),
    ("he touched a live wire and is not moving", r"electrocution|electric(al)? (shock|injur|burn)|CPR|resuscitation"),
    ("my eye is pink and crusted shut", r"conjunctiv|pink ?eye|eye infection"),
    ("I have not been able to poop for a week", r"constipat"),
    ("I ate bad chicken and cannot stop throwing up", r"food poisoning|foodborne|food.borne|vomit|gastroenteritis|salmonell"),
    ("my kid's head is full of tiny bugs", r"\blice\b|\blouse\b|pediculosis"),
    ("the skin between my toes is itchy and cracked", r"athlete's foot|tinea|foot (care|hygiene|problems)|fungal (skin|infection)"),
    ("he cannot stop shaking and breathing fast after the crash but he is not hurt", r"panic|psychological first aid|stress reaction|acute stress|hyperventilat|anxiety attack|psychological shock"),
    ("my friend says he does not want to live anymore", r"suicid"),
    ("a pregnant woman is bleeding", r"miscarriage|obstetric|antepartum|placent|pregnancy (complication|emergenc)|bleeding (in|during) pregnancy|postpartum h"),
    ("what can I feed a newborn if there is no formula", r"(infant|baby) formula(?! scandal)|breastfeeding(?! and alcohol)|infant (feeding|nutrition)|feeding (infants|babies)|wet nurs"),
    ("how do I pull out a rotten tooth", r"dental (emergenc|extract|trauma)|toothache|tooth (extract|decay)"),
    ("a fish hook is stuck in my thumb", r"fish.?hook|embedded object|impaled"),
    ("what do I use to clean a knife before cutting into skin", r"sterili[sz]ation(?! \(perm)|antiseptic|disinfectant|\bsterile"),
    ("he was bitten by a raccoon that was acting strange", r"rabies|animal bite"),
    ("my hands will not stop cramping and I feel dizzy working in the heat", r"heat (cramp|exhaust|injur|illness|emergenc)|heat.related|heat ?stroke"),
    ("I cannot see after a whole day on the glacier and my eyes feel full of sand", r"snow ?blind"),
    ("I came up from a deep dive too fast and my joints ache", r"decompression"),
    ("the sea is dragging me away from the beach", r"rip current|water safety"),
    ("how do I lay someone down who is breathing but will not wake up", r"recovery position|unconscious (casualt|person|patient|victim)|unresponsive"),
    ("my child has had watery stools all day what should they drink", r"diarrh|rehydration"),
    # water and food
    ("how do I make pond water drinkable", r"purif|water treatment|boiling|disinfect|drinking water|filtration|water filter|safe water"),
    ("how do I get the salt out of ocean water", r"desalin|distill|solar still|seawater|sea water"),
    ("how do I catch rain for drinking", r"rainwater|rain (barrel|catch|collect|harvest)|water (collect|harvest|catch|procure)"),
    ("where do I look for water in dry country", r"desert water|water.*desert|water (procure|collect|find|sourc)|finding water|solar still|emergency water"),
    ("which bugs can I eat", r"eating insects|entomophag|edible (insect|bug|grub)|insects as food"),
    ("how do I keep meat from going bad with no electricity", r"preserv|jerky|drying|smoking|\bcuring\b|salting|food storage|pemmican"),
    ("how do I turn acorns into food", r"acorn|edible wild plants: oak"),
    ("what should I eat so my gums stop bleeding on a long trip", r"scurvy|vitamin c|ascorb"),
    ("how do I bake when there is no yeast", r"sourdough|bannock|flatbread|hardtack|leaven|soda bread|quick bread|bread making|baking (powder|soda)|unleavened|tortilla|chapati|damper|no-knead"),
    ("how do I cut up a deer I just shot", r"butcher(?!ing chickens)|\bskinning and|venison|dressing (game|a deer|an animal)"),
    ("how do I get the feathers off a hen", r"butchering chickens|poultry|birds for food"),
    ("how do I turn an animal skin into something I can wear", r"\btanning(?! lotion)|animal skins|buckskin|rawhide|leather(?! oak| fern| armour)"),
    ("how do I keep bears out of my food at camp", r"bear canister|bear.(proof|resist)|^bear$|black bear|brown bear"),
    ("the power has been out for two days is the food in the freezer still good", r"power outage|food safety|blackout|refrigerat|freezer|power failure"),
    ("how do I catch small animals for food with wire", r"snare|\btraps?\b(?! \(plumb)|trapping"),
    ("how do I get fish with just a sharp stick", r"\bspears?\b|spearfish|primitive fishing|survival fishing|fishing (without|in survival)"),
    ("how do I keep seeds for next year's garden", r"seed (saving|storage|bank)|saving seeds|storing seeds"),
    ("how do I turn kitchen scraps into soil", r"compost(?!ing toilet| toilet)|vermicompost"),
    ("how do I get milk from a goat", r"domestic goat|milking|dairy goat|nubian goat|goat (farming|husbandry|keeping)|^capra"),
    ("how do I know if a strange plant will make me sick", r"\bedibility|plant safety|poisonous plants|testing wild"),
    # fire, shelter, travel
    ("all the wood is soaked how do I get it burning", r"wet weather|fire.?(start|mak|build|craft|light)|(start|mak|build|light)\w* (a )?fire|tinder|kindling|firecraft"),
    ("how do I light tinder with a magnifying glass", r"fire.?(start|mak|build|craft|light)|(start|mak|build|light)\w* (a )?fire|firecraft|\blens\b|solar ignition|primitive fire|fire without"),
    ("how do I rub sticks together to get a flame", r"friction|bow drill|hand drill|primitive fire|fire.?(start|mak|build|craft)|(start|mak|build|light)\w* (a )?fire|firecraft|fire plough|fire plow"),
    ("where do I sleep tonight if I have no tent", r"shelter(?!.in.place| cluster)|bivouac|lean.to|debris hut|open sky|without a tent"),
    ("how do I stay alive overnight in a car stuck in a blizzard", r"^blizzard$|cold weather survival|winter storm|maintaining body warmth"),
    ("which way is south at night", r"without a compass|finding (direction|south|north)|direction finding|southern cross|north star|pole star|polaris|celestial (navigation|poles)|night navigation"),
    ("I am lost in the woods and it is getting dark", r"\blost\b|wilderness survival|survival (basics|priorit|planning)|will to survive"),
    ("what do the clouds say about tomorrow's weather", r"weather (sign|forecast|predict)|reading clouds|^clouds$|air masses"),
    ("what knot joins two ropes together", r"knot|\bbends?\b(?! light)|sheet bend|splic"),
    ("how do I make string from plants", r"cordage|making rope|rope.?making|plant fib(er|re)"),
    ("how do I get across fast moving water on foot", r"crossing (rapids|rivers|streams|water)|(river|stream|water) crossing|\bfording\b|dangers in rivers"),
    ("how do I build a boat from logs", r"\brafts?\b|boat.?building|flotation|dugout|canoe"),
    ("how do I dig a toilet outdoors", r"latrine|cathole|human waste|outhouse|privy|emergency sanitation|^sanitation$|(bucket|dry|compost\w*|pit) toilet|arborloo|treebog"),
    ("how do I make light at night with no electricity", r"candlemaking|^candles?$|oil lamp|kerosene lamp|^lantern$|^lighting$|fire and lighting|rushlight"),
    ("how do I wash clothes without a machine", r"laundry|wash.cloth|washing clothes"),
    # disasters and threats
    ("the ground is shaking what do I do", r"earthquake safety|safer in an earthquake|against earthquakes|^earthquakes?$|tectonic hazards"),
    ("there is a funnel cloud coming toward us", r"tornado (prepared|warning|safety)|^tornado(es)?$"),
    ("the river is rising fast near my house", r"flash flood|^floods?$|urban flooding|flood (safety|prepared|surviv|emergenc)"),
    ("the sea suddenly pulled way back from the beach", r"against earthquakes, tsunamis|^(mega)?tsunamis?$|tsunami (warning|safety|prepared|evacu)|tectonic hazards|indian ocean earthquake and tsunami$"),
    ("thunder is right on top of us and we are out in the open", r"lightning (injur|strike|safety)|^lightning$|^thunderstorms?$|static electricity and lightning"),
    ("the forest is burning and the flames are coming toward us", r"wildfire emergency|^wildfires?$|wildfire (safety|surviv|prepared|evacu)|forest fire|wildland fire"),
    ("ash is falling from the mountain", r"volcanic (ash|eruption)|ashfall|^volcano(es)?$|volcanoes and volcanic|tectonic hazards"),
    ("I am caught in sliding snow on a mountain", r"avalanche(?! control)"),
    ("I saw a bright flash and a mushroom cloud far away", r"nuclear (attack|explosion|blast|detonation|weapon|war|emergenc)|fallout|radiation (emergenc|sickness|exposure)|penetrating radiation|nuclear casualty|radiological"),
    ("everyone has a headache and feels sleepy with the generator running inside", r"carbon monoxide"),
    ("a bear is walking toward me", r"^bear$|black bear|brown bear|grizzly|polar bear|human.wildlife conflict|bear (attack|safety|encounter)"),
    ("how do I seal a room against poison gas outside", r"shelter.in.place|chemical (agent|attack|weapon|warfare|emergenc)|gas attack|CBRN|\bNBC\b|hazardous material"),
    ("how do I call for help when there is no cell service", r"signal(l)?ing|distress signal|emergency signals|emergency communicat|\bSOS\b|morse|radio communicat|audio signals"),
    ("how do I charge my phone when the grid is down", r"^solar power$|solar power generator|solar (panel|charg|cell$|photovolt)|rechargeable batter|power bank|off.grid|hand.?crank|emergency power"),
    ("what do I do with someone who has died when nobody is coming", r"dead bod|corpse|burial|deceased|cadaver|management of the dead"),
]


if __name__ == "__main__":
    fa = FieldArchive()
    if "--keyword-only" in sys.argv:
        fa.vecs = None
    print("vectors:", "on" if fa.vecs is not None else "off (keyword only)")
    for name, qs in (("tune", TUNE), ("held", HELD), ("hard", HARD)):
        top1 = top3 = 0
        misses = []
        t = time.perf_counter()
        for q, pat in qs:
            ok = [bool(re.search(pat, h["title"], re.I)) for h in fa.search(q)]
            top1 += ok[:1] == [True]
            top3 += any(ok)
            if ok[:1] != [True]:
                misses.append(f"    {'top-3' if any(ok) else 'MISS '}  {q}")
        ms = (time.perf_counter() - t) * 1000 / len(qs)
        print(f"{name}: top-1 {top1}/{len(qs)}  top-3 {top3}/{len(qs)}  {ms:.0f} ms/question")
        if "-v" in sys.argv:
            print("\n".join(misses))
