"""Títulos impressos em versaletes: o OCR devolve tudo em maiúsculas."""

import re

SMALL = {
    "a", "à", "ao", "aos", "as", "às", "com", "como", "contra", "da", "das", "de", "do", "dos",
    "e", "em", "entre", "na", "nas", "no", "nos", "o", "os", "ou", "para", "pela", "pelas",
    "pelo", "pelos", "por", "que", "se", "sem", "sob", "sobre", "um", "uma",
}  # fmt: skip
ACRONYMS = {"CA", "CD", "D&D", "DM", "ND", "PC", "PL", "PO", "PP", "PV", "XP"}
FIXED = {"CDS": "CDs", "DMS": "DMs", "PNJ": "PNJ", "PNJS": "PNJs", "PN)": "PNJ", "PN]": "PNJ"}


def title_case(text: str) -> str:
    result = []
    opens = True
    for word in text.split():
        core = word.strip(".,:;?!()*“”").upper()
        if core in FIXED or word in FIXED:
            fixed = FIXED.get(word, FIXED.get(core, word))
            word = fixed if word in FIXED else word.upper().replace(core, fixed)
        elif core in ACRONYMS:
            word = word.upper()
        elif re.search(r"[^\W\d_]", word):
            lower = word.lower()
            word = lower if lower in SMALL and not opens else _capitalize(lower)
        result.append(word)
        opens = word[-1] in ":?!."
    # A primeira letra do alfabeto não é o artigo.
    return " ".join(result).replace(" de a a Z", " de A a Z")


def _capitalize(word: str) -> str:
    position = next(i for i, letter in enumerate(word) if letter.isalpha())
    return word[:position] + word[position].upper() + word[position + 1 :]
