from pydantic import BaseModel

from app.analysis.schemas import Category, Priority


class ExpectedLabel(BaseModel):
    id: int
    subject: str
    category: Category
    priority: Priority
