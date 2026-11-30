from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["invoice", "meeting", "promotion", "other"]
Priority = Literal["low", "medium", "high"]


class EmailAnalysisLLM(BaseModel):
    category: Category
    priority: Priority
    summary: str = Field(max_length=150)


class EmailAnalysisRead(EmailAnalysisLLM):
    id: int
