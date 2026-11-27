from __future__ import annotations

from typing import Dict, List

from my_arabic_cards.audio_controller import AudioController
from my_arabic_cards.local_sqlite_cache import LocalSQLiteCache
from my_arabic_cards.models import Learner


class FlashcardUI:
    """Interactive flashcard presentation layer with syllable feedback and progress tracking."""

    ANSI_RED = "\033[91m"
    ANSI_GREEN = "\033[92m"
    ANSI_RESET = "\033[0m"

    def __init__(
        self,
        learner: Learner,
        cache: LocalSQLiteCache,
        audio_controller: AudioController,
    ) -> None:
        self.learner = learner
        self.cache = cache
        self.audio_controller = audio_controller
        self.audio_controller.attachUI(self)
        self.current_batch: List[Dict[str, str]] = []

    def _theme_tag(self) -> str:
        return "[DARK MODE]" if self.learner.darkModeEnabled else "[LIGHT MODE]"

    def selectTopicDeck(
        self, deckId: str, batchSize: int = 10
    ) -> List[Dict[str, str]]:
        """Loads a 5-10 card batch for the selected deck and displays the first card."""
        self.current_batch = self.cache.fetchBatchCards(
            deckId=deckId, limit=batchSize
        )
        if self.current_batch:
            first_card = self.current_batch[0]
            print(
                f"{self._theme_tag()} [FRONT] English Word: {first_card['englishWord'].upper()}"
            )
        return self.current_batch

    def tapToFlipCard(self, cardId: str) -> Dict[str, str]:
        """Fetches Arabic details from cache and renders the back of the card."""
        details = self.cache.getArabicDetails(cardId)
        print(
            f"{self._theme_tag()} [BACK] Arabic: {details['arabicScript']} | "
            f"Transliteration: {details['transliteration']}\n"
            f"   Example: {details['exampleSentence']}"
        )
        return details

    def tapPlayAudio(self, cardId: str, speed: float = 1.0) -> str:
        """Triggers reference audio playback at the requested speed."""
        return self.audio_controller.playReferenceAudio(
            cardId=cardId, speed=speed
        )

    def tapRecordAndPronounce(
        self, cardId: str, simulated_pronunciation: str
    ) -> Dict[str, object]:
        """Starts voice capture and submits the recording for pronunciation grading."""
        return self.audio_controller.submitPronunciationForGrading(
            cardId=cardId, simulated_pronunciation=simulated_pronunciation
        )

    def showCorrectBadgeAndIncrementRewards(self) -> None:
        """Displays a success badge and increments the learner streak and points."""
        self.learner.dailyStreak += 1
        self.learner.totalPoints += 10
        print(
            f"{self.ANSI_GREEN}[BADGE: Correct!]{self.ANSI_RESET} "
            f"Streak: {self.learner.dailyStreak} | Points: {self.learner.totalPoints}"
        )

    def showVerdictWithRedHighlight(
        self,
        verdict: str,
        transliteration: str,
        mispronouncedSyllables: List[str],
    ) -> str:
        """Displays the grading verdict and highlights mispronounced syllables in red."""
        missed_set = {s.lower() for s in mispronouncedSyllables}
        highlighted_parts: List[str] = []
        for token in transliteration.split("-"):
            if token.lower() in missed_set:
                highlighted_parts.append(
                    f"{self.ANSI_RED}{token}{self.ANSI_RESET}"
                )
            else:
                highlighted_parts.append(token)
        highlighted_word = "-".join(highlighted_parts)
        print(f"[VERDICT: {verdict}] Feedback: {highlighted_word}")
        return highlighted_word

    def offerRetryAndSlowAudioOptions(self) -> None:
        """Displays retry recording and slow playback options."""
        print("[OPTIONS] [Retry Recording]  [Play Slow Audio (0.75x)]")

    def renderProgressBar(self, deckId: str) -> str:
        """Renders the mastery progress bar for the specified deck."""
        stats = self.cache.getProgressStats(deckId)
        total = max(1, stats["total"])
        mastered = stats["mastered"]
        filled = int((mastered / total) * 10)
        bar = "#" * filled + "-" * (10 - filled)
        output = f"Progress [{bar}] {mastered}/{total} mastered"
        print(output)
        return output
