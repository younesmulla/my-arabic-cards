from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from my_arabic_cards.models import Flashcard, VocabularyDeck


class LocalSQLiteCache:
    """SQLite storage layer for vocabulary decks, flashcards, and review progress."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
        self._seed_default_decks()

    def _init_schema(self) -> None:
        cursor = self.conn.cursor()
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS decks (
                deckId TEXT PRIMARY KEY,
                topicName TEXT NOT NULL,
                difficultyLevel TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                cardId TEXT PRIMARY KEY,
                deckId TEXT NOT NULL,
                englishWord TEXT NOT NULL,
                arabicScript TEXT NOT NULL,
                transliteration TEXT NOT NULL,
                exampleSentence TEXT NOT NULL,
                referenceAudioUrl TEXT NOT NULL,
                mastered INTEGER DEFAULT 0,
                starred INTEGER DEFAULT 0,
                FOREIGN KEY (deckId) REFERENCES decks(deckId)
            );

            CREATE TABLE IF NOT EXISTS spaced_repetition (
                cardId TEXT PRIMARY KEY,
                mispronunciationCount INTEGER DEFAULT 1,
                nextReviewDate TEXT NOT NULL,
                FOREIGN KEY (cardId) REFERENCES flashcards(cardId)
            );
            """
        )
        self.conn.commit()

    def _seed_default_decks(self) -> None:
        """Seeds the core topic decks and initial flashcards."""
        decks = [
            ("deck-campus", "Campus Admin", "Beginner"),
            ("deck-greetings", "Greetings", "Beginner"),
            ("deck-directions", "Directions", "Intermediate"),
            ("deck-taxis", "Taxis", "Beginner"),
            ("deck-restaurants", "Restaurants", "Intermediate"),
        ]
        cards = [
            (
                "c-g1",
                "deck-greetings",
                "Peace be upon you",
                "السلام عليكم",
                "As-sa-la-mu a-lay-kum",
                "السلام عليكم، كيف حالك؟",
                "audio/salam.mp3",
            ),
            (
                "c-g2",
                "deck-greetings",
                "Good morning",
                "صباح الخير",
                "Sa-bah al-khayr",
                "صباح الخير يا صديقي.",
                "audio/sabah.mp3",
            ),
            (
                "c-g3",
                "deck-greetings",
                "Thank you",
                "شكراً",
                "Shuk-ran",
                "شكراً جزيلاً على المساعدة.",
                "audio/shukran.mp3",
            ),
            (
                "c-g4",
                "deck-greetings",
                "Welcome",
                "أهلاً وسهلاً",
                "Ah-lan wa sah-lan",
                "أهلاً وسهلاً بكم في الرياض.",
                "audio/ahlan.mp3",
            ),
            (
                "c-g5",
                "deck-greetings",
                "Goodbye",
                "مع السلامة",
                "Ma-a as-sa-la-ma",
                "أراك غداً، مع السلامة.",
                "audio/maasalama.mp3",
            ),
            (
                "c-c1",
                "deck-campus",
                "Registration",
                "التسجيل",
                "At-tas-jeel",
                "مكتب التسجيل في الطابق الأول.",
                "audio/tasjeel.mp3",
            ),
            (
                "c-c2",
                "deck-campus",
                "Student ID",
                "البطاقة الجامعية",
                "Al-bi-ta-qa al-ja-mi-iy-ya",
                "أحتاج إلى تجديد البطاقة الجامعية.",
                "audio/bitaqa.mp3",
            ),
            (
                "c-d1",
                "deck-directions",
                "Turn right",
                "انعطف يميناً",
                "In-a-tif ya-mee-nan",
                "انعطف يميناً بعد الإشارة.",
                "audio/yameen.mp3",
            ),
            (
                "c-d2",
                "deck-directions",
                "Straight ahead",
                "إلى الأمام",
                "I-la al-a-mam",
                "امشِ إلى الأمام مباشرة.",
                "audio/amam.mp3",
            ),
            (
                "c-t1",
                "deck-taxis",
                "Stop here please",
                "توقف هنا من فضلك",
                "Ta-waq-qaf hu-na",
                "توقف هنا من فضلك، شكراً.",
                "audio/tawaqqaf.mp3",
            ),
            (
                "c-r1",
                "deck-restaurants",
                "The menu please",
                "القائمة من فضلك",
                "Al-qa-i-ma min fad-lik",
                "هل يمكنني رؤية القائمة من فضلك؟",
                "audio/qaima.mp3",
            ),
            (
                "c-r2",
                "deck-restaurants",
                "The bill",
                "الحساب",
                "Al-hi-sab",
                "الحساب من فضلك.",
                "audio/hisab.mp3",
            ),
        ]
        cursor = self.conn.cursor()
        cursor.executemany(
            "INSERT OR IGNORE INTO decks (deckId, topicName, difficultyLevel) VALUES (?, ?, ?)",
            decks,
        )
        cursor.executemany(
            """
            INSERT OR IGNORE INTO flashcards
            (cardId, deckId, englishWord, arabicScript, transliteration, exampleSentence, referenceAudioUrl)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            cards,
        )
        self.conn.commit()

    def getDecksByDifficulty(
        self, difficultyLevel: Optional[str] = None
    ) -> List[VocabularyDeck]:
        """Returns vocabulary decks filtered by difficulty level."""
        cursor = self.conn.cursor()
        if difficultyLevel:
            rows = cursor.execute(
                "SELECT * FROM decks WHERE difficultyLevel = ?", (difficultyLevel,)
            ).fetchall()
        else:
            rows = cursor.execute("SELECT * FROM decks").fetchall()

        result: List[VocabularyDeck] = []
        for row in rows:
            card_rows = cursor.execute(
                "SELECT * FROM flashcards WHERE deckId = ?", (row["deckId"],)
            ).fetchall()
            cards = [
                Flashcard(
                    cardId=c["cardId"],
                    englishWord=c["englishWord"],
                    arabicScript=c["arabicScript"],
                    transliteration=c["transliteration"],
                    exampleSentence=c["exampleSentence"],
                    referenceAudioUrl=c["referenceAudioUrl"],
                    deckId=c["deckId"],
                    difficultyLevel=row["difficultyLevel"],
                )
                for c in card_rows
            ]
            result.append(
                VocabularyDeck(
                    deckId=row["deckId"],
                    topicName=row["topicName"],
                    difficultyLevel=row["difficultyLevel"],
                    cards=cards,
                )
            )
        return result

    def fetchBatchCards(self, deckId: str, limit: int = 10) -> List[Dict[str, str]]:
        """Fetches a 5-10 card study batch for the given deck."""
        clamped_limit = max(5, min(10, limit))
        cursor = self.conn.cursor()
        rows = cursor.execute(
            "SELECT cardId, englishWord FROM flashcards WHERE deckId = ? LIMIT ?",
            (deckId, clamped_limit),
        ).fetchall()
        return [{"cardId": r["cardId"], "englishWord": r["englishWord"]} for r in rows]

    def getArabicDetails(self, cardId: str) -> Dict[str, str]:
        """Retrieves the Arabic script, transliteration, example sentence, and audio URL."""
        cursor = self.conn.cursor()
        row = cursor.execute(
            """
            SELECT cardId, arabicScript, transliteration, exampleSentence, referenceAudioUrl
            FROM flashcards WHERE cardId = ?
            """,
            (cardId,),
        ).fetchone()
        if not row:
            raise KeyError(f"Flashcard '{cardId}' not found in LocalSQLiteCache.")
        return {
            "cardId": row["cardId"],
            "arabicScript": row["arabicScript"],
            "transliteration": row["transliteration"],
            "exampleSentence": row["exampleSentence"],
            "referenceAudioUrl": row["referenceAudioUrl"],
        }

    def markCardMastered(self, cardId: str) -> None:
        """Marks a card as mastered and removes it from spaced repetition."""
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE flashcards SET mastered = 1 WHERE cardId = ?", (cardId,)
        )
        cursor.execute("DELETE FROM spaced_repetition WHERE cardId = ?", (cardId,))
        self.conn.commit()

    def addCardToSpacedRepetition(self, cardId: str) -> None:
        """Inserts or increments a mispronounced card in the spaced repetition queue."""
        cursor = self.conn.cursor()
        existing = cursor.execute(
            "SELECT mispronunciationCount FROM spaced_repetition WHERE cardId = ?",
            (cardId,),
        ).fetchone()
        next_date = (datetime.now() + timedelta(days=1)).isoformat()
        if existing:
            cursor.execute(
                """
                UPDATE spaced_repetition
                SET mispronunciationCount = mispronunciationCount + 1, nextReviewDate = ?
                WHERE cardId = ?
                """,
                (next_date, cardId),
            )
        else:
            cursor.execute(
                """
                INSERT INTO spaced_repetition (cardId, mispronunciationCount, nextReviewDate)
                VALUES (?, 1, ?)
                """,
                (cardId, next_date),
            )
        self.conn.commit()

    def getCardTransliterationMap(self) -> Dict[str, str]:
        """Returns a mapping of cardId to transliteration across all seeded flashcards."""
        cursor = self.conn.cursor()
        rows = cursor.execute(
            "SELECT cardId, transliteration FROM flashcards"
        ).fetchall()
        return {r["cardId"]: r["transliteration"] for r in rows}

    def getProgressStats(self, deckId: str) -> Dict[str, int]:
        """Returns total and mastered card counts for the specified deck."""
        cursor = self.conn.cursor()
        total = cursor.execute(
            "SELECT COUNT(*) FROM flashcards WHERE deckId = ?", (deckId,)
        ).fetchone()[0]
        mastered = cursor.execute(
            "SELECT COUNT(*) FROM flashcards WHERE deckId = ? AND mastered = 1",
            (deckId,),
        ).fetchone()[0]
        return {"total": total, "mastered": mastered}
