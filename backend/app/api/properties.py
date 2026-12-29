from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.core.tenant import scoped_get
from app.models.enums import FinishingStatus, PropertyAvailability, PropertyType
from app.models.property import Property
from app.models.location import Location
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginatedResponse
from app.schemas.property import PropertyCreate, PropertyOut, PropertyUpdate
from app.services.entitlements import enforce_limit

router = APIRouter(prefix="/api/properties", tags=["properties"])


@router.get("", response_model=PaginatedResponse[PropertyOut])
def list_properties(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
    location_id: int | None = None,
    property_type: PropertyType | None = None,
    finishing_status: FinishingStatus | None = None,
    availability: PropertyAvailability | None = None,
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    min_bedrooms: int | None = Query(default=None, ge=0),
    max_bedrooms: int | None = Query(default=None, ge=0),
    has_sea_view: bool | None = None,
    has_elevator: bool | None = None,
    is_furnished: bool | None = None,
    search: str | None = Query(default=None, description="بحث في العنوان"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
) -> PaginatedResponse[PropertyOut]:
    stmt = select(Property).options(joinedload(Property.location)).where(Property.organization_id == user.organization_id)

    if location_id is not None:
        stmt = stmt.where(Property.location_id == location_id)
    if property_type is not None:
        stmt = stmt.where(Property.property_type == property_type.value)
    if finishing_status is not None:
        stmt = stmt.where(Property.finishing_status == finishing_status.value)
    if availability is not None:
        stmt = stmt.where(Property.availability == availability.value)
    if min_price is not None:
        stmt = stmt.where(Property.price_egp >= min_price)
    if max_price is not None:
        stmt = stmt.where(Property.price_egp <= max_price)
    if min_bedrooms is not None:
        stmt = stmt.where(Property.bedrooms >= min_bedrooms)
    if max_bedrooms is not None:
        stmt = stmt.where(Property.bedrooms <= max_bedrooms)
    if has_sea_view is not None:
        stmt = stmt.where(Property.has_sea_view == has_sea_view)
    if has_elevator is not None:
        stmt = stmt.where(Property.has_elevator == has_elevator)
    if is_furnished is not None:
        stmt = stmt.where(Property.is_furnished == is_furnished)
    if search:
        stmt = stmt.where(Property.title.ilike(f"%{search}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = stmt.order_by(Property.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = db.scalars(stmt).unique().all()

    return PaginatedResponse[PropertyOut](
        items=[PropertyOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{property_id}", response_model=PropertyOut)
def get_property(property_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Property:
    prop = db.scalar(
        select(Property).options(joinedload(Property.location)).where(Property.id == property_id, Property.organization_id == user.organization_id)
    )
    if prop is None:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop


@router.post("", response_model=PropertyOut, status_code=201)
def create_property(payload: PropertyCreate, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Property:
    enforce_limit(db, user.organization_id, "properties", Property)
    if db.get(Location, payload.location_id) is None:
        raise HTTPException(status_code=422, detail="location_id does not reference an existing location")

    data = payload.model_dump(
        exclude={"property_type", "finishing_status", "availability", "seller_type"}
    )
    prop = Property(
        organization_id=user.organization_id,
        **data,
        property_type=payload.property_type.value,
        finishing_status=payload.finishing_status.value,
        availability=payload.availability.value,
        seller_type=payload.seller_type.value,
        currency="EGP",
        is_demo=False,  # عقار مُنشأ يدويًا عبر الـ API مش من الـ seed
    )
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@router.patch("/{property_id}", response_model=PropertyOut)
def update_property(
    property_id: int,
    payload: PropertyUpdate,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> Property:
    prop = db.scalar(
        select(Property).where(
            Property.id == property_id, Property.organization_id == user.organization_id
        )
    )
    if prop is None:
        raise HTTPException(status_code=404, detail="Property not found")

    updates = payload.model_dump(exclude_unset=True)
    if updates.get("location_id") is not None and db.get(Location, updates["location_id"]) is None:
        raise HTTPException(status_code=422, detail="location_id does not reference an existing location")
    for enum_field in ("property_type", "finishing_status", "availability", "seller_type"):
        if updates.get(enum_field) is not None:
            updates[enum_field] = updates[enum_field].value

    new_floor = updates.get("floor", prop.floor)
    new_total_floors = updates.get("total_floors", prop.total_floors)
    if new_floor > new_total_floors:
        raise HTTPException(status_code=422, detail="floor cannot be greater than total_floors")

    for field, value in updates.items():
        setattr(prop, field, value)

    db.commit()
    db.refresh(prop)
    return prop


@router.delete("/{property_id}", status_code=204, response_model=None)
def delete_property(property_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> None:
    if user.role == "agent":
        raise HTTPException(status_code=403, detail="Agents cannot permanently delete properties")
    prop = db.scalar(select(Property).where(Property.id == property_id, Property.organization_id == user.organization_id))
    if prop is None:
        raise HTTPException(status_code=404, detail="Property not found")
    db.delete(prop)
    db.commit()
