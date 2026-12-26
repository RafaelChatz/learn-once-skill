#!/usr/bin/env python3
"""Check words and find example sentences in open sources. Needs only Python 3 and the internet.

`word` reads English Wiktionary (CC BY-SA), `sentences` reads Tatoeba (each sentence has its own licence), `rank` uses
FrequencyWords, counted in film subtitles (CC BY-SA). Languages are given as codes: es, el, en, fr, de, it, pt ...
"""
import argparse, html, json, os, re, sys, urllib.error, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode

CACHE = Path(os.environ.get("XDG_CACHE_HOME") or "~/.cache").expanduser() / "study-skills"
NAMES = {"es": "Spanish", "el": "Greek", "en": "English", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese", "nl": "Dutch", "sv": "Swedish",
         "da": "Danish", "no": "Norwegian_Bokmål", "fi": "Finnish", "pl": "Polish", "cs": "Czech", "ru": "Russian", "uk": "Ukrainian", "tr": "Turkish", "ar": "Arabic",
         "he": "Hebrew", "ja": "Japanese", "ko": "Korean", "zh": "Chinese", "ro": "Romanian", "hu": "Hungarian", "bg": "Bulgarian", "ca": "Catalan", "la": "Latin", "sq": "Albanian"}
TATOEBA = {"es": "spa", "el": "ell", "en": "eng", "fr": "fra", "de": "deu", "it": "ita", "pt": "por", "nl": "nld", "sv": "swe", "da": "dan", "no": "nob", "fi": "fin", "pl": "pol",
           "cs": "ces", "ru": "rus", "uk": "ukr", "tr": "tur", "ar": "ara", "he": "heb", "ja": "jpn", "ko": "kor", "zh": "cmn", "ro": "ron", "hu": "hun", "bg": "bul", "ca": "cat", "la": "lat", "sq": "sqi"}
KINDS = "Noun|Proper noun|Verb|Adjective|Adverb|Pronoun|Preposition|Conjunction|Interjection|Article|Determiner|Numeral|Phrase|Prepositional phrase|Proverb|Particle|Contraction|Participle|Idiom|Letter|Prefix|Suffix"
VOID = {"link", "meta", "br", "img", "hr", "input", "source", "track", "wbr"}


class Problem(Exception):
    pass


def fetch(address):
    request = urllib.request.Request(address, headers={"User-Agent": "study-skills/1.0 (personal study tool)"})
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.read(20_000_000).decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ""
        raise Problem(f"{address.split('/')[2]} answered with error {e.code}. Try again later, or use another dictionary.")
    except OSError:
        raise Problem(f"{address.split('/')[2]} can't be reached. Is there internet?")


class Meanings(HTMLParser):
    """The text of the items of the first list. Examples, quotes and synonyms are lists inside it and left out."""

    def __init__(self):
        super().__init__()
        self.stack, self.items, self.skip, self.done = [], [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag in VOID or self.done:
            return
        self.stack.append(tag)
        if self.skip or tag in ("dl", "ul", "style", "table") or tag == "sup":
            self.skip += 1
        elif tag == "li":
            self.items.append(("   " * (self.stack.count("ol") - 1), []))

    def handle_endtag(self, tag):
        if tag in VOID or self.done or tag not in self.stack:
            return
        while self.stack:
            last = self.stack.pop()
            self.skip = max(0, self.skip - 1)
            if last == tag:
                break
        self.done = not self.stack

    def handle_data(self, data):
        if self.items and not self.skip and not self.done:
            self.items[-1][1].append(data)


def plain(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", text)).split())


def look_up(word, lang):
    page = fetch("https://en.wiktionary.org/api/rest_v1/page/html/" + quote(word.replace(" ", "_"), safe=""))
    found = re.search(rf'<h2[^>]*id="{re.escape(NAMES[lang])}"[^>]*>', page)
    if not found:
        others = [c for c, n in NAMES.items() if re.search(rf'<h2[^>]*id="{re.escape(n)}"', page)]
        return f"{word}: not found as {NAMES[lang]}" + (f" (it exists in: {', '.join(others)})" if others else "") + ". Check the spelling and accents, or another dictionary."
    part = page[found.end():]
    part = part[:next((m.start() for m in re.finditer(r"<h2[ >]", part)), len(part))]
    sounds = [s for s in dict.fromkeys(re.findall(r'<span class="IPA[^"]*"[^>]*>([^<]+)<', part)) if s[:1] in "/["]
    out = [f"{word} ({NAMES[lang]})" + (f"  sounds: {' '.join(sounds[:3])}" if sounds else "")]
    heads = list(re.finditer(r"<h[3-5][^>]*>(.*?)</h[3-5]>", part))
    for n, head in enumerate(heads):
        kind = plain(head[1])
        body = part[head.end():heads[n + 1].start() if n + 1 < len(heads) else len(part)]
        if not re.fullmatch(KINDS, kind):
            continue
        line = re.search(r'<span class="headword-line".*?(?=</p>|<ol)', body, re.S)
        out.append(f"  {kind}: {plain(line[0]) if line else word}")
        if "<ol" in body:
            reader = Meanings()
            reader.feed(body[body.index("<ol"):])
            texts = [(indent, " ".join("".join(t).split())) for indent, t in reader.items]
            texts = [f"     {indent}- {t}" for indent, t in texts if t]
            out += texts[:8] + ([f"     and {len(texts) - 8} more"] if len(texts) > 8 else [])
    return "\n".join(out + [f"  https://en.wiktionary.org/wiki/{quote(word.replace(' ', '_'))}#{NAMES[lang]}"])


def sentences(text, lang, to, most, count):
    query = {"lang": TATOEBA[lang], "q": f'="{text}"' if " " not in text else f'"{text}"', "trans:lang": TATOEBA[to], "trans:is_direct": "yes", "is_unapproved": "no",
             "is_native": "yes", "word_count": f"3-{most}", "sort": "relevance", "limit": count}
    data = json.loads(fetch("https://api.tatoeba.org/unstable/sentences?" + urlencode(query)) or "{}").get("data") or []
    out = []
    for s in data:
        other = next((t["text"] for t in s.get("translations") or [] if t.get("lang") == TATOEBA[to]), "")
        out.append(f"- {s['text']} → {other}  (Tatoeba {s['id']}, {s.get('owner') or 'unknown'}, {s.get('license') or 'no licence given'})")
    return "\n".join(out) or f"No sentences by native speakers with {text!r}. Try another form of the word, or --most-words 15."


def rank(words, lang):
    file = CACHE / f"frequency-{lang}.txt"
    if not file.exists():
        text = fetch(f"https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/{lang}/{lang}_50k.txt")
        if not text:
            raise Problem(f"No frequency list for {lang}.")
        CACHE.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
    places = {}
    for n, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
        places.setdefault(line.split(" ")[0].casefold(), n)
    return "\n".join(f"{w}: {places.get(w.casefold(), 'not among the 50,000 most frequent forms')}" for w in words)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("word", help="kind of word, gender, sound and meanings, from Wiktionary")
    p.add_argument("words", nargs="+", metavar="WORD")
    p.add_argument("--lang", required=True, choices=NAMES, metavar="CODE")
    p = commands.add_parser("sentences", help="short sentences by native speakers, with a translation")
    p.add_argument("text", help="a word in the exact form, or several words that belong together")
    p.add_argument("--lang", required=True, choices=TATOEBA, metavar="CODE")
    p.add_argument("--to", default="en", choices=TATOEBA, metavar="CODE", help="language of the translation; default: en")
    p.add_argument("--most-words", type=int, default=8)
    p.add_argument("--count", type=int, default=8, choices=range(1, 31), metavar="1-30")
    p = commands.add_parser("rank", help="how frequent each word form is: 1 is the most frequent")
    p.add_argument("words", nargs="+", metavar="WORD")
    p.add_argument("--lang", required=True, choices=NAMES, metavar="CODE")
    a = parser.parse_args()
    try:
        if a.command == "word":
            print("\n".join(look_up(w, a.lang) for w in a.words))
        elif a.command == "sentences":
            print(sentences(a.text, a.lang, a.to, a.most_words, a.count))
        else:
            print(rank(a.words, a.lang))
    except (Problem, OSError, ValueError, KeyError) as e:
        print(e if isinstance(e, Problem) else f"The answer couldn't be read: {e!r}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
