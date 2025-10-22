from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..db import get_db
from ..services.help_requests import HelpRequestService
from ..services.knowledge import KnowledgeService


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/admin", response_class=HTMLResponse)
def admin_index(request: Request, db: Session = Depends(get_db)):
    svc = HelpRequestService(db)
    context = {
        "request": request,
        "pending": svc.list_by_status("pending"),
        "resolved": svc.list_by_status("resolved"),
        "unresolved": svc.list_by_status("unresolved"),
    }
    return templates.TemplateResponse("admin/index.html", context)


@router.get("/admin/request/{request_id}", response_class=HTMLResponse)
def admin_request_detail(request: Request, request_id: int, db: Session = Depends(get_db)):
    svc = HelpRequestService(db)
    item = svc.get(request_id)
    if not item:
        raise HTTPException(status_code=404, detail="Not found")
    return templates.TemplateResponse("admin/request_detail.html", {"request": request, "item": item})


@router.post("/admin/request/{request_id}/answer")
def admin_request_answer(request_id: int, answer: str = Form(...), db: Session = Depends(get_db)):
    hr_svc = HelpRequestService(db)
    kb_svc = KnowledgeService(db)
    item = hr_svc.get(request_id)
    if not item:
        raise HTTPException(status_code=404, detail="Not found")
    hr_svc.resolve(request_id, answer)
    kb_svc.upsert_answer(item.question, answer)
    return RedirectResponse(url=f"/admin", status_code=303)


@router.get("/admin/knowledge", response_class=HTMLResponse)
def admin_knowledge(request: Request, db: Session = Depends(get_db)):
    items = KnowledgeService(db).list_items()
    return templates.TemplateResponse("admin/knowledge.html", {"request": request, "items": items})


@router.get("/admin/help_requests.json")
def admin_help_requests_json(status: str, db: Session = Depends(get_db)):
    svc = HelpRequestService(db)
    items = svc.list_by_status(status)
    payload = [
        {
            "id": i.id,
            "customer": i.customer.phone,
            "question": i.question,
            "status": i.status,
            "created_at": i.created_at.isoformat(),
            "resolved_at": i.resolved_at.isoformat() if i.resolved_at else None,
            "supervisor_answer": i.supervisor_answer,
        }
        for i in items
    ]
    return JSONResponse(payload)


@router.post("/admin/request/{request_id}/answer.json")
async def admin_request_answer_json(request_id: int, request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    answer = data.get("answer")
    if not answer:
        raise HTTPException(status_code=400, detail="Missing 'answer'")
    hr_svc = HelpRequestService(db)
    kb_svc = KnowledgeService(db)
    item = hr_svc.get(request_id)
    if not item:
        raise HTTPException(status_code=404, detail="Not found")
    hr_svc.resolve(request_id, answer)
    kb_item = kb_svc.upsert_answer(item.question, answer)
    # Refresh updated item
    item = hr_svc.get(request_id)
    return JSONResponse(
        {
            "ok": True,
            "request": {
                "id": item.id,
                "customer": item.customer.phone,
                "question": item.question,
                "status": item.status,
                "created_at": item.created_at.isoformat(),
                "resolved_at": item.resolved_at.isoformat() if item.resolved_at else None,
                "supervisor_answer": item.supervisor_answer,
            },
            "kb_item": {"id": kb_item.id, "question": kb_item.question, "answer": kb_item.answer},
        }
    )


@router.get("/admin/knowledge_search.json")
def admin_knowledge_search_json(q: str = "", limit: int = 5, db: Session = Depends(get_db)):
    items = KnowledgeService(db).search(q, limit=limit)
    return JSONResponse([
        {"id": i.id, "question": i.question, "answer": i.answer, "created_at": i.created_at.isoformat()} for i in items
    ])
