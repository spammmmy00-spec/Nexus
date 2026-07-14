from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_api_key
from app.schemas.sms import MessageLogEntry, SMSSendRequest, SMSSendResponse
from app.services.sms_service import SMSService

router = APIRouter(prefix="/sms", tags=["SMS"], dependencies=[Depends(verify_api_key)])


@router.post("/send", response_model=SMSSendResponse, status_code=status.HTTP_201_CREATED)
async def send_sms(payload: SMSSendRequest, db: Session = Depends(get_db)) -> SMSSendResponse:
    """Send an SMS through the configured default provider (MediaTel).
    Always returns 201 with the stored Message, even if the provider call
    failed — check `status` in the response to see the outcome."""
    service = SMSService(db)
    message = await service.send_sms(
        recipient=payload.recipient,
        message=payload.message,
        sender_id=payload.sender_id,
    )
    return SMSSendResponse(
        message_id=message.id,
        status=message.status,
        provider=message.provider,
        provider_message_id=message.provider_message_id,
        error_message=message.error_message,
    )


@router.get("/messages/{message_id}", response_model=MessageLogEntry)
async def get_message(message_id: str, db: Session = Depends(get_db)) -> MessageLogEntry:
    service = SMSService(db)
    message = service.get_message(message_id)
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    return MessageLogEntry.model_validate(message)


@router.get("/messages", response_model=list[MessageLogEntry])
async def list_messages(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[MessageLogEntry]:
    service = SMSService(db)
    messages = service.list_messages(limit=limit, offset=offset)
    return [MessageLogEntry.model_validate(m) for m in messages]
