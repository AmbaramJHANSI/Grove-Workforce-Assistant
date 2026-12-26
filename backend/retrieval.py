"""High precision topic routing, followed by lexical and optional dense ranking."""

import re
from functools import lru_cache
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .catalog import BOOK

TOPICS = {
    "H01": r"annual leave(?:s)?|vacations?|pto|paid time off|holidays?|earned leave",
    "H02": r"sick(?:ness)?|ill(?:ness)?|unwell|fever|medical leave",
    "H03": r"wfh|remote(?:ly)?|home office|work(?:ing)? from home|work at home|hybrid|onsite|on site|office (?:attendance|days|schedule|policy)|(?:days?|come|go|work|be).{0,18}office",
    "H04": r"(?:learning|training|education|course|certification) (?:budget|allowance|costs?|reimbursement|fees?|funding)|tuition|certification|(?:claim|pay|reimburse\w*).{0,25}(?:course|training)|learning and development budget",
    "H05": r"travel|trips?|taxi|hotel|flight|mileage",
    "H06": r"parent(?:al|s)?|maternity|paternity|adoption|childbirth|baby",
    "H07": r"laptop|loaner|hardware|equipment|device repair",
    "H08": r"refer(?:ral|rals)?|recommend a candidate",
    "H09": r"appraisals?|performance reviews?|review cycle|self assessment",
    "H10": r"pay ?slips?|salary slip|payroll documents|tax form",
    "H11": r"comp(?:ensatory)? (?:off|time)|time off in lieu|overtime|weekend work",
    "H12": r"conferences?|event registration",
}
DOCS = BOOK.entries
TEXT = [f"{d.title} {d.keywords} {d.text}" for d in DOCS]
INDEX = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
MATRIX = INDEX.fit_transform(TEXT)


def topics(q):
    q = re.sub("[^a-z0-9]+", " ", q.lower()).strip()
    if re.search(r"\b(balance|remaining|left|unused|used up)\b", q) and re.search(
        r"leave|pto|vacation|budget|days", q
    ):
        return (
            [],
            "I cannot access personal balances. Check the employee portal for your remaining allowance.",
        )
    hits = [code for code, p in TOPICS.items() if re.search(r"\b(?:" + p + r")\b", q)]
    if not hits and re.search(r"\b(leave|time off)\b", q):
        return (
            [],
            "Which type of leave do you mean — annual, sick, new parent or compensatory time?",
        )
    if not hits and re.search(r"reimburs|receipts?|expenses?", q):
        return [], "Is this a training claim or a business travel expense?"
    return hits, ""


@lru_cache(maxsize=2)
def vectors(embed, model):
    return embed("embed", model=model, input=TEXT)["embeddings"]


def rank(q, ids, embed, model):
    scores = cosine_similarity(INDEX.transform([q]), MATRIX)[0]
    notes = []
    if model:
        try:
            dense = cosine_similarity(
                embed("embed", model=model, input=[q])["embeddings"],
                vectors(embed, model),
            )[0]
            if dense.shape != scores.shape:
                raise ValueError()
            scores = 0.65 * scores + 0.35 * dense
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
            RuntimeError,
        ):
            notes.append("Using keyword retrieval.")
    # Explicit topics take precedence. Unrecognized queries require strong textual evidence.
    results = []
    for i in np.argsort(-scores):
        d = DOCS[i]
        if d.id in ids or (not ids and scores[i] >= 0.48 and not results):
            results.append([d.id, d.title, d.text])
    return results, notes
