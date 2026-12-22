"""Authenticated price alert routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.routers.auth import get_current_user
from app.schemas import AlertCreateRequest, AlertResponse
from app.services.alerts import create_alert, delete_user_alert, list_user_alerts
from app.services.prices import InvalidSymbolError

router = APIRouter(prefix="/alerts", tags=["alerts"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
def add_alert(
    payload: AlertCreateRequest, db: DbSession, user: CurrentUser
) -> AlertResponse:
    """Create a one-time ABOVE or BELOW alert."""
    try:
        return create_alert(
            db,
            user_id=user.id,
            symbol=payload.symbol,
            condition=payload.condition.value,
            target_price=payload.target_price,
        )
    except InvalidSymbolError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc


@router.get("", response_model=list[AlertResponse])
def get_alerts(db: DbSession, user: CurrentUser) -> list[AlertResponse]:
    """List only the authenticated user's alerts."""
    return list_user_alerts(db, user.id)


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_alert(alert_id: int, db: DbSession, user: CurrentUser) -> None:
    """Delete an owned alert or return 404 for unknown/foreign IDs."""
    if not delete_user_alert(db, user.id, alert_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found"
        )
