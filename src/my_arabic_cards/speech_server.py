from __future__ import annotations

import os
import time
from typing import Dict, List

from my_arabic_cards.models import FeedbackResult


class SpeechRecognitionServer:
    """Phonetic and syllable-based pronunciation grading engine."""

    def __init__(
        self,
        apiEndpoint: str = "/api/v1/pronunciation-check",
        maxLatencySeconds: float = 5.0,
    ) -> None:
        self.apiEndpoint: str = apiEndpoint
        self.maxLatencySeconds: float = maxLatencySeconds

    def _split_syllables(self, transliteration: str) -> List[str]:
        """Splits hyphenated or space-delimited transliteration into syllables."""
        normalized = transliteration.replace(" ", "-")
        return [s for s in normalized.split("-") if s]

    def analyzeAudio(self, audio: str, targetWord: str) -> FeedbackResult:
        """Evaluates recorded audio against the target transliteration."""
        start_time = time.perf_counter()

        spoken_text = audio
        if audio and os.path.exists(audio):
            with open(audio, "r", encoding="utf-8") as f:
                spoken_text = f.read().strip()

        target_syllables = self._split_syllables(targetWord.lower())
        spoken_syllables = self._split_syllables(spoken_text.lower())

        mispronounced: List[str] = []
        for idx, target_syl in enumerate(target_syllables):
            if idx >= len(spoken_syllables) or spoken_syllables[idx] != target_syl:
                mispronounced.append(target_syl)

        mismatch_ratio = len(mispronounced) / max(1, len(target_syllables))
        if mismatch_ratio == 0.0:
            verdict = "Correct"
        elif mismatch_ratio <= 0.4:
            verdict = "Almost correct"
        else:
            verdict = "Try again"

        elapsed = time.perf_counter() - start_time
        if elapsed > self.maxLatencySeconds:
            raise TimeoutError(
                f"Speech analysis exceeded max latency of {self.maxLatencySeconds}s."
            )

        return FeedbackResult(
            verdict=verdict,
            mispronouncedSyllables=mispronounced,
            latencySeconds=round(elapsed, 4),
        )


class SpeechServer(SpeechRecognitionServer):
    """Service endpoint handling pronunciation verification requests."""

    def __init__(
        self,
        card_lookup: Dict[str, str],
        apiEndpoint: str = "/api/v1/pronunciation-check",
        maxLatencySeconds: float = 5.0,
    ) -> None:
        super().__init__(apiEndpoint=apiEndpoint, maxLatencySeconds=maxLatencySeconds)
        self._card_lookup: Dict[str, str] = card_lookup

    def post_pronunciation_check(
        self, audioFile: str, cardId: str
    ) -> Dict[str, object]:
        """Grades an audio file against the flashcard identified by cardId."""
        target_word = self._card_lookup.get(cardId, "")
        if not target_word:
            raise KeyError(f"Unknown cardId '{cardId}' on SpeechServer.")

        result = self.analyzeAudio(audio=audioFile, targetWord=target_word)
        return result.to_json()
