import json
import re
from typing import Literal, get_args
from pydantic import Field
from app.ai.jobs import Strict
from app.quiz.schemas import QuestionCreate

Kind = Literal["SINGLE_CHOICE", "MULTIPLE_CHOICE", "TRUE_FALSE", "SHORT_ANSWER", "FILL_IN_THE_BLANK", "NUMERICAL", "ESSAY", "CODE_ANALYSIS", "CODE_WRITING"]
OPEN = set(get_args(Kind)[-3:])


def extracted(items):
    """Recognize explicit question records. Never infer a key from the option order."""
    current = None
    for block in items:
        for line in block["text"].splitlines():
            if re.match(r"^\s*(?:Q(?:uestion)?\s*\d*[:.)]|Câu\s*\d+[:.)]|\d+[.)]\s+)", line, re.I):
                if current:
                    yield source_question(**current)
                current = dict(prompt=line, options=[], source=block["id"], key="", explanation="", document=block["document"], links=[block["id"]])
            elif current and current["document"] == block["document"]:
                if m := re.match(r"^\s*([A-H])[.)]\s*(.+)", line):
                    current["options"].append(dict(id=m[1], label=m[2]))
                elif m := re.match(r"^\s*(?:answer|key|đáp án):\s*(.+)", line, re.I):
                    current["key"] = m[1].strip()
                elif m := re.match(r"^\s*(?:explanation|giải thích):\s*(.+)", line, re.I):
                    current["explanation"] = m[1]
                else:
                    continue
                current["links"].append(block["id"])
    if current:
        yield source_question(**current)


def source_question(prompt, options, source, key, explanation, document, links):
    kind = "SHORT_ANSWER"
    spec = {}
    if options:
        ids = re.split(r"[,;\s]+", key)
        kind = "MULTIPLE_CHOICE" if len(ids) > 1 else "SINGLE_CHOICE"
        if key:
            spec = {"correct_option_ids": ids} if len(ids) > 1 else {"correct_option_id": key}
    elif key.lower() in ("true", "false"):
        kind, spec = "TRUE_FALSE", dict(correct=key.lower() == "true")
    elif "___" in prompt:
        kind = "FILL_IN_THE_BLANK"
        if key and len(re.findall("_{3,}", prompt)) == len(key.split(";")):
            spec = {"blanks": [{"accepted_answers": [x.strip()]} for x in key.split(";")]}
    elif re.fullmatch(r"-?\d+(?:\.\d+)?", key) and len(key) < 30:
        kind, spec = "NUMERICAL", dict(correct=float(key))
    elif key:
        spec = {"accepted_answers": [key]}
    q = dict(prompt=prompt, options=options, question_type=kind, answer_spec=spec, explanation=explanation, max_points=1, source_reference_id=source, origin="SOURCE_EXTRACTED")
    try:
        QuestionCreate.model_validate(q)
        state = "SOURCE"
    except ValueError:
        state = "UNVERIFIED" if key else "MISSING"
    return dict(question=q, key_state=state, original_key=key, links=list(dict.fromkeys(links)))


class Option(Strict):
    id: str
    label: str


class Generated(Strict):
    question_type: Kind
    prompt: str
    options: list[Option]
    key_json: str
    explanation: str
    source: str
    max_points: float = Field(gt=0, le=1000)

    def question(self, difficulty):
        d = self.model_dump(exclude={"source", "key_json"})
        return QuestionCreate(**d, answer_spec=json.loads(self.key_json), source_reference_id=self.source, origin="AI_GENERATED", difficulty=difficulty)


class SetOutput(Strict):
    """Generate count distinct supplemental exercises at requested difficulty, cycling through
    types in order. Use an exact source block id for each. No duplicate prompts. options only
    for choice types. key_json encodes a JSON object with these keys per type:
    SINGLE_CHOICE correct_option_id (string), MULTIPLE_CHOICE correct_option_ids (string array),
    TRUE_FALSE correct (bool), SHORT_ANSWER accepted_answers (string array),
    FILL_IN_THE_BLANK blanks (array of objects containing accepted_answers),
    NUMERICAL correct (number) and tolerance (number), ESSAY/CODE_ANALYSIS/CODE_WRITING
    manual_review (true) and reference (text). Never execute code."""

    questions: list[Generated] = Field(min_length=1, max_length=30)

    @staticmethod
    def mock(data):
        questions = []
        items = [x for x in data["blocks"] if x["kind"] != "HEADING" and x["text"].strip()] or data["blocks"]
        for i in range(data["count"]):
            kind = data["types"][i % len(data["types"])]
            b = items[i % len(items)]
            words = b["text"].split()[:16]
            pos = (i // len(items)) % len(words)
            word = words[pos]
            masked = " ".join([*words[:pos], "___", *words[pos + 1 :]])
            text = " ".join(words)
            options = []
            spec = {"manual_review": True, "reference": text}
            prompt = (
                {"ESSAY": "Explain the ideas in", "CODE_WRITING": "Write code to store and display", "CODE_ANALYSIS": "Discuss how a program could validate input containing"}.get(
                    kind, ""
                )
                + " this excerpt: "
                + text
            )
            if kind in ("SINGLE_CHOICE", "MULTIPLE_CHOICE"):
                prompt = "Which option completes this excerpt? " + masked
                options = [dict(id="a", label=word), dict(id="b", label=word + "?")]
                spec = {"correct_option_id": "a"} if kind == "SINGLE_CHOICE" else {"correct_option_ids": ["a"]}
            elif kind == "TRUE_FALSE":
                prompt = "Does this excerpt occur in the source? " + text
                spec = {"correct": True}
            elif kind == "SHORT_ANSWER":
                prompt = "Supply the omitted word: " + masked
                spec = {"accepted_answers": [word]}
            elif kind == "FILL_IN_THE_BLANK":
                prompt = masked
                spec = {"blanks": [{"accepted_answers": [word]}]}
            elif kind == "NUMERICAL":
                prompt = "How many whitespace-separated tokens are shown here? " + text
                spec = {"correct": len(words)}
            questions.append(
                dict(question_type=kind, prompt=prompt, options=options, key_json=json.dumps(spec), explanation="Source excerpt · " + text, source=b["id"], max_points=1.0)
            )
        return {"questions": questions}
