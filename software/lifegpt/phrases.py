"""
Translations: "how do I say I need a doctor in German?"

Two layers. A phrasebook of the sentences that matter when you are hurt, lost or thirsty, written out here
and shown as they are. Anything else goes to the answer model, and the screen says it is a machine
translation that nobody checked.

Languages: Spanish, French, German. All three are in the Latin alphabet, which is what the screen's font
can draw. Arabic or Chinese would need another font and, for Arabic, right-to-left layout.
"""
import re

LANGS = ("spanish", "french", "german")

# (English, Spanish, French, German). "/a" and "(e)" are the endings a woman uses.
PHRASES = [
    ("Help!", "¡Ayuda!", "Au secours !", "Hilfe!"),
    ("I need help.", "Necesito ayuda.", "J'ai besoin d'aide.", "Ich brauche Hilfe."),
    ("Can you help me?", "¿Puede ayudarme?", "Pouvez-vous m'aider ?", "Können Sie mir helfen?"),
    ("I need a doctor.", "Necesito un médico.", "J'ai besoin d'un médecin.", "Ich brauche einen Arzt."),
    ("Call an ambulance.", "Llame a una ambulancia.", "Appelez une ambulance.", "Rufen Sie einen Krankenwagen."),
    ("Call the police.", "Llame a la policía.", "Appelez la police.", "Rufen Sie die Polizei."),
    ("I am injured.", "Estoy herido/a.", "Je suis blessé(e).", "Ich bin verletzt."),
    ("Someone is bleeding.", "Alguien está sangrando.", "Quelqu'un saigne.", "Jemand blutet."),
    ("I am sick.", "Estoy enfermo/a.", "Je suis malade.", "Ich bin krank."),
    ("I can't breathe.", "No puedo respirar.", "Je n'arrive pas à respirer.", "Ich bekomme keine Luft."),
    ("It hurts here.", "Me duele aquí.", "J'ai mal ici.", "Es tut hier weh."),
    ("I am allergic to this.", "Soy alérgico/a a esto.", "Je suis allergique à ça.", "Ich bin dagegen allergisch."),
    ("I need medicine.", "Necesito medicina.", "J'ai besoin de médicaments.", "Ich brauche Medikamente."),
    ("Where is the hospital?", "¿Dónde está el hospital?", "Où est l'hôpital ?", "Wo ist das Krankenhaus?"),
    ("Where is the pharmacy?", "¿Dónde está la farmacia?", "Où est la pharmacie ?", "Wo ist die Apotheke?"),
    ("I am lost.", "Estoy perdido/a.", "Je suis perdu(e).", "Ich habe mich verirrt."),
    ("Where am I?", "¿Dónde estoy?", "Où suis-je ?", "Wo bin ich?"),
    ("I need water.", "Necesito agua.", "J'ai besoin d'eau.", "Ich brauche Wasser."),
    ("Where can I find water?", "¿Dónde puedo encontrar agua?", "Où puis-je trouver de l'eau ?", "Wo finde ich Wasser?"),
    ("Is this water safe to drink?", "¿Es potable esta agua?", "Cette eau est-elle potable ?", "Ist dieses Wasser trinkbar?"),
    ("I need food.", "Necesito comida.", "J'ai besoin de nourriture.", "Ich brauche Essen."),
    ("I need shelter.", "Necesito refugio.", "J'ai besoin d'un abri.", "Ich brauche eine Unterkunft."),
    ("I am cold.", "Tengo frío.", "J'ai froid.", "Mir ist kalt."),
    ("I need a phone.", "Necesito un teléfono.", "J'ai besoin d'un téléphone.", "Ich brauche ein Telefon."),
    ("Danger!", "¡Peligro!", "Danger !", "Gefahr!"),
    ("Fire!", "¡Fuego!", "Au feu !", "Feuer!"),
    ("Stop!", "¡Alto!", "Arrêtez !", "Halt!"),
    ("Is it safe?", "¿Es seguro?", "Est-ce que c'est sûr ?", "Ist es sicher?"),
    ("I mean no harm.", "No quiero hacer daño.", "Je ne vous veux aucun mal.", "Ich will Ihnen nichts tun."),
    ("I have a child with me.", "Tengo un niño conmigo.", "J'ai un enfant avec moi.", "Ich habe ein Kind dabei."),
    ("Do you speak English?", "¿Habla inglés?", "Parlez-vous anglais ?", "Sprechen Sie Englisch?"),
    ("I don't understand.", "No entiendo.", "Je ne comprends pas.", "Ich verstehe nicht."),
    ("My name is …", "Me llamo …", "Je m'appelle …", "Ich heiße …"),
    ("How much does it cost?", "¿Cuánto cuesta?", "Combien ça coûte ?", "Wie viel kostet das?"),
    ("Hello.", "Hola.", "Bonjour.", "Hallo."),
    ("Goodbye.", "Adiós.", "Au revoir.", "Auf Wiedersehen."),
    ("Please.", "Por favor.", "S'il vous plaît.", "Bitte."),
    ("Thank you.", "Gracias.", "Merci.", "Danke."),
    ("Yes.", "Sí.", "Oui.", "Ja."),
    ("No.", "No.", "Non.", "Nein."),
    ("Water.", "Agua.", "Eau.", "Wasser."),
    ("Food.", "Comida.", "Nourriture.", "Essen."),
    ("Doctor.", "Médico.", "Médecin.", "Arzt."),
    ("Hospital.", "Hospital.", "Hôpital.", "Krankenhaus."),
]

_L = "(" + "|".join(LANGS) + ")"
_ASK = [
    # translate (this) to German: X
    re.compile(r"translate(?: this| that| it)? (?:in|into|to) (?P<l>" + _L[1:-1] + r")\b[,:.]?\s+(?P<p>.+)", re.I),
    # how do I say X in German / translate X into German / what is X in German / say X in German
    re.compile(r"(?:how (?:do|can|would|should|could) (?:i|you|we) say|how to say|what(?:'s| is| does)|translate|say)\s+(?P<p>.+?)\s+"
               r"(?:in|into|to)\s+(?P<l>" + _L[1:-1] + r")\b", re.I),
    # what is the German (word) for X / German for X
    re.compile(r"\b(?P<l>" + _L[1:-1] + r")(?: word| phrase| translation)? (?:for|of) (?P<p>.+)", re.I),
    # in German, how do I say X
    re.compile(r"in (?P<l>" + _L[1:-1] + r"),? (?:how (?:do|can|would) (?:i|you|we) say|what(?:'s| is)|say|translate)\s+(?P<p>.+)", re.I),
]
_BROWSE = re.compile(r"\b(phrases?|phrase ?book|basics|words|teach|learn|should i know|need to know|useful|important)\b", re.I)
_DROP = {"the", "a", "an", "please", "word", "words", "phrase", "sentence", "i", "im", "am", "is", "it", "to", "do", "you", "me", "my", "some", "any"}


def _norm(text):
    t = text.lower().replace("’", "'")
    for short, full in (("can't", "can not"), ("n't", " not"), ("'s", " is"), ("'m", " am"), ("'re", " are")):
        t = t.replace(short, full)
    t = re.sub(r"\bcant\b", "can not", re.sub(r"\bdont\b", "do not", t))      # whisper often drops the apostrophe
    return re.sub(r"[^a-z ]", " ", t).split()


def parse(question):
    """(phrase, language) if the question asks for a translation, (None, language) if it asks for the
    phrasebook of a language ("teach me some German"), else None."""
    q = question.strip().strip("?.!\"” ").replace("“", "").replace("”", "").replace('"', "")
    for pat in _ASK:
        m = pat.search(q)
        if m and m.group("p").strip(" ,.?!'"):
            return m.group("p").strip(" ,.?!"), m.group("l").lower()
    m = re.search(r"\b" + _L + r"\b", q, re.I)
    if m and _BROWSE.search(q):
        return None, m.group(1).lower()
    return None


def lookup(phrase):
    """The phrasebook row that says the same thing, or None. Exact after dropping punctuation and filler words,
    else the row sharing most of its words (at least two thirds of both)."""
    want = [w for w in _norm(phrase)]
    core = {w for w in want if w not in _DROP} or set(want)
    best, score = None, 0.0
    for row in PHRASES:
        have = _norm(row[0])
        if have == want:
            return row
        hc = {w for w in have if w not in _DROP} or set(have)
        s = len(core & hc) / max(len(core | hc), 1)
        if s > score:
            best, score = row, s
    return best if score >= 0.66 else None


def card(row, lang):
    """A phrasebook row as a card for the sources screen: the translation big, the English under it, the other
    two languages below."""
    i = LANGS.index(lang) + 1
    others = "\n".join(f"{LANGS[k - 1].capitalize()}: {row[k]}" for k in (1, 2, 3) if k != i)
    return {"label": lang, "title": row[i], "section": row[0], "text": others}


def book(lang):
    """Every phrase, as cards, for paging through."""
    return [card(row, lang) for row in PHRASES]
