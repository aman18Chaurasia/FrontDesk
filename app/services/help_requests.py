from datetime import datetime, timedelta
from typing import Iterable
from sqlalchemy.orm import Session
from sqlalchemy import select

from ..models import HelpRequest, HelpRequestStatus, Customer


class HelpRequestService:
    def __init__(self, db: Session):
        self.db = db

    def _get_or_create_customer(self, phone: str) -> Customer:
        phone_norm = phone.strip()
        stmt = select(Customer).where(Customer.phone == phone_norm)
        customer = self.db.execute(stmt).scalars().first()
        if not customer:
            customer = Customer(phone=phone_norm)
            self.db.add(customer)
            self.db.commit()
            self.db.refresh(customer)
        return customer

    def create_pending(self, customer_phone: str, question: str) -> HelpRequest:
        customer = self._get_or_create_customer(customer_phone)
        req = HelpRequest(customer_id=customer.id, question=question.strip())
        self.db.add(req)
        self.db.commit()
        self.db.refresh(req)

        print(f"[notify:supervisor] Hey, I need help answering: '{question}'. (request_id={req.id})")
        return req

    def resolve(self, request_id: int, supervisor_answer: str) -> HelpRequest | None:
        req = self.db.get(HelpRequest, request_id)
        if not req:
            return None
        req.status = HelpRequestStatus.RESOLVED
        req.supervisor_answer = supervisor_answer
        req.resolved_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(req)

        # Simulate texting the original caller back
        print(
            f"[notify:customer] To {req.customer.phone}: Thanks for waiting. "
            f"Here's what I found: {supervisor_answer}"
        )
        return req

    def mark_unresolved_older_than(self, minutes: int) -> int:
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        stmt = (
            select(HelpRequest)
            .where(HelpRequest.status == HelpRequestStatus.PENDING)
            .where(HelpRequest.created_at < cutoff)
        )
        items: Iterable[HelpRequest] = self.db.execute(stmt).scalars().all()
        count = 0
        for req in items:
            req.status = HelpRequestStatus.UNRESOLVED
            req.resolved_at = datetime.utcnow()
            count += 1
        if count:
            self.db.commit()
        return count

    def list_by_status(self, status: str) -> list[HelpRequest]:
        stmt = select(HelpRequest).where(HelpRequest.status == status).order_by(HelpRequest.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def get(self, request_id: int) -> HelpRequest | None:
        return self.db.get(HelpRequest, request_id)

