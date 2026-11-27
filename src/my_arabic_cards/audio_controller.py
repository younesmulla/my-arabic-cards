from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Optional

from my_arabic_cards.local_sqlite_cache import LocalSQLiteCache
from my_arabic_cards.models import Learner, PronunciationAttempt
from my_arabic_cards.speech_server import SpeechServer

if TYPE_CHECKING:
    from my_arabic_cards.flashcard_ui import FlashcardUI


class AudioController:
    """Coordinates reference audio playback, voice capture, grading, and cleanup."""

    def __init__(
        self,
        cache: LocalSQLiteCache,
        speech_server: SpeechServer,
        learner: Learner,
        ui: Optional[FlashcardUI] = None,
    ) -> None:
        self.cache = cache
        self.speech_server = speech_server
        self.learner = learner
        self.ui = ui
        self._active_attempt: Optional[PronunciationAttempt] = None

    def attachUI(self, ui: FlashcardUI) -> None:
        self.ui = ui

    def playReferenceAudio(self, cardId: str, speed: float = 1.0) -> str:
        """Plays native reference audio at normal (1.0x) or slow (0.75x) speed."""
        details = self.cache.getArabicDetails(cardId)
        speed_label = "Slow (0.75x)" if speed < 1.0 else "Normal (1.0x)"
        output = (
            f"[Native Speaker Audio] {details['referenceAudioUrl']} "
            f"| '{details['transliteration']}' @ {speed_label}"
        )
        print(output)
        return output

    def captureMicrophoneInput(
        self, simulated_pronunciation: str
    ) -> PronunciationAttempt:
        """Captures microphone input into a temporary PronunciationAttempt file."""
        attempt = PronunciationAttempt()
        attempt.recordVoice(simulated_transcript=simulated_pronunciation)
        self._active_attempt = attempt
        return attempt

    def submitPronunciationForGrading(
        self, cardId: str, simulated_pronunciation: str
    ) -> Dict[str, object]:
        """Captures speech, submits it to SpeechServer, updates progress, and cleans up temporary audio."""
        attempt = self.captureMicrophoneInput(simulated_pronunciation)
        audio_file = attempt.recordedAudio or ""

        response = self.speech_server.post_pronunciation_check(
            audioFile=audio_file, cardId=cardId
        )
        verdict = str(response["verdict"])
        mispronounced = list(response["mispronouncedSyllables"])  # type: ignore[arg-type]

        attempt.verdict = verdict
        attempt.mispronouncedSyllables = mispronounced

        if verdict == "Correct":
            if self.ui:
                self.ui.showCorrectBadgeAndIncrementRewards()
            self.cache.markCardMastered(cardId)
        else:
            if self.ui:
                details = self.cache.getArabicDetails(cardId)
                self.ui.showVerdictWithRedHighlight(
                    verdict=verdict,
                    transliteration=details["transliteration"],
                    mispronouncedSyllables=mispronounced,
                )
            self.cache.addCardToSpacedRepetition(cardId)
            if self.ui:
                self.ui.offerRetryAndSlowAudioOptions()

        if not self.learner.audioRetentionConsent:
            self.deleteLocalVoiceRecording()

        return response

    def deleteLocalVoiceRecording(self) -> bool:
        """Deletes the local voice recording unless retention consent is enabled."""
        if self._active_attempt:
            deleted = self._active_attempt.deleteLocalAudio()
            if deleted:
                print("[Privacy] Local voice recording deleted.")
            return deleted
        return False
