# StudyLens AI

**Study what matters, not everything.**

An experimental AI-powered, syllabus-aware study material filter that prioritizes relevant notes, flags uncertain content and helps students avoid unrelated material without deleting their sources.

## What works today

The first version is a lightweight lexical NLP baseline, not a trained neural language model. It uses TF-IDF-style word weighting fitted to the syllabus and cosine similarity to rank note paragraphs against individual syllabus topics. No external libraries, account, API key, or network connection is required.

## Run the local browser app

Requires Python 3.10 or newer. No packages to install.

```bash
python app.py
```

Open http://127.0.0.1:8000 on the same computer. Paste syllabus topics and notes or load the fictional DBMS example. Relevant results are expanded by default; review and low-relevance sections remain available. The server binds to localhost only and does not store submissions. This is a local prototype, not a deployed service.

Six local HTTP checks passed: home page, demo results, custom input, escaping HTML, missing syllabus and missing notes. Browser visual rendering has not been tested.

## Run the command-line model

Requires Python 3.10 or newer.

```bash
python studylens.py
python studylens.py --self-test
python studylens.py --syllabus examples/syllabus.txt --notes examples/notes.txt
```

Provide a UTF-8 syllabus with one topic per line and UTF-8 notes with blank lines separating paragraphs. For now, PDF/DOCX material must be converted to text first. The program prints JSON with the original paragraph, relevance category, similarity, best-matching topic, and matching terms. It does not modify or delete the input files.

## Decision logic

- Similarity >= 0.30: keep.
- Similarity >= 0.10 but < 0.30: review.
- Similarity < 0.10: low relevance.
- Empty or stopword-only notes: review.

The thresholds are provisional heuristics, not validated cutoffs. A similarity score is not a probability, accuracy estimate, or exam prediction. Low relevance can still include useful background, paraphrases, diagrams, prerequisites or material using different vocabulary. Always allow students to inspect every category. The model does not validate factual correctness or distinguish authoritative sources.

## Demonstration

The synthetic DBMS sample contains three relevant paragraphs, one review item, and one unrelated paragraph. Nine automated unit checks cover basic scoring, categorization, empty/invalid inputs, source preservation, and batch independence. These checks establish basic functionality only; they do not establish generalization or real-world accuracy.

## Next milestones

1. Collect and label a consented or openly licensed evaluation set, separating tuning and held-out data by source document. Include paraphrases, examples, prerequisites, and misleading shared keywords.
2. Add PDF extraction with page references and a review-first student interface. Flag empty/scanned pages rather than silently dropping them.
3. Compare a semantic embedding model against the lexical baseline; evaluate relevant-content recall, precision, false exclusions, and review rate before selecting thresholds.
4. Add duplication detection, syllabus coverage tracking and optional question-bank alignment. Do not infer likely marks or exam topics without evidence. Preserve sources and student overrides.

## Privacy

The current prototype runs locally, with no external service calls. Do not publish private or copyrighted student notes in a public repository. Only fictional example inputs are bundled.
