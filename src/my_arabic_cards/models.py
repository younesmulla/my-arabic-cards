from __future__ import annotations

import os
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional


@dataclass
class FeedbackResult:
    """Pronunciation evaluation result returned by the speech service."""

    verdict: str
    mispronouncedSyllables: List[str] = field(default_factory=list)
    latencySeconds: float = 0.0

    def to_json(self) -> Dict[str, object]:
        return {
            "verdict": self.verdict,
            "mispronouncedSyllables": self.mispronouncedSyllables,
        }


class Flashcard:
    """Bilingual Arabic and English vocabulary flashcard."""

    def __init__(
        self,
        cardId: str,
        englishWord: str,
        arabicScript: str,
        transliteration: str,
        exampleSentence: str,
        referenceAudioUrl: str,
        deckId: str = "",
        difficultyLevel: str = "Beginner",
    ) -> None:
        self.cardId: str = cardId
        self.englishWord: str = englishWord
        self.arabicScript: str = arabicScript
        self.transliteration: str = transliteration
        self.exampleSentence: str = exampleSentence
        self.referenceAudioUrl: str = referenceAudioUrl
        self.deckId: str = deckId
        self.difficultyLevel: str = difficultyLevel
        self._showingArabic: bool = False

    def flipCard(self) -> Dict[str, str]:
        """Toggles between the English front side and the Arabic back side."""
        self._showingArabic = not self._showingArabic
        if self._showingArabic:
            return {
                "side": "arabic",
                "arabicScript": self.arabicScript,
                "transliteration": self.transliteration,
                "exampleSentence": self.exampleSentence,
                "referenceAudioUrl": self.referenceAudioUrl,
            }
        return {
            "side": "english",
            "englishWord": self.englishWord,
        }

    def playAudio(self, speedMultiplier: float = 1.0) -> str:
        """Plays reference audio at normal (1.0x) or slow (0.75x) speed."""
        if speedMultiplier not in (0.75, 1.0):
            speedMultiplier = 1.0
        speed_label = "Slow (0.75x)" if speedMultiplier < 1.0 else "Normal (1.0x)"
        return (
            f"[Audio Playback] Playing {self.referenceAudioUrl} "
            f"for '{self.transliteration}' at {speed_label}"
        )


class VocabularyDeck:
    """Topic-based flashcard deck with difficulty filtering and 5-10 card batches."""

    def __init__(
        self,
        deckId: str,
        topicName: str,
        difficultyLevel: str,
        cards: Optional[List[Flashcard]] = None,
    ) -> None:
        self.deckId: str = deckId
        self.topicName: str = topicName
        self.difficultyLevel: str = difficultyLevel
        self._cards: List[Flashcard] = cards if cards is not None else []
        self.totalCards: int = len(self._cards)

    def addCard(self, card: Flashcard) -> None:
        self._cards.append(card)
        self.totalCards = len(self._cards)

    def getSessionBatch(self, batchSize: int = 10) -> List[Flashcard]:
        """Returns a session batch constrained to 5-10 flashcards."""
        clamped_size = max(5, min(10, batchSize))
        return self._cards[:clamped_size]


class SpacedRepetitionQueue:
    """Schedules missed cards for spaced repetition review."""

    def __init__(self, queueId: Optional[str] = None) -> None:
        self.queueId: str = queueId or f"srq-{uuid.uuid4().hex[:8]}"
        self.nextReviewDate: datetime = datetime.now() + timedelta(days=1)
        self.mispronunciationCount: int = 0
        self._queue: Dict[str, Dict[str, object]] = {}

    def addCardToPractice(self, card: Flashcard) -> None:
        """Adds or updates a mispronounced card in the review queue."""
        self.mispronunciationCount += 1
        existing = self._queue.get(card.cardId)
        card_misses = int(existing["misses"]) + 1 if existing else 1
        interval_hours = max(4, 24 // card_misses)
        next_date = datetime.now() + timedelta(hours=interval_hours)
        self.nextReviewDate = next_date
        self._queue[card.cardId] = {
            "card": card,
            "misses": card_misses,
            "nextReviewDate": next_date,
        }

    def getDailyReviewCards(self) -> List[Flashcard]:
        """Returns all cards due for review within the next 24 hours."""
        cutoff = datetime.now() + timedelta(days=1)
        due_cards: List[Flashcard] = []
        for entry in self._queue.values():
            if entry["nextReviewDate"] <= cutoff:
                due_cards.append(entry["card"])  # type: ignore[arg-type]
        return due_cards


class PronunciationAttempt:
    """Tracks a learner voice recording and its evaluation result."""

    def __init__(
        self,
        attemptId: Optional[str] = None,
        recordedAudio: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        verdict: str = "",
        mispronouncedSyllables: Optional[List[str]] = None,
    ) -> None:
        self.attemptId: str = attemptId or f"att-{uuid.uuid4().hex[:8]}"
        self.recordedAudio: Optional[str] = recordedAudio
        self.timestamp: datetime = timestamp or datetime.now()
        self.verdict: str = verdict
        self.mispronouncedSyllables: List[str] = mispronouncedSyllables or []

    def recordVoice(
        self, simulated_transcript: str = "", temp_dir: Optional[str] = None
    ) -> str:
        """Writes captured audio data to a temporary file path."""
        target_dir = temp_dir or tempfile.gettempdir()
        os.makedirs(target_dir, exist_ok=True)
        filename = os.path.join(target_dir, f"{self.attemptId}.wav")
        payload = simulated_transcript or "captured_arabic_audio_bytes"
        with open(filename, "w", encoding="utf-8") as audio_file:
            audio_file.write(payload)
        self.recordedAudio = filename
        self.timestamp = datetime.now()
        return filename

    def deleteLocalAudio(self) -> bool:
        """Removes the temporary voice recording from disk."""
        if self.recordedAudio and os.path.exists(self.recordedAudio):
            os.remove(self.recordedAudio)
            self.recordedAudio = None
            return True
        self.recordedAudio = None
        return False


class Learner:
    """Learner profile supporting guest practice, placement testing, and progress tracking."""

    VALID_LEVELS = ("Beginner", "Intermediate", "Advanced")

    def __init__(
        self,
        userId: Optional[str] = None,
        proficiencyLevel: str = "Beginner",
        dailyStreak: int = 0,
        totalPoints: int = 0,
        darkModeEnabled: bool = False,
        audioRetentionConsent: bool = False,
    ) -> None:
        self.userId: str = userId or f"guest-{uuid.uuid4().hex[:8]}"
        self.proficiencyLevel: str = proficiencyLevel
        self.dailyStreak: int = dailyStreak
        self.totalPoints: int = totalPoints
        self.darkModeEnabled: bool = darkModeEnabled
        self.audioRetentionConsent: bool = audioRetentionConsent
        self.starredCardIds: List[str] = []
        self.spacedRepetitionQueue: SpacedRepetitionQueue = SpacedRepetitionQueue()

    def takePlacementTest(self, answers: Optional[List[bool]] = None) -> str:
        """Assigns a proficiency level based on placement quiz responses."""
        if not answers:
            answers = [True, True, False, False, False]
        score_ratio = sum(1 for a in answers if a) / len(answers)
        if score_ratio >= 0.8:
            self.proficiencyLevel = "Advanced"
        elif score_ratio >= 0.4:
            self.proficiencyLevel = "Intermediate"
        else:
            self.proficiencyLevel = "Beginner"
        return self.proficiencyLevel

    def selectLevelManually(self, level: str) -> str:
        """Sets the learner proficiency level manually."""
        normalized = level.strip().capitalize()
        if normalized not in self.VALID_LEVELS:
            raise ValueError(
                f"Invalid level '{level}'. Choose from {self.VALID_LEVELS}."
            )
        self.proficiencyLevel = normalized
        return self.proficiencyLevel

    def starFlashcard(self, cardId: str) -> bool:
        """Toggles a flashcard in the learner's saved collection."""
        if cardId in self.starredCardIds:
            self.starredCardIds.remove(cardId)
            return False
        self.starredCardIds.append(cardId)
        return True

    def toggleDarkMode(self) -> bool:
        """Toggles the dark mode theme preference."""
        self.darkModeEnabled = not self.darkModeEnabled
        return self.darkModeEnabled
