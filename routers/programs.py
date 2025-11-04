from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/programs", tags=["programs"])

@router.post("/", response_model=schemas.ProgramOut, status_code=201)
def create_program(payload: schemas.ProgramCreate, db: Session = Depends(get_db)):
    owner = db.get(models.User, payload.user_id)
    if not owner or owner.archived:
        raise HTTPException(status_code=404, detail="Owner not found")
    program = models.Program(user_id=payload.user_id, title=payload.title, weeks=payload.weeks)
    db.add(program)
    db.flush()
    db.refresh(program)
    return schemas.ProgramOut(
        id=program.id,
        title=program.title,
        weeks=program.weeks,
        archived=program.archived,
        owner_id=program.user_id,
    )

@router.get("/", response_model=List[schemas.ProgramOut])
def list_programs(db: Session = Depends(get_db)):
    stmt = select(models.Program).where(models.Program.archived == False)
    programs = db.scalars(stmt).all()
    return [
        schemas.ProgramOut(
            id=p.id,
            title=p.title,
            weeks=p.weeks,
            archived=p.archived,
            owner_id=p.user_id,
        )
        for p in programs
    ]

@router.get("/{program_id}", response_model=schemas.ProgramOut)
def get_program(program_id: int, db: Session = Depends(get_db)):
    program = db.get(models.Program, program_id)
    if not program or program.archived:
        raise HTTPException(status_code=404, detail="Program not found")
    return schemas.ProgramOut(
        id=program.id,
        title=program.title,
        weeks=program.weeks,
        archived=program.archived,
        owner_id=program.user_id,
    )

@router.put("/{program_id}", response_model=schemas.ProgramOut)
def update_program(program_id: int, payload: schemas.ProgramUpdate, db: Session = Depends(get_db)):
    program = db.get(models.Program, program_id)
    if not program or program.archived:
        raise HTTPException(status_code=404, detail="Program not found")
    if payload.title is not None:
        program.title = payload.title
    if payload.weeks is not None:
        program.weeks = payload.weeks
    if payload.archived is not None:
        program.archived = payload.archived
    db.add(program)
    db.flush()
    db.refresh(program)
    return schemas.ProgramOut(
        id=program.id,
        title=program.title,
        weeks=program.weeks,
        archived=program.archived,
        owner_id=program.user_id,
    )

@router.delete("/{program_id}", status_code=204)
def soft_delete_program(program_id: int, db: Session = Depends(get_db)):
    program = db.get(models.Program, program_id)
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    program.archived = True
    db.add(program)
    return None

@router.get("/by-condition/{domain}", response_model=List[schemas.ProgramOut])
def programs_by_owner_domain(domain: str, db: Session = Depends(get_db)):
    stmt = (
        select(models.Program)
        .join(models.User, models.Program.user_id == models.User.id)
        .where(
            models.Program.archived == False,
            models.User.archived == False,
            models.User.email.like(f"%@{domain}")
        )
    )
    programs = db.scalars(stmt).all()
    return [
        schemas.ProgramOut(
            id=p.id,
            title=p.title,
            weeks=p.weeks,
            archived=p.archived,
            owner_id=p.user_id,
        )
        for p in programs
    ]
