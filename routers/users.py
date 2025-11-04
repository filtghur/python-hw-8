from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload, joinedload
from sqlalchemy import select, func

from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=schemas.UserOut, status_code=201)
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    user = models.User(email=str(payload.email))
    if payload.profile:
        user.profile = models.UserProfile(**payload.profile.model_dump())
    db.add(user)
    db.flush()
    db.refresh(user)
    return user

@router.get("/", response_model=List[schemas.UserOut])
def list_users(db: Session = Depends(get_db)):
    stmt = (
        select(models.User)
        .where(models.User.archived == False)
        .options(
            selectinload(models.User.profile),
            selectinload(models.User.programs),
        )
    )
    return db.scalars(stmt).all()

@router.get("/{user_id}", response_model=schemas.UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(models.User)
        .where(models.User.id == user_id, models.User.archived == False)
        .options(
            joinedload(models.User.profile),
            selectinload(models.User.programs),
        )
    )
    user = db.scalar(stmt)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.put("/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, payload: schemas.UserCreate, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user or user.archived:
        raise HTTPException(status_code=404, detail="User not found")
    user.email = str(payload.email)
    if payload.profile:
        if user.profile:
            user.profile.full_name = payload.profile.full_name
            user.profile.age = payload.profile.age
        else:
            user.profile = models.UserProfile(**payload.profile.model_dump())
    db.add(user)
    db.flush()
    db.refresh(user)
    return user

@router.delete("/{user_id}", status_code=204)
def soft_delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.archived = True
    db.add(user)
    return None

@router.get("/by-condition/{min_weeks}", response_model=List[schemas.UserOut])
def users_by_program_weeks(min_weeks: int, db: Session = Depends(get_db)):
    stmt = (
        select(models.User)
        .join(models.Program, models.Program.user_id == models.User.id)
        .where(
            models.User.archived == False,
            models.Program.archived == False,
            models.Program.weeks >= min_weeks,
        )
        .options(selectinload(models.User.profile), selectinload(models.User.programs))
        .distinct()
    )
    return db.scalars(stmt).all()

@router.get("/with-many-children", response_model=List[schemas.UserOut])
def users_with_many_programs(n: int = Query(1, ge=1), db: Session = Depends(get_db)):
    sub = (
        select(models.User.id)
        .join(models.Program)
        .where(models.Program.archived == False)
        .group_by(models.User.id)
        .having(func.count(models.Program.id) > n)
    )
    stmt = (
        select(models.User)
        .where(models.User.id.in_(sub), models.User.archived == False)
        .options(selectinload(models.User.profile), selectinload(models.User.programs))
    )
    return db.scalars(stmt).all()

@router.get("/stats", response_model=List[schemas.UserProgramsCount])
def user_programs_stats(min_programs: int = Query(0, ge=0), db: Session = Depends(get_db)):
    stmt = (
        select(
            models.User.id.label("user_id"),
            models.User.email,
            func.count(models.Program.id).label("programs_count"),
        )
        .join(models.Program, models.Program.user_id == models.User.id, isouter=True)
        .where(models.User.archived == False, models.Program.archived == False)
        .group_by(models.User.id, models.User.email)
        .having(func.count(models.Program.id) > min_programs)
    )
    rows = db.execute(stmt).all()
    return [
        schemas.UserProgramsCount(user_id=r.user_id, email=r.email, programs_count=r.programs_count)
        for r in rows
    ]

@router.get("/avg-field", response_model=List[schemas.UserAvgWeeks])
def avg_weeks_per_user(db: Session = Depends(get_db)):
    stmt = (
        select(
            models.User.id.label("user_id"),
            models.User.email,
            func.avg(models.Program.weeks).label("avg_weeks"),
        )
        .join(models.Program, models.Program.user_id == models.User.id)
        .where(models.User.archived == False, models.Program.archived == False)
        .group_by(models.User.id, models.User.email)
    )
    rows = db.execute(stmt).all()
    return [
        schemas.UserAvgWeeks(user_id=r.user_id, email=r.email, avg_weeks=float(r.avg_weeks))
        for r in rows
    ]
