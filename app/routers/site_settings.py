from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SiteSetting
from app.schemas import (
    SiteSettingCreate,
    SiteSettingPatch,
    SiteSettingResponse,
    SiteSettingUpdate,
)

router = APIRouter(prefix="/api/site-settings", tags=["site-settings"])


def _get_setting_or_404(db: Session, setting_id: int) -> SiteSetting:
    setting = db.get(SiteSetting, setting_id)
    if setting is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Setting not found",
        )
    return setting


@router.get("", response_model=list[SiteSettingResponse])
def list_site_settings(db: Session = Depends(get_db)) -> list[SiteSetting]:
    return list(db.scalars(select(SiteSetting).order_by(SiteSetting.id)).all())


@router.get("/{setting_id}", response_model=SiteSettingResponse)
def get_site_setting(setting_id: int, db: Session = Depends(get_db)) -> SiteSetting:
    return _get_setting_or_404(db, setting_id)


@router.post(
    "",
    response_model=SiteSettingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_site_setting(
    payload: SiteSettingCreate,
    db: Session = Depends(get_db),
) -> SiteSetting:
    setting = SiteSetting(site_key=payload.site_key, site_value=payload.site_value)
    db.add(setting)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="site_key already exists",
        ) from None
    db.refresh(setting)
    return setting


@router.put("/{setting_id}", response_model=SiteSettingResponse)
def replace_site_setting(
    setting_id: int,
    payload: SiteSettingUpdate,
    db: Session = Depends(get_db),
) -> SiteSetting:
    setting = _get_setting_or_404(db, setting_id)
    setting.site_key = payload.site_key
    setting.site_value = payload.site_value
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="site_key already exists",
        ) from None
    db.refresh(setting)
    return setting


@router.patch("/{setting_id}", response_model=SiteSettingResponse)
def patch_site_setting(
    setting_id: int,
    payload: SiteSettingPatch,
    db: Session = Depends(get_db),
) -> SiteSetting:
    setting = _get_setting_or_404(db, setting_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided",
        )
    for field, value in updates.items():
        setattr(setting, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="site_key already exists",
        ) from None
    db.refresh(setting)
    return setting


@router.delete("/{setting_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_site_setting(
    setting_id: int,
    db: Session = Depends(get_db),
) -> Response:
    setting = _get_setting_or_404(db, setting_id)
    db.delete(setting)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
