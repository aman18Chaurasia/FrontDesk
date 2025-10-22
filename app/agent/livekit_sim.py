"""
LiveKit integration points (simulator).

In production, connect to LiveKit, capture caller audio/transcript/DTMF, map to a
textual question, and forward to agent.handle_incoming_question(...). Use TTS to
play responses. This module shows the seam between real-time events and the agent.
"""

from sqlalchemy.orm import Session
from .agent import handle_incoming_question


def simulate_incoming_call(db: Session, customer_phone: str, question: str) -> dict:
    return handle_incoming_question(db, customer_phone, question)

