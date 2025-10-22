import re
import difflib
from sqlalchemy.orm import Session
from sqlalchemy import select
from ..models import KnowledgeItem
from ..settings import KB_FUZZY_MATCH_THRESHOLD


class KnowledgeService:
    def __init__(self, db: Session):
        self.db = db

    def get_answer(self, question: str) -> str | None:
        qnorm = question.strip().lower()
        # 1) Exact match first
        stmt = select(KnowledgeItem).where(KnowledgeItem.question == qnorm)
        item = self.db.execute(stmt).scalars().first()
        if item:
            return item.answer

        # 2) Fuzzy match by token overlap / similarity
        candidates = self.db.execute(select(KnowledgeItem)).scalars().all()
        if not candidates:
            return None

        def tokenize(s: str) -> list[str]:
            tokens = re.findall(r"[a-z0-9]+", s.lower())
            stop = {
                "the","a","an","and","or","of","to","for","in","on","at","by","with","is","are","do","does","you","we","us","it","our","your","from","about","if","can","i","me","my","be","have","has","had","will","would","could","should","offer","offers"
            }
            return [t for t in tokens if t and t not in stop]

        q_tokens = tokenize(qnorm)
        if not q_tokens:
            return None

        best = None
        best_score = 0.0
        for c in candidates:
            ctokens = tokenize(c.question)
            if not ctokens:
                continue
            inter = set(q_tokens) & set(ctokens)
            union = set(q_tokens) | set(ctokens)
            if not union:
                continue
            jaccard = len(inter) / len(union)
            coverage = len(inter) / max(1, len(q_tokens))
            # simple substring bonus
            sub_bonus = 0.0
            if qnorm in c.question or c.question in qnorm:
                sub_bonus = 0.1
            # also consider sequence similarity (lightweight)
            seq = difflib.SequenceMatcher(a=qnorm, b=c.question).ratio() * 0.25  # dampen weight
            score = max(jaccard, coverage) + sub_bonus + seq
            if score > best_score:
                best_score = score
                best = c

        if best and best_score >= KB_FUZZY_MATCH_THRESHOLD:
            print(f"[kb:fuzzy] Matched '{question}' -> '{best.question}' (score={best_score:.2f})")
            return best.answer
        return None

    def upsert_answer(self, question: str, answer: str) -> KnowledgeItem:
        q = question.strip().lower()
        stmt = select(KnowledgeItem).where(KnowledgeItem.question == q)
        item = self.db.execute(stmt).scalars().first()
        if item:
            item.answer = answer
        else:
            item = KnowledgeItem(question=q, answer=answer)
            self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def list_items(self) -> list[KnowledgeItem]:
        stmt = select(KnowledgeItem).order_by(KnowledgeItem.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def search(self, query: str, limit: int = 5) -> list[KnowledgeItem]:
        q = (query or "").strip().lower()
        items = self.db.execute(select(KnowledgeItem)).scalars().all()
        if not q:
            return items[:limit]
        def tokenize(s: str) -> set[str]:
            tokens = re.findall(r"[a-z0-9]+", s.lower())
            stop = {
                "the","a","an","and","or","of","to","for","in","on","at","by","with","is","are","do","does","you","we","us","it","our","your","from","about","if","can","i","me","my","be","have","has","had","will","would","could","should","offer","offers"
            }
            return set(t for t in tokens if t and t not in stop)
        qtok = tokenize(q)
        scored: list[tuple[float, KnowledgeItem]] = []
        for it in items:
            ctok = tokenize(it.question)
            inter = len(qtok & ctok)
            jacc = inter / max(1, len(qtok | ctok))
            sub = 0.1 if (q in it.question or it.question in q) else 0.0
            seq = difflib.SequenceMatcher(a=q, b=it.question).ratio() * 0.25
            score = max(jacc, inter / max(1, len(qtok))) + sub + seq
            scored.append((score, it))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [it for score, it in scored[:limit] if score > 0]
