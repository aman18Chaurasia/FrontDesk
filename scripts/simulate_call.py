import sys
from sqlalchemy.orm import Session

from app.db import SessionLocal, Base, engine
from app.agent.livekit_sim import simulate_incoming_call


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/simulate_call.py \"<question>\" [<customer_phone>]")
        sys.exit(1)
    question = sys.argv[1]
    customer = sys.argv[2] if len(sys.argv) > 2 else "+15551234567"

    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        result = simulate_incoming_call(db, customer, question)
        print(f"Result: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

