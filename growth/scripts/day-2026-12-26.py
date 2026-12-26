# Seven "Say this" Shorts for 2026-12-26. Each scene: (start, caption, keywords, art, zoom0, zoom1, wash)
def V(title, desc, key, bar, dur, *rows):
    scenes = []
    for start, text, keys, art, wash_ in rows:
        n = len(scenes)
        z0, z1 = [(1.14, 1.04), (1.02, 1.13), (1.03, 1.12), (1.13, 1.02)][n % 4]
        scenes.append((start, text, set(keys.split()), art, z0, z1, wash_))
    return {"title": title, "desc": desc, "key": key, "bar": bar, "dur": dur, "scenes": scenes}


U = lambda f, dy=200: (lambda: up(f(), dy))
calm = U(lambda: face("calm"), 170)
worry = U(lambda: face("worried"), 170)
dark = U(lambda: face("worried", (120, 160, 210), True), 170)
# lift art so the caption box does not hide it
wallet, jar, window, night = U(wallet, 200), U(jar, 260), U(window, 270), U(night, 320)
laptop, bags, hands, plant = U(laptop, 230), U(bags, 270), U(hands, 130), U(plant, 250)
notebook, summit, stairs = U(notebook, 130), U(summit, 90), U(stairs, 260)

F = "Follow, share"
VIDEOS = {
 "01": V("Say This When You Get Paid 💸", "Ten seconds of gratitude, then give the money a job.", 2, 2.9, 31.5,
  (0, "Just got paid? Say this first.", "paid? Say", lambda: phone("+ PAY", "DEPOSIT"), "gold"),
  (3.2, "Thank you. I worked for this.", "Thank worked", hands, "rose"),
  (7.0, "This money has a purpose.", "purpose.", jar, "mint"),
  (11.0, "First, I cover what keeps me safe.", "safe.", window, "sun"),
  (15.2, "Then I keep a little for future me.", "future", plant, "mint"),
  (19.6, "And I enjoy some without guilt.", "enjoy guilt.", bags, "rose"),
  (23.6, "I am the one who directs it.", "directs", summit, "gold"),
  (27.0, "Follow, and share this before payday.", "Follow, share", jar, "gold"),
  (29.6, "So the second you get paid...", "paid...", lambda: phone("+ PAY", "DEPOSIT"), "gold")),
 "02": V("Say This Before You Open That Bill 📩", "Open it calmly. Then take one step.", 5, 3.1, 31.5,
  (0, "Scared to open that bill? Say this.", "bill? Say", worry, "rose"),
  (3.4, "I can read this and still be okay.", "okay.", calm, "gold"),
  (7.4, "It is a number. It is not my worth.", "number. worth.", U(magnifier, 100), "sky"),
  (11.8, "Knowing is better than guessing.", "Knowing", U(lambda: door(True), 340), "gold"),
  (15.6, "Next I check the date and the amount.", "date amount.", notebook, "mint"),
  (19.8, "If I need more time, I can ask.", "ask.", (lambda: message("...", "Can I pay in two parts?")), "sky"),
  (23.6, "One bill. One step. I've got this.", "One step.", stairs, "sun"),
  (27.0, "Follow, and share it with someone stressed.", "Follow, share", hands, "rose"),
  (29.6, "And next time you're...", "next", worry, "rose")),
 "03": V("Card Declined? Say This To Yourself 💳", "An awkward moment is not a verdict on you.", 8, 3.3, 31.5,
  (0, "Card declined in front of people? Say this.", "declined Say", card, "gold"),
  (3.6, "This is a moment. It is not my story.", "moment. story.", worry, "rose"),
  (7.8, "Lots of people have stood right here.", "Lots", U(neighbour, 100), "sky"),
  (11.6, "I can breathe. I can put something back.", "breathe. back.", calm, "mint"),
  (16.0, "Later, I check the account without blaming myself.", "without blaming", lambda: phone("$4.75"), "rose"),
  (20.6, "Then I make one small fix.", "small fix.", notebook, "gold"),
  (24.0, "My worth never declined.", "worth never", summit, "gold"),
  (26.8, "Follow, and share it. Someone needs this.", "Follow, share", hands, "rose"),
  (29.6, "Because when the screen says...", "says...", card, "rose")),
 "04": V("Say This Before You Ask For A Raise 📈", "Walk in with facts, not fear.", 1, 3.0, 32.0,
  (0, "Asking for a raise? Say this first.", "raise? Say", lambda: phone("$ + ?", "NEXT SALARY"), "gold"),
  (3.4, "Asking is part of my job.", "Asking job.", calm, "rose"),
  (7.2, "I have solved real problems here.", "solved", laptop, "sky"),
  (11.0, "Write down three of them.", "three", notebook, "gold"),
  (15.0, "Check what this role usually pays.", "usually pays.", U(magnifier, 100), "mint"),
  (19.2, "Say your number. Then stop talking.", "number. stop", (lambda: message("um... maybe...", "I'm asking for this.")), "gold"),
  (23.4, "A no is information, not the end.", "information,", U(lambda: door(False), 300), "sky"),
  (27.0, "Follow, and share it with your work friend.", "Follow, share", hands, "rose"),
  (30.0, "So before that meeting...", "meeting...", lambda: phone("$ + ?", "NEXT SALARY"), "gold")),
 "05": V("Say This Before You Touch Your Phone ☀️ Money Affirmations", "A morning affirmation that ends with one action.", 4, 2.8, 31.0,
  (0, "Good morning. Say this about money.", "Say money.", window, "sun"),
  (3.2, "I am open to new ideas today.", "open ideas", U(lambda: door(True), 340), "gold"),
  (7.0, "I notice chances to earn and save.", "notice earn save.", U(magnifier, 100), "sky"),
  (11.0, "I spend with care, not from fear.", "care, fear.", wallet, "gold"),
  (15.0, "I value my time and my skills.", "time skills.", laptop, "mint"),
  (19.0, "Money grows with habits I repeat.", "habits", jar, "mint"),
  (22.8, "Today I take one of those steps.", "one", stairs, "sun"),
  (26.2, "Follow, and share your favorite line.", "Follow, share", summit, "rose"),
  (28.8, "Tomorrow, say it again...", "again...", window, "sun")),
 "06": V("Feel Behind With Money? Say This ⏳", "Your timeline is yours. Start from today.", 3, 3.4, 31.5,
  (0, "Feel behind with money? Say this.", "behind Say", lambda: phone("$60.00", "SAVINGS"), "rose"),
  (3.4, "I am not late to my own life.", "not late", calm, "gold"),
  (7.2, "Other people's timelines are not mine.", "not mine.", U(neighbour, 100), "sky"),
  (11.2, "I don't see their debts or their help.", "debts help.", U(magnifier, 100), "mint"),
  (15.4, "I only need my next step.", "next step.", stairs, "sun"),
  (19.2, "Five dollars saved is still a start.", "Five start.", jar, "gold"),
  (23.2, "I am building, even when it is quiet.", "building,", plant, "mint"),
  (26.6, "Follow, and share it with a friend.", "Follow, share", hands, "rose"),
  (29.2, "So if you still...", "still...", lambda: phone("$60.00", "SAVINGS"), "rose")),
 "07": V("Scared To Say Your Price? Say This 🏷️", "For freelancers and anyone selling their own work.", 6, 3.0, 31.5,
  (0, "Scared to say your price? Say this.", "price? Say", lambda: message("Umm... is $20 okay?", "My rate is $60."), "gold"),
  (3.4, "My work solves a real problem.", "solves", laptop, "sky"),
  (7.2, "My time is part of the price.", "time price.", night, "rose"),
  (11.2, "I don't have to apologize for it.", "apologize", calm, "gold"),
  (15.0, "Say the number. Then take a breath.", "number. breath.", (lambda: message("Sorry, but...", "The price is $60.")), "mint"),
  (19.4, "Not every buyer is my buyer.", "buyer.", U(lambda: door(False), 300), "sky"),
  (23.0, "The right ones respect a clear answer.", "clear", summit, "gold"),
  (26.4, "Follow, and share it with a creator.", "Follow, share", hands, "rose"),
  (29.0, "And the next time you're...", "next", lambda: message("Umm... is $20 okay?", "My rate is $60."), "gold")),
}
