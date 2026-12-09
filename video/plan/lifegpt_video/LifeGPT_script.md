# LifeGPT: video script v3

**Course:** Agents in Work and Society · **Target:** ~4:10 · **Style:** Casey Neistat

Your lines are written to be said out loud. If a line doesn't sound like you when you read it, change the words and keep the point.

Legend: **A** = you on camera · **VO** = your voice over B-roll · **CARD** = on-screen text

---

## 0 · Cold open (0:00–0:08)

*B-roll: thumb on the red button, you lean in.*

**YOU (to the device):** "I cut my leg and it won't stop bleeding. What do I do?"

*Spinner on the screen. Hard cut to black.* **CARD:** `LifeGPT`

---

## 1 · Things feel weird (0:08–0:24)

**A:**

> The world's felt a little weird lately. Grocery stores, flights, the power. Stuff we never really think about is starting to feel kind of fragile.
>
> And there's a lot of AI doom going around right now. Honestly, I don't blame people. Some of this stuff is real, and it's kind of scary.

---

## 2 · News (0:24–1:00)

**VO** · CARD `FRANCE · OCT 2026`

> In October, somebody hacked the fridges in about 700 grocery stores in France. Cranked them up to 50 degrees, and all the food went bad.

**VO** · CARD `USA · NOV 13, 2026`

> Last month, a technician installed one bad router in Arkansas, and every flight in the US got grounded. Longest ground stop since 9/11. One official called the whole system "layer on layer on layer of duct tape."

**VO** · CARD `THE INTERNET · OCT 2026`

> Around the same time, a couple of PHP bugs, found with help from AI, had Wikipedia, the BBC and a bunch of government sites shutting down just to patch them.

**VO** · CARD `THIS WEEK`

> And this week, the NSA is telling everyone to switch to "post-quantum" encryption right now, because AI research might've found cracks in the encryption that protects basically everything online.

---

## 3 · Where I stand (1:00–1:32)

**A:**

> Not all of that is AI. But a lot of it keeps coming back to how fast AI is moving. And I'm not going to tell you if that's good or bad. Honestly, I don't really know.
>
> But whatever breaks next, a hacker, AI, some guy with a router, I want to be ready. I don't want to be the idiot who wasn't prepared.
>
> And the funny part is, part of being prepared is using AI. It's kind of ironic. The solution to the AI problem is also AI.

---

## 4 · Small models are underrated (1:32–1:56)

**A:**

> A lot of people think you need a crazy powerful machine, like tens of thousands of dollars, to run anything useful with AI. That's just not true.
>
> If your use case is narrow, and it's not something super technical like coding, a small model running locally can actually do it really well. Especially if you build the whole thing around the fact that small models are weak. I'll show you what I mean in a sec.

---

## 5 · The idea (1:56–2:14)

**A** (or VO over pulling the Pi out of the drawer):

> I had a Raspberry Pi sitting in a drawer, a 3D printer, and I've been obsessed with building physical stuff lately. So I wanted to turn this little thing into a survival buddy. Something that still works when nothing else does.
>
> It had to answer three questions.

**CARD** (one line at a time):

```
1. How do I make creek water safe to drink?
2. I cut my leg and it won't stop bleeding.
3. It's pouring rain and everything's soaked. How do I start a fire?
```

---

## 6 · The library (2:14–2:38)

**VO** (Hugging Face page → terminal):

> I started on Hugging Face and found an open survival dataset called WorldEndArchive. Over 100,000 entries on first aid, water, fire, food, farming. Half of it was in German, so I cut that half and kept the English survival stuff. That left about 32,000 entries, which I chopped up into 88,000 little passages.
>
> One of my big constraints was storage, and the whole thing came in under 300 megabytes. So it fits easily on the SD card inside the Pi.

**CARD:** `116,801 → 31,998 entries → 88,509 passages · 289 MB`

---

## 7 · How it actually works (2:38–3:20)

*The part the assignment cares about. Slow down a little. Graphic full screen, your face in a bubble bottom-right.*

**VO / A:**

> Here's the part I think is really cool. The AI model on here is tiny. Around a billion parameters, way smaller than what's behind ChatGPT. On its own, a model this small would just make stuff up. So I don't let it answer from memory.
>
> When I hold the button, a small speech model turns my voice into text. Every one of those 88,000 passages is stored as an embedding, which is basically a list of numbers for what it means. My question gets turned into numbers too, and it grabs the three closest passages in a fraction of a second.
>
> Then the model's only job is to read those three and put them in plain words, with sources. It's not coming up with anything new. It's just pulling what's already in the library.
>
> That's called RAG, retrieval-augmented generation. And honestly, that's my big takeaway from this class. You don't need a giant model in the cloud. A small model with one narrow job and the right setup around it is actually really good.

**GRAPHIC** (builds piece by piece as you say it):

```
voice → text → find 3 closest passages → small model sums them up → screen
       Whisper     embeddings + search            ~1B model
```

---

## 8 · The build (3:20–3:48)

**VO:**

> Then the body. I wanted it to work like a walkie-talkie. Hold the button, talk, let go, read. So I got a button, a two-inch screen and a USB mic. About fifty bucks.

**A** (hold the calipers up to the camera):

> I measured everything.

**VO** (3D model rotating):

> Gave all the numbers to an AI agent, and it designed the whole case for me. It wrote the code too, and told me which wire goes where.

*Print timelapse. Music only.*

> **[PRINT BEAT: TBD]** Write after you print.

**VO** (wiring, SD card, screwdriver):

> Wired it up, loaded the software, screwed it together, and…

*First boot. The screen lights up "Hold to ask". Music only.*

---

## 9 · Demo (3:48–4:18)

**A:**

> After all that, I put it together, and I've got a real, physical version of LifeGPT. You hold the button, ask your question, let go. You can see it working through it, and then boom, out comes the answer.

For each question: ask it at normal speed, then **hold the device in front of the camera, still, for the whole answer.** The edit speeds up the wait with a real-time counter.

**Q1** "How do I make creek water safe to drink?" (full answer)
**Q2** "I cut my leg and it won't stop bleeding." (shorter)
**Q3** "It's pouring rain and everything's soaked. How do I start a fire?" (shorter)

---

## 10 · Outro (4:18–4:48)

**A:**

> So yeah. No Wi-Fi, no cloud. Fifty bucks of parts and a Raspberry Pi from a drawer.
>
> Right now this is v1, so it still needs to be plugged in. Which, yeah, I know, is a little ironic for a survival device. v2 gets a lithium-ion battery inside and a solar panel on the back so it can charge itself. But this isn't a hardware class, so I kept it simple and cheap. The point was to show that something like this is actually possible.
>
> Everyone's worried AI is going to break stuff. Maybe it will. But it might also be the thing that's still working when everything else isn't.
>
> This is LifeGPT.

**CARD:** `LifeGPT` / `runs on a Raspberry Pi · no internet`

---

## Length

~760 words ≈ 4:45 at a relaxed pace. That's over the 3–4 minute range, so trim before filming. In order:

1. Cold open (8 s)
2. PHP + post-quantum: merge into one card, ~10 s saved (use only the post-quantum line)
3. Section 4: drop the second sentence of the second paragraph (5 s)
4. The v1/v2 paragraph: cut to "Right now this is v1, so it still needs to be plugged in. v2 gets a battery and a solar panel so it can charge itself." (10 s)
5. Q2 and Q3 shortened to the first bullet each (8 s)

All five gets you to ~4:05.

## Fact checks (screenshot these)

| Line | Source |
|---|---|
| 700 French grocery stores, 50 °C | BBC, France 24, AP (Oct 2026) |
| One bad router in Arkansas, longest ground stop since 9/11, "layer on layer on layer of duct tape" | NBC, AP, CNBC (Nov–Dec 2026) |
| PHP bugs found with AI help, Wikipedia / BBC / government sites went offline to patch | BBC "Websites taken down worldwide as critical PHP cyber-security update issued", The Verge, AP (Oct 21, 2026) |
| NSA: switch to post-quantum encryption now, AI research may have found weaknesses | NSA press release (Dec 2), NIST statement (Dec 3), Reuters (Dec 3), Dark Reading (Dec 4) |

**Wording to keep:** "might've found cracks." Officials at the White House, CISA, the UK and Germany said there's no immediate, widespread threat, so don't say it's been broken. Same for PHP: sites went offline as a precaution, and there are no confirmed hacks of named sites. "Shutting down just to patch them" is accurate.

**On "not all of that is AI":** the fridge hack was blamed on an Iran-linked group, and the FAA outage was a bad router. The PHP bugs and the encryption scare are the AI-linked ones. This framing keeps you honest.

## Before filming

1. Build the embeddings. The script says every passage is embedded.
2. Confirm the model size from bench testing (the script says "around a billion").
3. Time the real answers. The demo shows the real number.
