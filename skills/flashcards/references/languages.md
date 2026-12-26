# Languages

**Learning a language, and not only collecting words? Read `language-course.md` first**: sources, plan, kinds of lessons, grammar pages, and how Spanish compares with Greek. This guide is about the cards.

Contents: starting from zero, words in a language they know, what to card, card designs, grammar, sound, Spanish, other languages, pacing.

Find out the user's level, which variety they learn (Spain or Latin America, say), and whether they need to understand or also to speak. The level changes the cards; the variety changes vocabulary, pronouns and pronunciation.

## Starting from zero

A complete beginner can't tell whether a card is right, and will learn a mistake as faithfully as a fact. So:

- **Check every word yourself**, all at once: `language.py word mano día problema --lang es` shows gender, sound and meanings. Region and accents too. Leave out what you can't confirm. Ask the user only what they can answer: which words they want, and whether the meaning side is clear.
- **Order:** the sounds and how letters are read; greetings and phrases they can use today (`me llamo ...`, `¿cómo se dice ...?`); frequent concrete words; then the present tense of the most used verbs, inside phrases. No past tenses and no contrasts such as ser/estar until they know the words in the example.
- **Foreign → known first**, in basic cards. Add the other direction for phrases they want to say.
- **Everything but the word itself in a language they know**: questions, hints, explanations. No unknown word in an example except the one being learned.
- **How it sounds** goes in `extra`, when the spelling would mislead them: `ll`, `j`, `h`, `ñ`. Suggest a recording or a course for listening, since cards alone don't teach pronunciation.

## Words in a language they already speak

A rare or formal word, in their own language or one they speak well ("ineffable", "κάθειρξη"). The card is about the definition:

- **Word → meaning**, in the same language as the word: a short definition in plain words, not a synonym that is just as rare. Look it up in a dictionary. `extra`: one natural example sentence.
- **Meaning → word** as well, if they want to use it. The definition must fit only that word.
- **Several meanings**: one card for each that matters, with a hint of the context on the front ("σύσταση, of a company").
- **Easily confused neighbours** ("κάθειρξη" and "φυλάκιση"): a card that asks for the difference.
- One tag for all of them, `greek::vocabulary`. No sorting by theme: it helps nobody find a word, and related words learned together get mixed up more easily.

## What to card

- **Frequent words first**, plus words the user has met in something they read, heard or tried to say. A word with a memory attached is easier.
- **Chunks as well as single words**: `tener ganas de`, `me doy cuenta`. They carry the grammar with them.
- **The user's own mistakes.** A corrected sentence is the best card source there is.
- Not whole conjugation tables, not rare synonyms, not words that look and mean the same in a language they know.

## Card designs

**Direction.** Practice in one direction only partly transfers to the other. Foreign → known suits beginners and reading; known → foreign is harder and is what speaking needs. In one small study, lower-level learners gained more from the first and higher-level learners from the second. So for beginners start with recognition and add production for the words they want to use. For a user who wants to speak, use `reversed` from the start.

**Word pair or sentence?** Pairs are quick and do work. Sentences show usage, gender, prepositions and tone. Use a pair for concrete words, and a short sentence for verbs, connectors, prepositions and anything whose translation depends on context.

- One unknown per sentence. If two words are new, the card is two cards.
- Keep sentences under about ten words, natural, and about things the user might say.
- In a sentence cloze, the blank must have one answer. Give the meaning or the infinitive as a hint.
- `reversed` cards have no room for an example sentence. When a word needs one, add a cloze card.
- Rule out synonyms on production cards: "to start (com...)" or "car (Spain)".

**Related words.** Learning red, blue, green or left and right together invites mix-ups. The evidence is mixed on how much it hurts, but such sets do produce more confusion errors. Spread such words over different days, or tie each to its own scene. (Grammar contrasts are different: learn those side by side, as below.) When two are already confused, make a contrast card.

**Pictures** work well for concrete nouns in place of a translation.

**Mnemonics** (a keyword that sounds alike) help at first, but tests don't show clear benefits beyond plain recall practice. Keep them for words that won't stick.

## Grammar cards

- **Both ways**: from a sentence to its meaning, and cards that ask for the form. The second kind is what speaking needs.
- **The same rule in at least three sentences** with different words. One sentence gets learned by heart, and the rule doesn't.
- **The hint names what to express, not the grammar**: `Ayer {{c1::compré::I bought}} pan.` Naming the tense on the front gives the choice away, except on a card that only trains the form.
- **One card on the reason**: "Why `por` here?" If they can't say, the page needs work, not the deck.
- No study was found that tests grammar in Anki. The page explains, cards keep it alive, and using it in sentences of their own makes it usable. So stay at 6-10 cards per point.

## Sound

Add audio whenever possible, ideally a native recording. Have the user say the answer aloud before flipping.

- Own files: `[sound:/path/perro.mp3]`.
- Synthetic voice: put `[anki:tts lang=es_ES]el perro[/anki:tts]` in the field (`es_MX` for Mexico). It works with the voices built into Windows, macOS and iOS. Linux has none, so there the card shows a "no players found" message until a text-to-speech add-on is installed (the Anki manual suggests 391644525). Ask before using it for a Linux user.
- Audio must not give away the answer: put it on the side that shows the foreign word.
- Listening card: front is only the audio, back is the text and meaning.
- Sounds they can't tell apart (`pero`/`perro`): front is the recording, "Which word?" Use several voices: training with many speakers is what the studies support.

## Spanish

**Nouns: always with the article**, since the gender is part of the word: `el libro`, not `libro`. Give surprising ones their own card: `el problema`, `la mano`, `el día`. For `el agua`, show the feminine with an adjective: `el agua fría`.

**Verbs.** Most verbs are used in only a few forms, so don't card tables. In educated speech recorded in twelve cities of Spain and Latin America, the present indicative made up 47-63% of finite verb forms, and the imperfect and the preterite roughly 9-19% each. The present subjunctive came to 2-6% and the simple future under 2% (people mostly say `voy a comer`). So start with the present, then teach the two past tenses together with their contrast, and leave the simple future for later. The present perfect (`he comido`) matters more in Spain. Then:
- Card the regular pattern once with one model verb per ending (`hablar`, `comer`, `vivir`), not every verb.
- Card irregular forms of frequent verbs one at a time: `ser`, `estar`, `tener`, `ir`, `hacer`, `decir`, `poder`, `querer`, `haber`, `venir`, `poner`, `saber`, `dar`.
- Card a pattern as a pattern: "Which persons don't change the stem in e→ie present tense verbs like `pensar`?" → nosotros and vosotros.
- Put the form in a sentence: `Ayer {{c1::fui::ir, yo}} al mercado.`
- Use `typed` when spelling and accents matter: "hablar, preterite, él/ella" → `habló`.
- Include `vosotros` only for learners of Spain's Spanish, `vos` only for places that use it.

**Ser and estar, por and para, preterite and imperfect.** Rules alone don't settle these. Use a clear sentence where the context forces one answer, with the reason in `extra`. Give the *English* word as the hint, not the two options: "for" makes the user find `por` or `para` alone, while "por/para" is a coin toss. Then add contrast pairs:
- `La sopa {{c1::está::is}} fría, caliéntala.` extra: a state, not what kind of thing it is
- What is the difference: `es aburrido` / `está aburrido`? → He is boring / he is bored
- What is the difference: `es listo` / `está listo`? → He is clever / he is ready
- `Gracias {{c1::por::for}} tu ayuda.` extra: por = cause
- `Este regalo es {{c1::para::for}} ti.` extra: para = recipient
- `Cuando {{c1::era::ser, yo}} niño, vivía en un pueblo.` extra: background, so imperfect
- `Ayer {{c1::compré::comprar, yo}} un coche.` extra: a finished event, so preterite

For the two past tenses, add their cards alternately (one preterite, one imperfect), not in two blocks; reviews then mix them. This is what worked best in a study of learners of Spanish.

**Subjunctive.** Card the triggers with their sentence: `Quiero que {{c1::vengas::venir, tú}}.` `Cuando {{c1::llegues::llegar, tú}}, llámame.` Add contrasts: `Creo que viene` / `No creo que venga`.

**Verbs like gustar**: card them as chunks: "I like dogs" → `Me gustan los perros`. Extra: the dogs are the subject, so `gustan`.

**Verb + preposition**: `soñar con`, `pensar en`, `depender de`, `acordarse de`. Cloze the preposition.

**False friends** get a card each: `embarazada` → pregnant (not embarrassed); `éxito` → success (not exit); `actualmente` → currently (not actually); `asistir a` → to attend.

**Words that change by region** need a label: `coche` (Spain), `carro` (much of Latin America). `coger` is ordinary in Spain and vulgar in much of Latin America.

## Other languages

- **Other scripts** (Greek, Russian, Japanese, Arabic): learn letters with sound first, then words. Card confusable characters against each other.
- **Tones and hard sounds**: use audio on the front and ask which word it was.
- **Cases**: card the preposition with its case inside a phrase, not a table.
- **German nouns**: article and plural with the noun.
- **Chinese characters and kanji**: separate cards for meaning and reading, with a word that uses the character.

## Pacing

Five to fifteen new words a day is sustainable for most people. Words learned on purpose fade fast without reviews: in 22 studies people could still recall the meaning of about 39% on later tests, against 60% right after learning. So better five words that get reviewed than twenty that don't. Cards make words familiar; reading, listening and talking make them usable. If review time crowds those out, add fewer cards.
