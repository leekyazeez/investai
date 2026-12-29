import re
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from .errors import fail

Ticker = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_upper=True, min_length=1, max_length=12
    ),
]


def normalize(value):
    value = value.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]+(?:[.-][A-Z0-9]+)*", value) or len(value) > 12:
        fail(422, "validation", "Enter a valid ticker such as BRK.B.")
    return value


class AnalysisRequest(BaseModel):
    symbol: Ticker
    goal: str = Field(default="long-term investing", max_length=120)
    risk_tolerance: str = Field(default="moderate", max_length=40)
    snapshot: str | None = Field(default=None, max_length=100)


Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=800)
]


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: Text
    explanation: Text
    citations: list[Text] = Field(max_length=14)


class Education(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    summary: Text
    strengths: list[Finding] = Field(min_length=1, max_length=3)
    risks: list[Finding] = Field(min_length=1, max_length=3)
    questions: list[Text] = Field(min_length=2, max_length=3)
