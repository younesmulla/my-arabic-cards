# My Arabic Cards

A modular Python application for bilingual Arabic-English vocabulary flashcards, local SQLite caching, spaced repetition scheduling, and syllable-level pronunciation evaluation.

## Features

- **Topic-Based Vocabulary Decks**: Organized across five everyday domains (`Greetings`, `Campus Admin`, `Directions`, `Taxis`, and `Restaurants`) with difficulty filtering (`Beginner`, `Intermediate`, `Advanced`) and 5-to-10 card study batches.
- **Bilingual Flashcards & Reference Audio**: Two-sided cards pairing English prompts with Arabic script, transliteration, contextual examples, and normal (`1.0x`) or slow (`0.75x`) playback modes.
- **Syllable-Level Pronunciation Grading**: Evaluates spoken attempts against target transliterations and highlights mispronounced syllables while avoiding false negatives.
- **Adaptive Spaced Repetition**: Automatically schedules missed flashcards for review while tracking daily streaks, points, and deck mastery.
- **Privacy-First Voice Handling**: Deletes temporary local `.wav` recordings immediately after grading unless the learner explicitly enables audio retention.

## Repository Structure

```text
my-arabic-cards/
├── .github/workflows/ci-cd.yml
├── src/my_arabic_cards/
│   ├── __init__.py
│   ├── models.py
│   ├── speech_server.py
│   ├── local_sqlite_cache.py
│   ├── audio_controller.py
│   ├── flashcard_ui.py
│   └── main.py
├── tests/
│   └── test_my_arabic_cards.py
├── Dockerfile
├── Procfile
├── render.yaml
├── pyproject.toml
└── requirements.txt
```

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

Run the interactive session simulation:

```bash
python -m my_arabic_cards.main
```

## Running Tests & Linting

```bash
ruff check src tests
pytest -v
```

## Container & Cloud Deployment (Render)

Build and run with Docker:

```bash
docker build -t my-arabic-cards .
docker run --rm my-arabic-cards
```

For automated deployment on **Render**, connect the repository using `render.yaml` and configure the `RENDER_DEPLOY_HOOK_URL` secret in your GitHub repository settings.
