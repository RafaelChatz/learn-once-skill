# Learning a language: sources, plan and lessons

The same file is in the `flashcards` and `second-brain` skills. For anyone learning a language ("teach me Spanish", "Spanish flashcards", "a lesson on the past tenses"). The cards themselves are described in `languages.md` of the `flashcards` skill.

Contents: starting · finding sources · the plan · five kinds of lessons · a grammar page · cards from a page · Spanish from Greek · outside the cards · commands

## Starting

1. **Ask once, in one message**: how much they know, what for (travel, talking, reading, an exam), which variety (Spain, Mexico ...), and which languages they speak well. Keep it: `study.py feedback "Spanish: complete beginner, wants to talk, Spain, speaks Greek and English" 'Spanish' --always`.
2. **Find the sources** (below) and save them.
3. **Make the plan** for one stretch, 6-10 lessons. Save it and the sources straight away, without asking: a list is easy to change. Then show it in at most 120 words, and start with the first lesson, unless they only wanted the plan:

   > **After this stretch you can** introduce yourself and order in a bar.
   > 1. Sounds · 2. Phrases: greetings · 3. Grammar: `ser` · 4. Words ...
   >
   > I follow *Libro Libre* (free textbook) and check with the syllabus of the Instituto Cervantes. Do you have a book of your own? Then I'll follow that.

## Finding sources

**Look for them yourself; don't write a course from memory.** Language models know a lot but tested below native level in grammar, and a beginner can't see which sentence is wrong. A course also needs an order without gaps, and that has been worked out already. But choose once, and few: one source for each job. Five textbooks mean five orders.

| Job | What to take | For Spanish (opened 2026-12-26) |
|---|---|---|
| **What belongs to which level** | The official syllabus of the language | [Plan curricular del Instituto Cervantes](https://cvc.cervantes.es/ensenanza/biblioteca_ele/plan_curricular/indice.htm): [grammar A1-A2](https://cvc.cervantes.es/ensenanza/biblioteca_ele/plan_curricular/niveles/02_gramatica_inventario_a1-a2.htm), with sounds, functions ("greeting") and topics on sister pages, up to C2. Free to read, copyright of the institute |
| **Order, explanations, texts** | One open textbook, or the book the user has | [Libro Libre](https://human.libretexts.org/Bookshelves/Languages/Spanish/First-year_Spanish_Bookshelf/Libro_Libre_-_Beginning_Spanish_(Huebener)) (CC BY-NC-SA, first year, explained in English); more at [COERLL](https://coerll.utexas.edu/coerll/materials/language/spanish/) |
| **Is this word right?** | A dictionary | `language.py word` (Wiktionary) |
| **How do people say it?** | Sentences by native speakers | `language.py sentences` (Tatoeba) |
| **Is it worth learning now?** | A frequency list | `language.py rank` |

**Another language**: look in the [Open Textbook Library](https://open.umn.edu/opentextbooks/subjects/languages), [COERLL](https://coerll.utexas.edu/), [LibreTexts](https://human.libretexts.org/Bookshelves/Languages) and [Wikibooks](https://en.wikibooks.org/wiki/Subject:Languages), and search for "official syllabus A1" or the exam's word list. For definitions in Greek: the [Triantafyllidis dictionary](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/). A book the user owns or takes in class always comes first: then the lessons follow that.

- **Which books are fine**: with an open licence (Creative Commons), in the public domain, free on the site of the author or an institute, or the user's own. Never a copy that somebody put online without permission, however easy to find. If the licence isn't stated, only link to it.
- **Free isn't the same as good.** Books in the public domain are old: the FSI course is from the 1950s. Use such a book for drills at most, and check its words.
- **Is it any good?** Open one lesson before you choose: clear explanation, natural sentences, sound recordings, answers to the exercises. Two that say the same about one point are enough; settle doubts with the syllabus or an academy's grammar.
- **Save them**: `study.py source 'Libro Libre' 'Spanish' --at '...'`, with `--next` for the place. Tell the user in one line what you chose and why.
- **Read only the part for the next 2-3 lessons**, a page at a time, and gather its points (`gathering.md`). Use your own words and your own or Tatoeba's sentences. If the user shares a deck or page later, credits must stay with it: that is what these licences ask for.

## The plan

Lay the syllabus beside the textbook: the textbook gives the order, the syllabus shows what is missing and what can wait. Put the lessons on the list with `plan`, `--source` and the place in it.

- **Give each stretch something the user can do at its end**: "introduce yourself and ask where someone is from", not "present tense". Then choose the words, phrases and grammar needed for it.
- **Mix the kinds of lessons** below, for example: phrases, words, grammar, words, grammar, practice. No ten grammar lessons in a row.
- **Grammar builds on grammar**: note it with `needs`. For Spanish, all past tenses are A2, so not in the first stretch.
- **Words** keep their one list, `Spanish words` (`spanish::vocabulary`), without themes. Take the ones the next grammar page and practice lesson need, then frequent ones.

## Five kinds of lessons

| Kind | What is made | Content |
|---|---|---|
| **Sounds** | A short page, a few cards | First lesson: how letters are read, and the sounds that their own language doesn't have or doesn't tell apart. With links to recordings: many Wiktionary pages have one. Later: pairs of similar words |
| **Phrases** | Only cards | 5-8 whole phrases for a situation, both directions. No analysis yet |
| **Words** | Only cards | About 10, each checked |
| **Grammar** | Page and cards | One point, below |
| **Practice** | No page. Cards only from mistakes | After every 2-3 grammar lessons: a short text from words they know with 3 questions, then they write 3-5 sentences about themselves. Correct them kindly, explain the pattern behind a mistake, and make a card of the corrected sentence |

The practice lesson is the one that gets skipped, and the one that turns knowledge into use. Mark it with `add ... --make cards`.

## A grammar page

It follows `writing.md` of `second-brain`, with these parts:

1. **In short**: what the form is for, in one sentence, with one example.
2. **Look first**: 4-6 short sentences with translations, the form in bold, and one question: "What changes, and when?"
3. **The rule**: in plain words, with a table of only the forms needed now. Don't leave the user to guess it: in most studies that compared them, explaining the rule worked as well as letting learners discover it, or better.
4. **In your language**: how a language they know says the same, where it matches and where it misleads. Studies found that this helps, also weeks later. Choose the closest language, not automatically English.
5. **Easy to confuse** and **Common mistakes**, each with a wrong and a right sentence.
6. **Check yourself**: 2 questions to understand (what does this sentence mean, why this form?), 3 to produce (complete, translate, change the person). Answers folded.
7. **My notes**: "Three sentences about yourself with this form:".

Only words the user knows, or with their meaning beside them: grammar and unknown words at once is too much. Every sentence must be natural: from Tatoeba or the textbook, or checked.

## Cards from a page

6-10 cards, and never the table:

- **Understand and produce.** Some cards go from the sentence to its meaning, some ask for the form. Practice in understanding shows first; practice in producing pays off later, when speaking.
- **One rule, several sentences.** At least three cards with different words, or they remember the sentence and not the rule.
- **One card on the choice**: "Why `era` and not `fue` here?"
- **Everything else stays on the page.** Failing the same form again and again? Improve the page and practise, don't add cards.

## Spanish from Greek

Greek is often closer to Spanish than English is. Use it when the user speaks it.

| Spanish | Greek | |
|---|---|---|
| `pinté` / `pintaba` | έβαψα / έβαφα (αόριστος / παρατατικός) | The same choice in most cases. English has nothing like it, so explain the two past tenses through Greek |
| `he pintado` | έχω βάψει | The same idea, but Spain uses it more: `hoy he comido` |
| `levantar` / `levantarse` | σηκώνω / σηκώνομαι | Often the same, but not always: αυξάνονται is `aumentan`, αποτελείται από is `consiste en` or `consta de`, without `se` |
| `el`, `la`, `un`, verbs without `yo` | ο, η, ένας, no εγώ | Used in much the same way. **The gender of a word isn't the same**: `la calle`, but ο δρόμος. For beginners that causes many errors |
| `de` / `desde` | από | One Greek word, two Spanish ones |
| `por` / `para` | για | The same |
| `a` / `en` | σε | The same: `voy a Madrid`, `estoy en Madrid` |
| `a` / `hacia` | προς | The same |
| `más alto que` | πιο ψηλός **από** | Not `de` |
| `hay` / `tiene` / `está` | έχει, υπάρχει, είναι | `Al lado de la cama hay una lámpara`, not `está una lámpara` |
| `ser` / `estar` | είμαι | One Greek verb, two Spanish ones |

In studies of Greek speakers' texts, articles, verb forms and adjectives caused most errors at the start; from A2 on it was verbs and prepositions, and prepositions stayed first even at C1. So put prepositions on cards in whole phrases from the beginning.

## Outside the cards

Cards and pages are the smaller half. A respected rule of thumb gives a language four equal parts: understanding (reading, listening), speaking and writing, study of words and grammar, and getting faster with what is known. All that this skill makes belongs to the third.

- Say so once at the start, and suggest one thing that fits their level: a graded reader, a slow podcast, a video with subtitles **in the language they learn**, a conversation partner.
- When they bring something from there (a sentence, a song, a video), make the lesson from it (`gathering.md`): it beats any list.
- Sounds need ears: several different voices, and someone or something that corrects them. Neither cards nor pages can do that.

## Commands

```bash
python3 "<skill-dir>/scripts/language.py" word mano problema --lang es           # gender, sound, meanings; several words at once
python3 "<skill-dir>/scripts/language.py" sentences 'tengo ganas de' --lang es --to en   # short, by native speakers, with their translation
python3 "<skill-dir>/scripts/language.py" rank mano problema --lang es            # 1 is the most frequent form
```

- A form such as `embarazada` only says "feminine of embarazado": look that up as well.
- `sentences` looks for the exact form: `tengo`, not `tener`. Many voices write there, so check the translation and leave out odd or regional sentences. If one goes on a card, name it in `extra`: "Tatoeba 1302449".
- `rank` counts film subtitles: good for everyday words, not for formal ones. Below about 3,000 is worth learning early.
- Not found, or a site is down: use another dictionary, and don't fill in from memory without saying so.
