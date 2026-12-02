# PolyLingo datasets

This directory contains **educational demo datasets** intended for project demonstration, exploratory analysis, and future model training.

## Files
- `multilingual_intent_dataset.csv` — 600 labeled examples across six intent categories and five language groups. Includes a train/test split.
- `language_detection_dataset.csv` — 125 labeled examples for English, Hindi, Telugu, Gujarati, and code-mixed text. Includes a train/test split.
- `parallel_translation_examples.csv` — 160 illustrative parallel phrase rows in English, Hindi, Telugu, and Gujarati.

## Important academic transparency note
These are synthetic and curated educational examples generated for this project. They are **not** a downloaded benchmark, not a user-message corpus, and not professionally validated translations. Do not describe them as real-world collected data or report model accuracy as if it came from an independently collected benchmark. If you train a classifier, document preprocessing, split, evaluation metrics, and limitations.

## Suggested faculty demo
1. Open the CSV files in Excel or VS Code.
2. Show `text`, `intent`, and `language_group` in the intent dataset.
3. Show the `split` column and explain train/test separation.
4. Show the parallel phrase columns in the translation examples.
5. Explain that the current Groq chatbot uses an LLM prompt; these datasets are included as project data assets and are not automatically used by the current chat route.

## Data dictionary
### multilingual_intent_dataset.csv
- `id`: unique row identifier
- `text`: example input
- `intent`: target intent label
- `language_group`: `en`, `hi`, `te`, `gu`, or `mix`
- `split`: `train` or `test`
- `source`: transparency label for synthetic origin

### language_detection_dataset.csv
- `id`: unique row identifier
- `text`: example utterance
- `language_label`: target language group
- `script`: rough script category
- `split`: `train` or `test`
- `source`: transparency label for synthetic origin

### parallel_translation_examples.csv
- `id`: unique row identifier
- `english`, `hindi`, `telugu`, `gujarati`: aligned illustrative phrases
- `source`: transparency label
- `review_status`: warning that phrases need native-speaker validation
