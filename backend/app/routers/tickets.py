from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/api/tickets", tags=["Обращения в поддержку"])

@router.get("", response_model=List[schemas.TicketOut])
def list_tickets(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "admin":
        return db.query(models.SupportTicket).order_by(models.SupportTicket.created_at.desc()).all()
    return (
        db.query(models.SupportTicket)
        .filter(models.SupportTicket.user_id == current_user.id)
        .order_by(models.SupportTicket.created_at.desc())
        .all()
    )

@router.post("", response_model=schemas.TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    ticket_in: schemas.TicketCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    ticket = models.SupportTicket(
        user_id=current_user.id,
        subject=ticket_in.subject,
        message=ticket_in.message,
        status="open"
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.put("/{ticket_id}", response_model=schemas.TicketOut)
def update_ticket(
    ticket_id: int,
    ticket_in: schemas.TicketUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено")
    if ticket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к обращению")
    if ticket.status != "open":
        raise HTTPException(status_code=400, detail="Редактировать можно только открытые обращения")

    if ticket_in.subject:
        ticket.subject = ticket_in.subject
    if ticket_in.message:
        ticket.message = ticket_in.message
    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.patch("/{ticket_id}/reply", response_model=schemas.TicketOut)
def reply_ticket(
    ticket_id: int,
    reply_in: schemas.TicketAdminReply,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin)
):
    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено")

    ticket.assigned_admin_id = admin.id
    ticket.status = reply_in.status
    ticket.admin_reply = reply_in.admin_reply
    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено")
    if ticket.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет прав на удаление обращения")
    if ticket.status != "open" and current_user.role != "admin":
        raise HTTPException(status_code=400, detail="Нельзя удалить обращение, уже взятое в работу")

    db.delete(ticket)
    db.commit()
