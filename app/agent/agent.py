from sqlalchemy.orm import Session

from ..services.knowledge import KnowledgeService
from ..services.help_requests import HelpRequestService


def handle_incoming_question(db: Session, customer_phone: str, question: str) -> dict:
    """
    Core decision flow used by both simulator and (future) LiveKit adapter.
    Returns a dict with outcome info for logging/UI.
    """
    kb = KnowledgeService(db)
    answer = kb.get_answer(question)
    if answer:
        print(f"[agent] Known/fuzzy answer for '{question}': {answer}")
        print(f"[notify:customer] To {customer_phone}: {answer}")
        return {"status": "answered", "answer": answer}

    print("[agent] Unknown question; escalating to supervisor")
    hr = HelpRequestService(db).create_pending(customer_phone, question)
    print("[notify:customer] Let me check with my supervisor and get back to you.")
    return {"status": "escalated", "help_request_id": hr.id}
