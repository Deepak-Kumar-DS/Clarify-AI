"""Seed data: real curriculum content, placement test, shop, groups, demo fixtures.

Demo fixtures are clearly flagged is_demo=True and excluded from "live"
global statistics unless INCLUDE_DEMO_DATA=true. They exist so leaderboards,
rankings and geography can be tested before real learners arrive.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .config import settings
from .models import (
    CoinLedger, Group, Lesson, LessonProgress, Post, ShopItem, SpeakingSession, User,
)
from .security import hash_password

# --------------------------------------------------------------------------
# Stage catalogue (10 configurable stages)
# --------------------------------------------------------------------------
STAGES = [
    {"id": 1, "name": "Absolute Beginner / ABC Starter", "short": "ABC Starter",
     "desc": "Alphabet, phonics, greetings and your very first words."},
    {"id": 2, "name": "First English", "short": "First English",
     "desc": "Basic vocabulary and short everyday expressions."},
    {"id": 3, "name": "Sentence Builder", "short": "Sentence Builder",
     "desc": "Sentence patterns, introductions and simple questions."},
    {"id": 4, "name": "Daily English", "short": "Daily English",
     "desc": "Everyday conversations and practical phrases."},
    {"id": 5, "name": "Grammar Master", "short": "Grammar Master",
     "desc": "Tenses, sentence structure and grammar foundations."},
    {"id": 6, "name": "Speaking Pro", "short": "Speaking Pro",
     "desc": "Guided conversations and fluency practice."},
    {"id": 7, "name": "Confident Speaker", "short": "Confident Speaker",
     "desc": "Longer responses, listening and spontaneous speaking."},
    {"id": 8, "name": "Professional English", "short": "Professional",
     "desc": "Workplace, interview, presentation and email English."},
    {"id": 9, "name": "Advanced English", "short": "Advanced",
     "desc": "Nuanced vocabulary, complex discussion and debate."},
    {"id": 10, "name": "Fluent Master", "short": "Fluent Master",
     "desc": "Sustained conversations and critical discussion."},
]

PLACEMENT_QUESTIONS = [
    {"q": "Choose the correct greeting in the morning:", "options": ["Good night", "Good morning", "Goodbye", "See you"], "answer": 1},
    {"q": "Complete: My name ___ Ravi.", "options": ["is", "am", "are", "be"], "answer": 0},
    {"q": "What is the plural of 'book'?", "options": ["bookes", "books", "bookies", "book"], "answer": 1},
    {"q": "Choose the correct sentence:", "options": ["He don't like tea.", "He doesn't like tea.", "He not like tea.", "He doesn't likes tea."], "answer": 1},
    {"q": "Complete: I ___ from India.", "options": ["is", "are", "am", "be"], "answer": 2},
    {"q": "Which word is a verb?", "options": ["table", "quickly", "run", "blue"], "answer": 2},
    {"q": "Choose the correct past tense of 'go':", "options": ["goed", "gone", "went", "going"], "answer": 2},
    {"q": "Complete: She ___ to school every day.", "options": ["go", "goes", "going", "gone"], "answer": 1},
]

# --------------------------------------------------------------------------
# Lesson helpers
# --------------------------------------------------------------------------
def T(h, b):  return {"type": "text", "heading": h, "body": b}
def V(items): return {"type": "vocab", "items": items}   # {"w","m","ex"}
def X(b):     return {"type": "tip", "body": b}
def E(inst, items): return {"type": "exercise", "instruction": inst, "items": items}  # {"p","a"}

def Q(q, options, answer, explain): return {"q": q, "options": options, "answer": answer, "explain": explain}

def L(stage, chapter, order, title, objective, sections, quiz):
    return dict(stage=stage, chapter=chapter, sort_order=order, title=title,
                objective=objective, sections=sections, quiz=quiz)

LESSONS = [
    # ---------------- Stage 1: Absolute Beginner --------------------------
    L(1, 1, 1, "Meet the Alphabet",
      "Recognise and name all 26 letters of the English alphabet.",
      [T("Why the alphabet matters",
         "English has 26 letters. Every word you will ever speak or write is built from them. "
         "Learn their names first — pronunciation comes next."),
       V([{"w": "A B C", "m": "first three letters", "ex": "A, B, C — say them out loud!"},
          {"w": "X Y Z", "m": "last three letters", "ex": "X, Y, Z — you made it to the end!"},
          {"w": "letter", "m": "one symbol of the alphabet", "ex": "'B' is a letter."}]),
       X("Say the alphabet aloud twice today. Cover the list and try to recall the letters in order."),
       E("Say the letter that comes after:", [
           {"p": "C", "a": "D"}, {"p": "M", "a": "N"}, {"p": "Q(", "a": "R"}, {"p": "W", "a": "X"}])],
      [Q("How many letters are in the English alphabet?", ["24", "26", "28", "30"], 1,
         "English has 26 letters."),
       Q("Which letter comes right after 'F'?", ["E", "G", "H", "I"], 1,
         "Order: ... E, F, G, H ..."),
       Q("Which is NOT a letter of the alphabet?", ["J", "Q(", "Z", "1"], 3,
         "'1' is a number, not a letter."),
       Q("What is the last letter of the alphabet?", ["X", "Y", "Z", "W"], 2,
         "The alphabet ends with Z.")]),

    L(1, 1, 2, "Letter Sounds & Phonics",
      "Distinguish vowel and consonant sounds and read simple letter sounds.",
      [T("Vowels and consonants",
         "The vowels are A, E, I, O, U — they make the 'open' sounds in words. "
         "All other letters are consonants. In words like 'cat' and 'dog', listen for how the "
         "vowel sits in the middle."),
       V([{"w": "vowel", "m": "A, E, I, O, U", "ex": "Apple starts with a vowel sound."},
          {"w": "consonant", "m": "any non-vowel letter", "ex": "B, C, D are consonants."},
          {"w": "sound", "m": "what you hear when you say a letter", "ex": "The letter S makes the sound /s/."}]),
       X("Phonics tip: say each letter with its sound, not just its name — 'buh', 'kuh', 'duh'."),
       E("Say whether each letter is a vowel or a consonant:", [
           {"p": "E", "a": "vowel"}, {"p": "T", "a": "consonant"},
           {"p": "O", "a": "vowel"}, {"p": "R", "a": "consonant"}])],
      [Q("Which group contains ONLY vowels?", ["A, E, I", "B, C, D", "X, Y, Z", "M, N, O"], 0,
         "Vowels are A, E, I, O, U."),
       Q("Which letter is a consonant?", ["U", "I", "T", "O"], 2,
         "T is not a vowel, so it is a consonant."),
       Q("'Cat' contains which vowel?", ["E", "A", "I", "U"], 1,
         "C-A-T — the vowel is A."),
       Q("How many vowels are there?", ["4", "5", "6", "7"], 1,
         "A, E, I, O, U = five vowels.")]),

    L(1, 1, 3, "First Greetings",
      "Greet people at different times of day and respond naturally.",
      [T("Saying hello",
         "Greetings change with the time of day. 'Hi' is casual and friendly; "
         "'Good morning' is polite and safe in almost any situation."),
       V([{"w": "Hello / Hi", "m": "anytime greeting", "ex": "Hello! How are you?"},
          {"w": "Good morning", "m": "before noon", "ex": "Good morning, teacher!"},
          {"w": "Good afternoon", "m": "12pm – 5pm", "ex": "Good afternoon, everyone."},
          {"w": "Good evening", "m": "after dark", "ex": "Good evening, sir."}]),
       X("Greeting tip: smile when you greet — your voice sounds warmer automatically."),
       E("Give the correct greeting for:", [
           {"p": "7 a.m.", "a": "Good morning"},
           {"p": "9 p.m.", "a": "Good evening"},
           {"p": "a casual friend", "a": "Hi!"}])],
      [Q("It is 8 a.m. What do you say?", ["Good night", "Good morning", "Goodbye", "Good evening"], 1,
         "Morning greetings run from waking until noon."),
       Q("'Good night' is used when...", ["you meet someone", "you leave or sleep", "you eat", "you wake up"], 1,
         "Good night is for leaving or going to bed."),
       Q("Which greeting is most casual?", ["Good afternoon", "Hi", "Good evening", "Good morning"], 1,
         "'Hi' is the most informal."),
       Q("Reply to 'How are you?' — pick the natural answer:", ["I am fine, thank you.", "Goodbye.", "Good morning.", "Yes."], 0,
         "A standard friendly reply.")]),

    L(1, 1, 4, "Introducing Yourself",
      "Tell someone your name and ask for theirs.",
      [T("Your first introduction",
         "Two building blocks: 'My name is ...' and 'What is your name?' "
         "That exchange opens almost every conversation in English."),
       V([{"w": "My name is ...", "m": "state your name", "ex": "My name is Deepak."},
          {"w": "What is your name?", "m": "ask for a name", "ex": "What is your name?"},
          {"w": "Nice to meet you", "m": "polite after introductions", "ex": "Nice to meet you, Priya!"}]),
       X("Many learners say 'Myself Deepak'. In English, say 'My name is Deepak' or 'I am Deepak'."),
       E("Complete the conversation:", [
           {"p": "A: My name is Ana. ___?", "a": "What is your name?"},
           {"p": "B: My name is Ravi. Nice to ___ you!", "a": "meet"}])],
      [Q("How do you ask someone's name?", ["What you name?", "What is your name?", "How name you?", "You name what?"], 1,
         "'What is your name?' is correct and polite."),
       Q("Which introduction is correct?", ["Myself Ravi.", "I name Ravi.", "My name is Ravi.", "Me is Ravi."], 2,
         "'My name is ...' is the standard form."),
       Q("After introductions you say:", ["Goodbye", "Nice to meet you", "Good night", "I am sorry"], 1,
         "'Nice to meet you' follows an introduction."),
       Q("'I am Priya' means...", ["I am hungry", "My name is Priya", "I am tired", "Where is Priya?"], 1,
         "It states who you are.")]),

    L(1, 1, 5, "Yes, No and Basic Responses",
      "Agree, refuse and respond with correct short answers.",
      [T("Short answers",
         "English speakers often answer briefly: 'Yes, I do.' / 'No, he doesn't.' "
         "Full sentences come later — short answers sound natural right away."),
       V([{"w": "Yes", "m": "positive response", "ex": "Yes, I like it."},
          {"w": "No", "m": "negative response", "ex": "No, thank you."},
          {"w": "Of course", "m": "strong yes", "ex": "Of course I can help!"}]),
       X("Refusing politely: always add 'thank you' — 'No, thank you.'"),
       E("Answer briefly:", [
           {"p": "Do you like tea?", "a": "Yes, I do. / No, I don't."},
           {"p": "Is she your teacher?", "a": "Yes, she is."},
           {"p": "Can you help me?", "a": "Yes, of course."}])],
      [Q("'Do you like coffee?' — natural short answer:", ["Yes, I like.", "Yes, I do.", "Yes, it is.", "Yes, me."], 1,
         "Short answers repeat the auxiliary: 'Yes, I do.'"),
       Q("Politely refuse an offer:", ["No!", "I don't want.", "No, thank you.", "Go away."], 2,
         "Politeness matters: 'No, thank you.'"),
       Q("'Is he your brother?' — answer:", ["Yes, he is.", "Yes, he does.", "Yes, she is.", "Yes, it is."], 0,
         "'Is he ...' → 'Yes, he is.'"),
       Q("Which expresses strong agreement?", ["Maybe", "Of course", "No", "Sorry"], 1,
         "'Of course' = definitely yes.")]),

    L(1, 1, 6, "Numbers 1–10 and Colours",
      "Count from 1 to 10 and name basic colours.",
      [T("Counting",
         "Numbers are your first power tool: prices, ages, phone numbers, time. "
         "Say them in pairs — one, two — until they feel automatic."),
       V([{"w": "one–ten", "m": "1 to 10", "ex": "one, two, three ... ten"},
          {"w": "colour", "m": "what you see (US: color)", "ex": "The sky is blue."},
          {"w": "How much?", "m": "asking price", "ex": "How much is this?"}]),
       X("Numbers tip: 'three' and 'seven' are the trickiest — repeat them slowly: TH-ree, SEV-en."),
       E("Write the number word:", [
           {"p": "5", "a": "five"}, {"p": "8", "a": "eight"}, {"p": "10", "a": "ten"}])],
      [Q("What comes after 'nine'?", ["eight", "ten", "eleven", "seven"], 1,
         "8, 9, 10 — nine is followed by ten."),
       Q("Which is a colour?", ["table", "blue", "run", "happy"], 1,
         "Blue describes a colour."),
       Q("'How much is it?' asks about...", ["price", "time", "age", "weight — also price"], 0,
         "It asks the price of something."),
       Q("The number 3 is written:", ["three", "thirty", "third", "tree"], 0,
         "3 = three; 30 = thirty; 3rd = third.")]),

    # ---------------- Stage 2: First English ------------------------------
    L(2, 1, 1, "Family and People Words",
      "Name family members and talk about your family simply.",
      [T("Your family in English",
         "Start with the people closest to you. Possessives ('my', 'your') do the heavy lifting: "
         "'This is my brother.'"),
       V([{"w": "father / mother", "m": "dad / mom", "ex": "My father is a teacher."},
          {"w": "brother / sister", "m": "siblings", "ex": "I have one sister."},
          {"w": "son / daughter", "m": "your child", "ex": "She has a son."},
          {"w": "grandfather / grandmother", "m": "parents of your parents", "ex": "My grandmother tells great stories."}]),
       X("Family tip: 'uncle' covers your parents' brothers AND your aunt's husband — context tells which."),
       E("Match the word to its meaning:", [
           {"p": "sibling", "a": "brother or sister"},
           {"p": "aunt", "a": "your parent's sister"},
           {"p": "cousin", "a": "your uncle's or aunt's child"}])],
      [Q("Your mother's mother is your...", ["aunt", "grandmother", "sister", "cousin"], 1,
         "Two generations up = grandmother."),
       Q("'Sibling' means...", ["parent", "brother or sister", "cousin", "friend"], 1,
         "Sibling = brother or sister."),
       Q("Which is correct?", ["This my brother.", "This is my brother.", "This are my brother.", "This brother my."], 1,
         "'This is my brother.' — subject + verb + possessive."),
       Q("Your father's brother is your...", ["uncle", "aunt", "grandfather", "nephew"], 0,
         "Father's brother = uncle.")]),

    L(2, 1, 2, "Things Around You",
      "Name common objects at home and use 'there is / there are'.",
      [T("Your world, in words",
         "Label what you see at home: table, chair, door, window. Then use "
         "'There is a ...' (one) and 'There are ...' (many)."),
       V([{"w": "table / chair", "m": "furniture", "ex": "The book is on the table."},
          {"w": "door / window", "m": "parts of a room", "ex": "Please close the window."},
          {"w": "there is / there are", "m": "saying something exists", "ex": "There are two chairs."}]),
       X("Prepositions to pair with objects: ON the table, IN the box, UNDER the chair."),
       E("Choose 'is' or 'are':", [
           {"p": "There ___ a book on the table.", "a": "is"},
           {"p": "There ___ four windows in the room.", "a": "are"},
           {"p": "The keys are ___ the box.", "a": "in"}])],
      [Q("'There ___ a cat under the chair.'", ["are", "is", "be", "am"], 1,
         "'A cat' is singular → 'There is'."),
       Q("Where is the book if it is 'on the table'?", ["inside the table", "above the table's surface", "under the table", "behind the table"], 1,
         "'On' = touching the surface."),
       Q("Which is a window?", ["a thing you look through", "a thing you sit on", "a thing you eat from", "a thing you wear"], 0,
         "Windows let light in and let you see out."),
       Q("'There ___ two doors.'", ["is", "are", "am", "be"], 1,
         "'Two doors' is plural → 'are'.")]),

    L(2, 1, 3, "Polite Words: Please, Thank You, Sorry",
      "Use the three magic words naturally in daily situations.",
      [T("Politeness opens doors",
         "English small talk runs on please, thank you and sorry. Using them correctly "
         "makes even beginner sentences sound warm and natural."),
       V([{"w": "Please", "m": "make a request polite", "ex": "Please pass the salt."},
          {"w": "Thank you", "m": "show gratitude", "ex": "Thank you for your help."},
          {"w": "Sorry / Excuse me", "m": "apologise / get attention", "ex": "Sorry, I am late."}]),
       X("'Sorry' apologises for a mistake; 'Excuse me' is for squeezing past or getting attention."),
       E("Choose the polite word:", [
           {"p": "___, can you help me?", "a": "Please"},
           {"p": "Someone helps you: '___ you!'", "a": "Thank"},
           {"p": "You bump into someone: '___ me!'", "a": "Sorry / Excuse"}])],
      [Q("You want the salt. What do you say?", ["Give salt.", "Please pass the salt.", "Salt now.", "I want salt — fast."], 1,
         "'Please' makes a request polite."),
       Q("'Excuse me' is used to...", ["apologise deeply", "get attention politely", "say goodbye", "thank someone"], 1,
         "It politely interrupts or attracts attention."),
       Q("Someone says 'Thank you'. You reply:", ["Sorry", "No thank you", "You're welcome", "Goodbye"], 2,
         "'You're welcome' is the standard reply."),
       Q("Which is an apology?", ["Thank you", "Sorry", "Please", "Welcome"], 1,
         "'Sorry' apologises.")]),

    L(2, 1, 4, "Asking Very Simple Questions",
      "Ask what, where and who questions with correct word order.",
      [T("Question words",
         "What (things), Where (place), Who (people), When (time). "
         "Word order in questions: question word + helper + subject + verb."),
       V([{"w": "What is this?", "m": "ask about a thing", "ex": "What is this? It is a pen."},
          {"w": "Where is ...?", "m": "ask about place", "ex": "Where is the station?"},
          {"w": "Who is that?", "m": "ask about a person", "ex": "Who is that woman?"}]),
       X("Remember: statements flip the helper. 'You are' → 'Are you ...?'"),
       E("Put the words in order:", [
           {"p": "is / where / station / the", "a": "Where is the station?"},
           {"p": "you / are / how / old", "a": "How old are you?"},
           {"p": "this / what / is", "a": "What is this?"}])],
      [Q("Correct question order:", ["Where station the is?", "Where is the station?", "The station where is?", "Is where the station?"], 1,
         "Question word + verb + subject."),
       Q("'Who' asks about...", ["a place", "a thing", "a person", "a time"], 2,
         "Who = which person."),
       Q("'Are you a student?' is a ...", ["statement", "yes/no question", "command", "greeting"], 1,
         "It starts with the helper verb → yes/no question."),
       Q("Ask about someone's age:", ["What you age?", "How old are you?", "Where are you?", "Who are you?"], 1,
         "'How old are you?' is the standard question.")]),

    # ---------------- Stage 3: Sentence Builder ---------------------------
    L(3, 1, 1, "Subject + Verb + Object",
      "Build clear sentences using the S + V + O pattern.",
      [T("The backbone of English",
         "Most English sentences follow: who (subject) + does (verb) + what (object). "
         "'Ravi eats mangoes.' Change any part and the meaning changes."),
       V([{"w": "subject", "m": "who does the action", "ex": "The cat ..."},
          {"w": "verb", "m": "the action", "ex": "... sleeps ..."},
          {"w": "object", "m": "who or what receives it", "ex": "... on the mat."}]),
       X("Invert for questions: 'Ravi eats mangoes' → 'Does Ravi eat mangoes?'"),
       E("Label each part:", [
           {"p": "Mina reads books.", "a": "S=Mina, V=reads, O=books"},
           {"p": "They play cricket.", "a": "S=They, V=play, O=cricket"}])],
      [Q("In 'She writes letters', what is the subject?", ["letters", "writes", "she", "the"], 2,
         "The subject is who performs the action."),
       Q("Which sentence has correct order?", ["Eats Ravi mangoes.", "Ravi eats mangoes.", "Mangoes Ravi eats.", "Ravi mangoes eats."], 1,
         "Standard order: subject + verb + object."),
       Q("The verb in 'We watch movies' is...", ["we", "watch", "movies", "watch movies"], 1,
         "'Watch' is the action."),
       Q("A sentence must contain at least...", ["an object", "a verb", "an adjective", "a comma"], 1,
         "Every sentence needs a verb (the action/state).")]),

    L(3, 1, 2, "Making Yes/No and Wh- Questions",
      "Turn statements into questions using helpers.",
      [T("From statement to question",
         "Yes/no questions start with the helper (do/does/is/are/can). "
         "Wh- questions start with the question word, then the helper."),
       V([{"w": "Do / Does", "m": "question helpers for verbs", "ex": "Do you play? Does he play?"},
          {"w": "Can", "m": "asking ability or permission", "ex": "Can you swim?"},
          {"w": "Why / When", "m": "reason / time questions", "ex": "Why are you late?"}]),
       X("'Does' pairs with he/she/it — and the main verb loses its -s: 'Does she like tea?'"),
       E("Make it a question:", [
           {"p": "You like coffee. → ___?", "a": "Do you like coffee?"},
           {"p": "He works here. → ___?", "a": "Does he work here?"},
           {"p": "They are ready. → ___?", "a": "Are they ready?"}])],
      [Q("Question form of 'She speaks French':", ["Do she speaks French?", "Does she speak French?", "Is she speaks French?", "She does speak French?"], 1,
         "Does + she + base verb."),
       Q("___ you swim?", ["Do", "Does", "Is", "Are"], 0,
         "'You' pairs with 'Do'."),
       Q("Ask about a reason with:", ["What", "Where", "Why", "Who"], 2,
         "'Why' asks for a reason."),
       Q("'Can I sit here?' asks for...", ["permission", "a price", "directions", "time"], 0,
         "'Can I ...?' politely asks permission.")]),

    L(3, 1, 3, "Negatives and Plurals",
      "Make negative sentences and plural nouns correctly.",
      [T("Saying no, and saying more than one",
         "Negatives add 'not' to the helper: 'I do not (don't) know.' "
         "Most plurals add -s: book → books; some change: child → children."),
       V([{"w": "don't / doesn't", "m": "do not / does not", "ex": "I don't know."},
          {"w": "-s / -es", "m": "plural ending", "ex": "box → boxes"},
          {"w": "irregular plural", "m": "special forms", "ex": "child → children, man → men"}]),
       X("After 'doesn't', the verb has no -s: 'He doesn't go', never 'doesn't goes'."),
       E("Make it negative or plural:", [
           {"p": "I like it. → I ___ like it.", "a": "don't"},
           {"p": "He knows. → He ___ know.", "a": "doesn't"},
           {"p": "box (plural)", "a": "boxes"}])],
      [Q("Negative of 'They play':", ["They not play.", "They don't play.", "They doesn't play.", "They aren't play."], 1,
         "'They' + don't + base verb."),
       Q("Plural of 'child':", ["childs", "childes", "children", "childrens"], 2,
         "'Child' is irregular → children."),
       Q("'She doesn't ___ here.'", ["works", "work", "working", "worked"], 1,
         "After 'doesn't' use the base verb."),
       Q("Plural of 'bus':", ["bus", "buses", "busies", "bus's"], 1,
         "Words ending in -s add -es: buses.")]),

    # ---------------- Stage 4: Daily English ------------------------------
    L(4, 2, 1, "At the Café",
      "Order food and drinks politely in a café.",
      [T("Real conversation: ordering",
         "A café dialogue has three beats: greet, order, pay. "
         "Learn the chunks — 'I'd like ...' is more natural than 'I want ...'."),
       V([{"w": "I'd like ...", "m": "polite 'I want'", "ex": "I'd like a cup of tea, please."},
          {"w": "The bill, please", "m": "ask to pay", "ex": "Could we have the bill, please?"},
          {"w": "for here / to go", "m": "eat in or take away", "ex": "To go, please."}]),
       X("In cafés, 'Could I have ...?' always works — memorise it as one chunk."),
       E("Role-play lines — say them aloud:", [
           {"p": "Greet the waiter:", "a": "Good evening! Could I see the menu, please?"},
           {"p": "Order:", "a": "I'd like a coffee and a sandwich, please."},
           {"p": "Ask to pay:", "a": "The bill, please. Thank you!"}])],
      [Q("Most polite way to order:", ["Give me coffee.", "I'd like a coffee, please.", "Coffee now.", "I take coffee."], 1,
         "'I'd like ... please' is polite and natural."),
       Q("'To go' means...", ["eat here", "take it away", "no sugar", "free"], 1,
         "US/UK cafés: 'to go' = takeaway."),
       Q("You finished eating. You ask for...", ["the menu", "the bill", "a table", "water"], 1,
         "'The bill, please' asks to pay."),
       Q("'Could I have ...?' expresses...", ["a complaint", "a polite request", "an apology", "goodbye"], 1,
         "It is a polite request pattern.")]),

    L(4, 2, 2, "Asking for Directions",
      "Ask for and understand simple directions in a city.",
      [T("Finding your way",
         "Directions use place words: straight, left, right, next to, opposite. "
         "Always repeat back what you heard — native speakers appreciate it."),
       V([{"w": "Go straight", "m": "continue forward", "ex": "Go straight for two blocks."},
          {"w": "Turn left / right", "m": "change direction", "ex": "Turn right at the bank."},
          {"w": "next to / opposite", "m": "position words", "ex": "The pharmacy is next to the bank."}]),
       X("Blocks (US) = the buildings between two crossings. In the UK people say 'take the second turning'."),
       E("Act out the directions:", [
           {"p": "Ask politely:", "a": "Excuse me, how do I get to the station?"},
           {"p": "Repeat back:", "a": "So, straight and then turn left at the bank?"},
           {"p": "Thank:", "a": "Thank you so much!"}])],
      [Q("'Turn right at the corner' means...", ["go backward", "take the right side at the corner", "stop", "go straight"], 1,
         "Right = the side opposite your left hand."),
       Q("'Opposite the bank' is...", ["inside the bank", "across from the bank", "next to the bank", "behind you always"], 1,
         "'Opposite' = directly across."),
       Q("To ask directions politely, start with...", ["Hey you!", "Excuse me,", "Move!", "Where!"], 1,
         "'Excuse me' softens the request."),
       Q("'How do I get to ...?' asks about...", ["a price", "a route", "the time", "a person"], 1,
         "It asks for the way to a place.")]),

    # ---------------- Stage 5: Grammar Master -----------------------------
    L(5, 1, 1, "Present Simple Tense",
      "Use the present simple for habits and facts with correct -s forms.",
      [T("Habits and facts",
         "Present simple describes routines and truths: 'She works every day.' "
         "Add -s/es for he/she/it: 'He works', 'She watches'."),
       V([{"w": "I / you / we / they work", "m": "base form", "ex": "They play football on Fridays."},
          {"w": "he / she / it works", "m": "third person -s", "ex": "He works at a bank."},
          {"w": "every day / usually", "m": "frequency adverbs", "ex": "I usually wake at 6."}]),
       X("Frequency adverbs go BEFORE the main verb: 'I always drink tea', but AFTER 'be': 'He is always late.'"),
       E("Choose the correct form:", [
           {"p": "She ___ (go) to school.", "a": "goes"},
           {"p": "We ___ (play) every Sunday.", "a": "play"},
           {"p": "He ___ (watch) TV at night.", "a": "watches"}])],
      [Q("'He ___ to work by bus.'", ["go", "goes", "going", "gone"], 1,
         "He/she/it takes -es: goes."),
       Q("'I ___ coffee every morning.'", ["drinks", "drink", "am drink", "drinking"], 1,
         "First person uses the base verb."),
       Q("'She ___ not like fish.'", ["do", "does", "is", "has"], 1,
         "Negation of 'she' uses 'does not'."),
       Q("Which sentence is present simple?", ["She is reading now.", "She reads every day.", "She read yesterday.", "She will read tomorrow."], 1,
         "Habitual action = present simple.")]),

    L(5, 1, 2, "Articles: a, an, the",
      "Choose a, an or the correctly in everyday sentences.",
      [T("Three tiny words, big meaning",
         "'A/an' introduce something new: 'I saw a dog.' "
         "'The' points to something specific both people know: 'The dog barked.' "
         "Use no article for general plurals and uncountables: 'Dogs are friendly.'"),
       V([{"w": "a", "m": "one, before a consonant sound", "ex": "a book, a car"},
          {"w": "an", "m": "one, before a vowel sound", "ex": "an apple, an hour"},
          {"w": "the", "m": "the specific one", "ex": "the sun, the book on the table"}]),
       X("'An' depends on SOUND, not spelling: 'an hour' (silent h), but 'a university' (yoo-sound)."),
       E("Choose a, an or the:", [
           {"p": "I have ___ cat and ___ dog.", "a": "a / a"},
           {"p": "Please open ___ window.", "a": "the"},
           {"p": "She is ___ honest woman.", "a": "an"}])],
      [Q("'___ elephant is big.'", ["A", "An", "The — both An and The fit contextually, but 'An' introduces it", "No article"], 1,
         "'Elephant' starts with a vowel sound → 'an' (when introducing it first time)."),
       Q("'The' is used when...", ["the listener knows which one", "it is the first mention", "it is plural general", "never"], 0,
         "'The' = specific, already known."),
       Q("'___ hours in a day' — correct:", ["A", "An", "The — sound-based: 'An hour'", "A an"], 2,
         "The H is silent: 'an hour'."),
       Q("'___ dogs are loyal.' (general)", ["A", "An", "The", "No article — dogs in general"], 3,
         "General statements about plurals take no article.")]),

    # ---------------- Stage 6: Speaking Pro -------------------------------
    L(6, 1, 1, "Talking About Your Day",
      "Speak in connected sentences about routines using time markers.",
      [T("Build a 30-second answer",
         "Fluency = linking ideas. Use time markers: first, then, after that, finally. "
         "'I wake at six. Then I have breakfast. After that I study English.'"),
       V([{"w": "first / then / finally", "m": "sequence words", "ex": "First I work, then I rest."},
          {"w": "In the morning", "m": "time marker", "ex": "In the morning I go for a walk."},
          {"w": "around ... o'clock", "m": "approximate time", "ex": "I eat around 8 o'clock."}]),
       X("Speaking tip: pause instead of saying 'um' — silence sounds confident."),
       E("Give a 4-sentence day answer (say aloud):", [
           {"p": "Morning:", "a": "In the morning I wake up at 7 and have tea."},
           {"p": "Day:", "a": "Then I work / study until the afternoon."},
           {"p": "Evening:", "a": "In the evening I relax with my family."}])],
      [Q("Which word sequences events?", ["because", "then", "sadly", "quickly"], 1,
         "'Then' marks the next step."),
       Q("'Around 8 o'clock' means...", ["exactly 8", "approximately 8", "before 8", "after 9"], 1,
         "'Around' signals approximation."),
       Q("A good fluency strategy is:", ["speak faster always", "use sequence words", "avoid all pauses", "memorise scripts"], 1,
         "Sequence words connect ideas smoothly."),
       Q("A 30-second answer usually has...", ["1 word", "2–4 connected sentences", "10 sentences", "a poem"], 1,
         "Short, connected sentences keep you speaking.")]),

    # ---------------- Stage 7: Confident Speaker --------------------------
    L(7, 1, 1, "Giving Opinions: Agreeing and Disagreement",
      "Express, support and soften opinions in discussion.",
      [T("Opinions with finesse",
         "State your view, then support it: 'I think remote work is effective because ...' "
         "Disagree softly: 'I see your point, but ...' — confident, not rude."),
       V([{"w": "In my opinion ...", "m": "introduce a view", "ex": "In my opinion, reading daily helps."},
          {"w": "I see your point, but ...", "m": "soft disagreement", "ex": "I see your point, but cost matters."},
          {"w": "I agree / I disagree", "m": "direct stance", "ex": "I completely agree."}]),
       X("Avoid 'You are wrong.' Native speakers soften with 'I'm not sure I agree — here's why ...'"),
       E("Rewrite bluntly as softly:", [
           {"p": "You are wrong!", "a": "I see your point, but I think differently."},
           {"p": "That's true!", "a": "I agree — that's a good point."}])],
      [Q("Soft disagreement:", ["Wrong!", "I see your point, but ...", "No.", "Stop."], 1,
         "Softeners keep discussion friendly."),
       Q("'I strongly believe that ...' shows...", ["uncertainty", "strong opinion", "a question", "an apology"], 1,
         "'Strongly believe' = firm stance."),
       Q("The polite way to add your view is:", ["shout it", "say 'In my opinion ...'", "stay silent", "interrupt"], 1,
         "'In my opinion' introduces your view politely."),
       Q("Support an opinion with...", ["an example or reason", "a louder voice", "a change of topic", "silence"], 0,
         "Reasons and examples make opinions convincing.")]),

    # ---------------- Stage 8: Professional English -----------------------
    L(8, 1, 1, "Writing Emails at Work",
      "Structure clear, polite professional emails.",
      [T("The five-part email",
         "1) Greeting 2) Purpose line 3) Details 4) Request/next step 5) Closing. "
         "Busy readers skim — put the purpose in the first line."),
       V([{"w": "Dear ... / Hi ...", "m": "greetings", "ex": "Dear Ms. Sharma, (formal)"},
          {"w": "I am writing regarding ...", "m": "purpose line", "ex": "I am writing regarding the invoice."},
          {"w": "Please let me know ...", "m": "clear next step", "ex": "Please let me know by Friday."}]),
       X("Formal = Dear + surname. Semi-formal = Hi + first name. Never 'Hey' to a client."),
       E("Draft the parts:", [
           {"p": "Purpose line:", "a": "I am writing to confirm our meeting on Tuesday."},
           {"p": "Request:", "a": "Could you please share the agenda by Monday?"},
           {"p": "Closing:", "a": "Kind regards, [your name]"}])],
      [Q("Best opening for a formal email:", ["Hey!", "Dear Mr. Verma,", "Yo", "To you"], 1,
         "Formal emails open with 'Dear ...'."),
       Q("The purpose of an email should appear:", ["in the last line", "clearly near the start", "only in the subject", "nowhere"], 1,
         "Readers skim — lead with the purpose."),
       Q("A clear next step sounds like:", ["maybe sometime", "Please confirm by Wednesday.", "whatever", "asap!!"], 1,
         "Specific deadlines prevent confusion."),
       Q("Which closing is professional?", ["Later", "Kind regards", "Cya", "Bye bye"], 1,
         "'Kind regards' is standard professional closing.")]),

    # ---------------- Stage 9: Advanced English ---------------------------
    L(9, 1, 1, "Idioms and Nuanced Discussion",
      "Use common idioms accurately and hedge statements like a pro.",
      [T("Beyond literal meaning",
         "Idioms add colour: 'It's a piece of cake' = easy. "
         "Hedging adds precision: 'This seems likely' is stronger debate than 'This is true'."),
       V([{"w": "a piece of cake", "m": "very easy", "ex": "The test was a piece of cake."},
          {"w": "hit the nail on the head", "m": "exactly right", "ex": "You hit the nail on the head."},
          {"w": "it depends", "m": "hedge / condition", "ex": "It depends on the budget."}]),
       X("Idiom tip: learn idioms in full sentences — word-for-word translation often fails across languages."),
       E("Use in a sentence (say aloud):", [
           {"p": "a piece of cake", "a": "The first lesson was a piece of cake for me."},
           {"p": "it depends", "a": "It depends on how much time we have."}])],
      [Q("'It's a piece of cake' means...", ["it is food", "it is very easy", "it is difficult", "it is expensive"], 1,
         "The idiom means something is easy."),
       Q("Hedging language includes...", ["certainly always", "it seems / perhaps", "never", "obviously always"], 1,
         "Hedges like 'perhaps' express measured certainty."),
       Q("'You hit the nail on the head' means...", ["you made a mistake", "you were exactly right", "you are angry", "you should leave"], 1,
         "It praises an exactly-right observation."),
       Q("Idioms are:", ["always literal", "figurative fixed phrases", "only for writing", "obsolete"], 1,
         "Idioms are figurative expressions used as fixed phrases.")]),

    # ---------------- Stage 10: Fluent Master -----------------------------
    L(10, 1, 1, "Debate and Sustained Discussion",
      "Hold a structured, respectful multi-turn argument.",
      [T("The arc of a debate",
         "Position → reason → evidence → concession → conclusion. "
         "Sustained speaking means linking 4+ ideas without losing the thread, "
         "and responding to the OTHER person's actual point."),
       V([{"w": "My position is that ...", "m": "state thesis", "ex": "My position is that cities need more parks."},
          {"w": "Admittedly, ...", "m": "concede a point", "ex": "Admittedly, the cost is high."},
          {"w": "On balance ...", "m": "weigh and conclude", "ex": "On balance, the benefits win."}]),
       X("Fluency drill: summarise your opponent's view before rebutting it — it proves listening AND control."),
       E("Build a 4-turn mini-debate (say aloud):", [
           {"p": "Position:", "a": "I believe remote work improves focus."},
           {"p": "Reason:", "a": "Because home removes long commutes."},
           {"p": "Concession:", "a": "Admittedly, collaboration is harder."},
           {"p": "Conclusion:", "a": "On balance, hybrid models work best."}])],
      [Q("A strong debate opens with...", ["an insult", "a clear position", "a joke", "a change of topic"], 1,
         "State your thesis clearly first."),
       Q("'Admittedly ...' is used to...", ["concede a valid point", "attack", "end the debate", "ask a question"], 0,
         "It acknowledges the other side's valid point."),
       Q("Rebuttal works best when you...", ["misquote your opponent", "address their actual point", "shout", "change topic"], 1,
         "Addressing their real point shows listening."),
       Q("'On balance ...' signals...", ["the end, weighing both sides", "an apology", "a greeting", "a question"], 0,
         "It introduces your weighed conclusion.")]),
]

# Remove the deliberate no-op conditional quiz entries (defensive cleanup)
for _lesson in LESSONS:
    _lesson["quiz"] = [q for q in _lesson["quiz"] if isinstance(q, dict) and "options" in q]

# --------------------------------------------------------------------------
# Shop, groups
# --------------------------------------------------------------------------
SHOP_ITEMS = [
    ShopItem(id="hoodie_sunset", name="Sunset Hoodie", kind="outfit", cost=60,
             payload={"hoodie": "#E4572E"}),
    ShopItem(id="hoodie_forest", name="Forest Hoodie", kind="outfit", cost=60,
             payload={"hoodie": "#2E8B57"}),
    ShopItem(id="hoodie_grape", name="Grape Hoodie", kind="outfit", cost=80,
             payload={"hoodie": "#7B5EA7"}),
    ShopItem(id="theme_sunrise", name="Sunrise Accent Theme", kind="theme", cost=100,
             payload={"accent": "#E8734A"}),
    ShopItem(id="theme_ocean", name="Ocean Accent Theme", kind="theme", cost=100,
             payload={"accent": "#2A9D8F"}),
    ShopItem(id="badge_bookworm", name="Bookworm Badge", kind="badge", cost=40,
             payload={"badge": "bookworm"}),
    ShopItem(id="badge_early_bird", name="Early Bird Badge", kind="badge", cost=40,
             payload={"badge": "early_bird"}),
    ShopItem(id="panda_glasses", name="Panda Spectacles", kind="outfit", cost=120,
             payload={"glasses": True}),
]

GROUPS = [
    Group(name="Beginner Circle", description="Safe space for your first English sentences."),
    Group(name="Speaking Club", description="Daily speaking prompts and partner practice."),
    Group(name="Grammar Nerds", description="Ask and answer grammar questions kindly."),
]

# --------------------------------------------------------------------------
# Demo fixtures (flagged is_demo — excluded from live stats by default)
# --------------------------------------------------------------------------
DEMO_USERS = [
    # (name, email, country, continent, subdivision, city, stage, xp, lessons_done, speaking)
    ("Aarav Sharma", "demo.aarav@panda.ai", "India", "Asia", "Uttar Pradesh", "Ghaziabad", 3, 640, 10, 4),
    ("Priya Nair", "demo.priya@panda.ai", "India", "Asia", "Kerala", "Kochi", 5, 1180, 16, 7),
    ("John Miller", "demo.john@panda.ai", "United States", "North America", "California", "Austin", 4, 900, 13, 5),
    ("Amara Okafor", "demo.amara@panda.ai", "Nigeria", "Africa", "Lagos", "Lagos", 6, 1420, 18, 9),
    ("Lukas Weber", "demo.lukas@panda.ai", "Germany", "Europe", "Bavaria", "Munich", 2, 380, 7, 2),
    ("Sofia Rossi", "demo.sofia@panda.ai", "Italy", "Europe", "", "Milan", 7, 1650, 19, 11),
    ("Yuki Tanaka", "demo.yuki@panda.ai", "Japan", "Asia", "Tokyo", "Tokyo", 3, 720, 11, 6),
    ("Mateo Santos", "demo.mateo@panda.ai", "Brazil", "South America", "São Paulo", "São Paulo", 4, 980, 14, 5),
    ("Chloe Dubois", "demo.chloe@panda.ai", "France", "Europe", "Île-de-France", "Paris", 5, 1105, 15, 8),
    ("Liam O'Brien", "demo.liam@panda.ai", "Ireland", "Europe", "", "Dublin", 8, 2100, 20, 13),
    ("Zainab Ali", "demo.zainab@panda.ai", "United Arab Emirates", "Asia", "", "Dubai", 2, 410, 8, 3),
    ("Thabo Ndlovu", "demo.thabo@panda.ai", "South Africa", "Africa", "Gauteng", "Johannesburg", 6, 1360, 17, 8),
    ("Isabella Cruz", "demo.isabella@panda.ai", "Mexico", "North America", "Mexico City", "Mexico City", 3, 690, 10, 4),
    ("Noah Williams", "demo.noah@panda.ai", "Canada", "North America", "Ontario", "Toronto", 9, 2450, 21, 15),
]

DEMO_PASSWORD = "demo-pass-123"


def seed(db: Session) -> None:
    """Idempotent seeding: runs only when the database is empty of lessons."""
    if db.query(Lesson.id).first():
        return

    for lesson in LESSONS:
        db.add(Lesson(**lesson))
    db.flush()

    for item in SHOP_ITEMS:
        db.add(item)
    for g in GROUPS:
        db.add(g)
    db.flush()

    # Admin account (role-based access; password from env — change in production)
    if not db.query(User).filter_by(email=settings.ADMIN_EMAIL).first():
        db.add(User(
            email=settings.ADMIN_EMAIL, password_hash=hash_password(settings.ADMIN_PASSWORD),
            display_name="Panda Admin", role="admin", email_verified=True,
            native_language="English", preferences={"theme": "light"},
        ))

    lesson_ids = [lid for (lid,) in db.query(Lesson.id).order_by(Lesson.id).all()]
    now = datetime.now(timezone.utc)

    for i, (name, email, country, cont, subdiv, city, stage, xp, done, speaking) in enumerate(DEMO_USERS):
        if db.query(User).filter_by(email=email).first():
            continue
        u = User(
            email=email, password_hash=hash_password(DEMO_PASSWORD), display_name=name,
            role="learner", is_demo=True, email_verified=True, native_language="Hindi",
            stage_id=stage, placement_done=True, placement_score=min(8, stage),
            xp=xp, streak_days=(i % 12) + 1,
            last_active_date=(now - timedelta(days=i % 3)).date().isoformat(),
            continent=cont, country=country, subdivision=subdiv, city=city,
            location_public=True, leaderboard_public=True,
            created_at=now - timedelta(days=60 - i * 3),
        )
        db.add(u)
        db.flush()

        # Realistic demo progress + ledger history
        for j, lid in enumerate(lesson_ids[:done]):
            db.add(LessonProgress(user_id=u.id, lesson_id=lid, score=70 + (j * 7) % 31,
                                 completed_at=now - timedelta(days=done - j)))
        earned = 10 * done + 5 * (done // 2)
        db.add(CoinLedger(user_id=u.id, amount=earned, xp=xp,
                          reason="demo_fixture_seed",
                          idempotency_key=f"demo:seed:{u.id}",
                          meta={"note": "demo data"},
                          created_at=now - timedelta(days=30)))
        for s in range(speaking):
            db.add(SpeakingSession(
                user_id=u.id, topic="My day", transcript="Demo speaking session fixture.",
                word_count=40 + s * 5, duration_sec=90 + s * 10,
                feedback={"note": "demo fixture", "confidence": "estimate"},
                created_at=now - timedelta(days=speaking - s),
            ))

    # A few demo community posts
    if not db.query(Post.id).first():
        demo_ids = [uid for (uid,) in db.query(User.id).filter_by(is_demo=True).limit(3).all()]
        samples = [
            (1, "Hello everyone! Today I completed my first lesson. Feeling great! 🎉"),
            (2, "Practice tip: say new words out loud 5 times — it really helps pronunciation."),
            (3, "Can someone explain when to use 'a' vs 'an'? I keep mixing them up."),
        ]
        for (gid, body), uid in zip(samples, demo_ids):
            db.add(Post(group_id=gid, user_id=uid, body=body,
                        created_at=now - timedelta(hours=gid * 5)))

    db.commit()
