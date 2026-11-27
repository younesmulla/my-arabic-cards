from __future__ import annotations

import os
import tempfile

import pytest

from my_arabic_cards.audio_controller import AudioController
from my_arabic_cards.flashcard_ui import FlashcardUI
from my_arabic_cards.local_sqlite_cache import LocalSQLiteCache
from my_arabic_cards.main import run_demo
from my_arabic_cards.models import (
    Flashcard,
    Learner,
    PronunciationAttempt,
    SpacedRepetitionQueue,
    VocabularyDeck,
)
from my_arabic_cards.speech_server import SpeechServer


def test_flashcard_flip_and_audio_speed() -> None:
    card = Flashcard(
        cardId="c-1",
        englishWord="Thank you",
        arabicScript="شكراً",
        transliteration="Shuk-ran",
        exampleSentence="شكراً جزيلاً.",
        referenceAudioUrl="audio/shukran.mp3",
    )
    back = card.flipCard()
    assert back["side"] == "arabic"
    assert back["arabicScript"] == "شكراً"
    front = card.flipCard()
    assert front["side"] == "english"
    assert "Normal (1.0x)" in card.playAudio(1.0)
    assert "Slow (0.75x)" in card.playAudio(0.75)


def test_vocabulary_deck_clamps_batch_size() -> None:
    cards = [
        Flashcard(
            cardId=f"c-{idx}",
            englishWord=f"Word {idx}",
            arabicScript="كلمة",
            transliteration="Ka-li-ma",
            exampleSentence="جملة",
            referenceAudioUrl="audio/word.mp3",
        )
        for idx in range(12)
    ]
    deck = VocabularyDeck(
        deckId="deck-test",
        topicName="Test Topic",
        difficultyLevel="Beginner",
        cards=cards,
    )
    assert len(deck.getSessionBatch(2)) == 5
    assert len(deck.getSessionBatch(15)) == 10


def test_spaced_repetition_queue_and_learner_profile() -> None:
    learner = Learner(audioRetentionConsent=False)
    assert learner.takePlacementTest([True, True, True, True, True]) == "Advanced"
    assert learner.selectLevelManually("intermediate") == "Intermediate"
    with pytest.raises(ValueError):
        learner.selectLevelManually("Expert")

    assert learner.starFlashcard("c-g1") is True
    assert learner.starFlashcard("c-g1") is False
    assert learner.toggleDarkMode() is True

    queue = SpacedRepetitionQueue()
    card = Flashcard(
        cardId="c-g3",
        englishWord="Thank you",
        arabicScript="شكراً",
        transliteration="Shuk-ran",
        exampleSentence="شكراً جزيلاً.",
        referenceAudioUrl="audio/shukran.mp3",
    )
    queue.addCardToPractice(card)
    assert queue.mispronunciationCount == 1
    assert len(queue.getDailyReviewCards()) == 1


def test_pronunciation_attempt_record_and_cleanup() -> None:
    attempt = PronunciationAttempt()
    with tempfile.TemporaryDirectory() as tmp_dir:
        file_path = attempt.recordVoice("Shuk-ran", temp_dir=tmp_dir)
        assert os.path.exists(file_path)
        assert attempt.deleteLocalAudio() is True
        assert not os.path.exists(file_path)


def test_end_to_end_grading_and_sqlite_progress() -> None:
    learner = Learner(audioRetentionConsent=False)
    cache = LocalSQLiteCache(db_path=":memory:")
    speech_server = SpeechServer(card_lookup=cache.getCardTransliterationMap())
    controller = AudioController(
        cache=cache, speech_server=speech_server, learner=learner
    )
    ui = FlashcardUI(
        learner=learner, cache=cache, audio_controller=controller
    )

    batch = ui.selectTopicDeck("deck-greetings", batchSize=5)
    assert len(batch) == 5

    almost_res = ui.tapRecordAndPronounce("c-g3", "Shuk-ron")
    assert almost_res["verdict"] in ("Almost correct", "Try again")

    correct_res = ui.tapRecordAndPronounce("c-g3", "Shuk-ran")
    assert correct_res["verdict"] == "Correct"
    assert learner.totalPoints == 10
    assert cache.getProgressStats("deck-greetings")["mastered"] == 1


def test_run_demo_executes_cleanly() -> None:
    run_demo()
