from datetime import datetime

from pydantic import BaseModel

from app.analysis.schemas import Category, Priority


class ExpectedLabel(BaseModel):
    id: int
    subject: str
    category: Category
    priority: Priority


class Evaluation(BaseModel):
    created_at: datetime
    model: str
    change: str
    total: int
    category_correct: int
    priority_correct: int
