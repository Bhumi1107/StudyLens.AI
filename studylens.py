"""StudyLens: syllabus-aware lexical relevance baseline (Python 3.10+).

Run: python studylens.py
Real text: python studylens.py --syllabus syllabus.txt --notes notes.txt
Checks: python studylens.py --self-test
Syllabus: one topic per line. Notes: paragraphs separated by blank lines.
Scores are cosine similarity, not probabilities. Never deletes input notes.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re

STOP = set("a an the is are was were be been being of to in on for and or as by with from that this it can will should at which what how about into".split())


def tokens(text):
    return [w for w in re.findall(r"[^\W_]+", text.casefold()) if w not in STOP]


class StudyLens:
    def __init__(self, topics, keep=0.30, review=0.10):
        self.topics = [t.strip() for t in topics if t.strip()]
        if not self.topics or any(not tokens(t) for t in self.topics):
            raise ValueError("Provide non-empty syllabus topics with meaningful words.")
        if not 0 < review < keep <= 1:
            raise ValueError("Require 0 < review < keep <= 1.")
        self.keep, self.review = keep, review
        n = len(self.topics)
        df = Counter(w for t in self.topics for w in set(tokens(t)))
        self.idf = {w: math.log((1 + n) / (1 + count)) + 1 for w, count in df.items()}
        self.unknown_idf = math.log(1 + n) + 1
        self.vectors = [self.vector(t) for t in self.topics]

    def vector(self, text):
        counts = Counter(tokens(text))
        weights = {w: (1 + math.log(c)) * self.idf.get(w, self.unknown_idf)
                   for w, c in counts.items()}
        norm = math.sqrt(sum(v * v for v in weights.values()))
        return {w: v / norm for w, v in weights.items()} if norm else {}

    def classify(self, text):
        v = self.vector(text)
        scores = [min(1.0, sum(weight * topic.get(w, 0.0) for w, weight in v.items()))
                  for topic in self.vectors]
        best = max(range(len(scores)), key=scores.__getitem__)
        score = scores[best]
        label = "keep" if score >= self.keep else "review" if score >= self.review else "low_relevance"
        # Empty/no meaningful words are not evidence of irrelevance.
        if not v:
            label = "review"
        return {"text": text, "label": label, "similarity": round(score, 4),
                "matched_topic": self.topics[best] if score > 0 else None,
                "matched_terms": sorted(v.keys() & self.vectors[best].keys())}

    def analyze(self, paragraphs):
        return [self.classify(p) for p in paragraphs]


TOPICS = ["SQL queries joins select", "database normalization functional dependencies",
          "transactions ACID properties concurrency"]
NOTES = ["SQL select queries use joins to combine database tables.",
         "Database normalization uses functional dependencies.",
         "Transactions preserve ACID properties during concurrency.",
         "A database may store photographs, travel receipts, and unrelated festival advertisements.",
         "Photosynthesis converts sunlight into chemical energy."]


def self_test():
    import unittest

    class Checks(unittest.TestCase):
        def setUp(self):
            self.model = StudyLens(TOPICS)

        def test_exact(self):
            self.assertEqual(self.model.classify(TOPICS[0])["similarity"], 1.0)

        def test_demo_relevant(self):
            self.assertEqual([x["label"] for x in self.model.analyze(NOTES[:3])], ["keep"] * 3)

        def test_review(self):
            self.assertEqual(self.model.classify(NOTES[3])["label"], "review")

        def test_unrelated(self):
            r = self.model.classify(NOTES[4])
            self.assertEqual((r["label"], r["matched_topic"]), ("low_relevance", None))

        def test_empty_note(self):
            self.assertEqual(self.model.classify("the and")["label"], "review")

        def test_invalid_syllabus(self):
            with self.assertRaises(ValueError):
                StudyLens([])

        def test_invalid_thresholds(self):
            with self.assertRaises(ValueError):
                StudyLens(TOPICS, keep=0.1, review=0.3)

        def test_preserve_text(self):
            self.assertEqual([x["text"] for x in self.model.analyze(NOTES)], NOTES)

        def test_batch_independence(self):
            self.assertEqual(self.model.analyze(NOTES)[0], self.model.classify(NOTES[0]))

    return unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks)).wasSuccessful()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--syllabus", type=Path)
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return 0 if self_test() else 1
    if bool(args.syllabus) != bool(args.notes):
        parser.error("Provide both --syllabus and --notes, or neither for the demo.")
    try:
        topics = args.syllabus.read_text(encoding="utf-8-sig").splitlines() if args.syllabus else TOPICS
        notes = re.split(r"\n\s*\n", args.notes.read_text(encoding="utf-8-sig").strip()) if args.notes else NOTES
        print(json.dumps(StudyLens(topics).analyze(notes), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
