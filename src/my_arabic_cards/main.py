from __future__ import annotations

from my_arabic_cards.audio_controller import AudioController
from my_arabic_cards.flashcard_ui import FlashcardUI
from my_arabic_cards.local_sqlite_cache import LocalSQLiteCache
from my_arabic_cards.models import Learner
from my_arabic_cards.speech_server import SpeechServer


def run_demo() -> None:
    print("=== My Arabic Cards: Study Session Simulation ===\n")

    learner = Learner(audioRetentionConsent=False)
    learner.toggleDarkMode()
    assigned_level = learner.takePlacementTest([True, True, False, False, False])
    print(f"Guest User: {learner.userId} | Placement Level: {assigned_level}")
    learner.selectLevelManually("Beginner")

    cache = LocalSQLiteCache(db_path=":memory:")
    speech_server = SpeechServer(card_lookup=cache.getCardTransliterationMap())
    audio_controller = AudioController(
        cache=cache, speech_server=speech_server, learner=learner
    )
    ui = FlashcardUI(
        learner=learner, cache=cache, audio_controller=audio_controller
    )

    print("\n--- Step 1-4: Select Topic Deck ---")
    batch = ui.selectTopicDeck(deckId="deck-greetings", batchSize=5)
    card_id = batch[2]["cardId"]

    print("\n--- Step 5-8: Flip Card ---")
    ui.tapToFlipCard(cardId=card_id)

    print("\n--- Step 9-11: Play Reference Audio ---")
    ui.tapPlayAudio(cardId=card_id, speed=1.0)

    print("\n--- Step 12-15, 18-21: First Attempt (Almost correct) ---")
    ui.tapRecordAndPronounce(cardId=card_id, simulated_pronunciation="Shuk-ron")

    print("\n--- Slow Audio & Star Card ---")
    ui.tapPlayAudio(cardId=card_id, speed=0.75)
    learner.starFlashcard(card_id)

    print("\n--- Step 12-17, 21: Retry Attempt (Correct) ---")
    ui.tapRecordAndPronounce(cardId=card_id, simulated_pronunciation="Shuk-ran")

    print("\n--- Session Progress ---")
    ui.renderProgressBar(deckId="deck-greetings")


if __name__ == "__main__":
    run_demo()
