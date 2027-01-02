import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.quiz.schemas import QuizMode


def normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value.strip())


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Label = Annotated[str, StringConstraints(min_length=1, max_length=500)]
Values = Annotated[list[Label], Field(max_length=30)]
Column = Literal[
    "word", "readings", "meanings", "example", "notes", "tags", "group", "source_language", "meaning_language"
]
Direction = Literal["WORD_TO_READING", "WORD_TO_MEANING", "READING_TO_WORD", "MEANING_TO_WORD"]


class Metadata(Contract):
    name: Label
    description: str = Field("", max_length=3000)
    source_language: str = Field("", max_length=80)
    meaning_language: str = Field("", max_length=80)


class Entry(Contract):
    word: Label
    readings: Values = []
    meanings: Values = []
    example: str = Field("", max_length=3000)
    notes: str = Field("", max_length=3000)
    tags: Values = []
    group: str = Field("", max_length=500)
    source_language: str = Field("", max_length=80)
    meaning_language: str = Field("", max_length=80)

    @model_validator(mode="after")
    def valid(self):
        self.word = normalize(self.word)
        for key in ("readings", "meanings", "tags"):
            setattr(self, key, list(dict.fromkeys(map(normalize, getattr(self, key)))))
        if not self.readings and not self.meanings:
            raise ValueError("Supply a reading or meaning")
        return self


class Mapping(Contract):
    document_id: Label
    table_id: Label
    header: int | None = Field(None, ge=0, le=499)
    columns: dict[Column, Annotated[int, Field(ge=0, lt=100)]] | None = None


class Import(Contract):
    collection: Metadata
    mapping: Mapping
    entries: dict[int, Entry] = Field(min_length=1, max_length=500)


class Practice(Contract):
    directions: list[Direction] = Field(min_length=1, max_length=4)
    entry_ids: list[Label] = Field(default_factory=list, max_length=500)
    groups: list[Label] = Field(default_factory=list, max_length=500)
    format: Literal["choice", "typing", "mixed"] = "mixed"
    mode: QuizMode = QuizMode.PRACTICE
    review: Literal["all", "incorrect", "recent", "weak"] = "all"
    count: int | None = Field(None, ge=1, le=500)
    randomize_questions: bool = True
    randomize_options: bool = True
    case_sensitive: bool = False
    seed: int = Field(0, ge=0, le=2147483647)
