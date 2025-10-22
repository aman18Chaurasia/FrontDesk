from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import SimulateCallIn, HelpRequestOut, KnowledgeItemOut
from ..agent.livekit_sim import simulate_incoming_call
from ..services.help_requests import HelpRequestService
from ..services.knowledge import KnowledgeService


router = APIRouter()


@router.post("/simulate_call")
def simulate_call(payload: SimulateCallIn, db: Session = Depends(get_db)):
    result = simulate_incoming_call(db, payload.customer, payload.question)
    return result


@router.get("/help_requests", response_model=list[HelpRequestOut])
def list_help_requests(db: Session = Depends(get_db)):
    svc = HelpRequestService(db)
    items = (
        svc.list_by_status("pending")
        + svc.list_by_status("resolved")
        + svc.list_by_status("unresolved")
    )
    # Map to simplified shape
    return [
        HelpRequestOut(
            id=i.id,
            customer=i.customer.phone,
            question=i.question,
            status=i.status,
            created_at=i.created_at,
            resolved_at=i.resolved_at,
            supervisor_answer=i.supervisor_answer,
        )
        for i in items
    ]


@router.get("/knowledge", response_model=list[KnowledgeItemOut])
def list_knowledge(db: Session = Depends(get_db)):
    items = KnowledgeService(db).list_items()
    return [
        KnowledgeItemOut(id=i.id, question=i.question, answer=i.answer, created_at=i.created_at)
        for i in items
    ]

