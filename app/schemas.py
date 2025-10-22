from datetime import datetime
from pydantic import BaseModel


class SimulateCallIn(BaseModel):
    customer: str
    question: str


class HelpRequestOut(BaseModel):
    id: int
    customer: str
    question: str
    status: str
    created_at: datetime
    resolved_at: datetime | None
    supervisor_answer: str | None

    class Config:
        from_attributes = True


class KnowledgeItemOut(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime

    class Config:
        from_attributes = True

