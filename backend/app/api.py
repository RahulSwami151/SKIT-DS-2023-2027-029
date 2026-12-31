"""
api.py
--------
User Story: Dependency Detection
Week 3 (final 30%) — FastAPI endpoints exposing dependency detection
and graph data to the frontend.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .database import get_session
from .persistence import detect_and_persist_dependencies
from .graph_builder import build_dependency_graph,build_task_recommendations, export_graph_for_frontend
from .models import JournalEntry, User

router = APIRouter(prefix="/students/{student_id}", tags=["dependencies"])

class JournalEntryCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    note: str = Field(min_length=1, max_length=5000)
    mood_rating: int = Field(ge=1, le=5)
    stress_level: int = Field(ge=1, le=5)
    energy_level: int = Field(ge=1, le=5)


def serialize_journal_entry(entry: JournalEntry):
    return {
        "id": entry.id,
        "user_id": entry.user_id,
        "title": entry.title,
        "note": entry.note,
        "mood_rating": entry.mood_rating,
        "stress_level": entry.stress_level,
        "energy_level": entry.energy_level,
        "created_at": entry.created_at,
    }


def require_student(session: Session, student_id: int):
    if session.get(User, student_id) is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")


@router.post("/detect-dependencies")
def detect_dependencies_endpoint(student_id: int, session: Session = Depends(get_session)):
    """Runs detection over the student's tasks and persists new dependencies."""
    created = detect_and_persist_dependencies(session, student_id)
    return {"new_dependencies_created": len(created)}


@router.get("/dependency-graph")
def get_dependency_graph_endpoint(student_id: int, session: Session = Depends(get_session)):
    """Returns the student's dependency graph as {nodes, edges} for the frontend."""
    graph = build_dependency_graph(session, student_id)
    try:
        return export_graph_for_frontend(graph)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/journal-entries", tags=["journal"])
def get_journal_entries_endpoint(
    student_id: int, session: Session = Depends(get_session)
):
    """Returns the student's journal entries, newest first."""
    require_student(session, student_id)
    entries = (
        session.query(JournalEntry)
        .filter(JournalEntry.user_id == student_id)
        .order_by(JournalEntry.created_at.desc(), JournalEntry.id.desc())
        .all()
    )
    return [serialize_journal_entry(entry) for entry in entries]


@router.post("/journal-entries", status_code=201, tags=["journal"])
def create_journal_entry_endpoint(
    student_id: int,
    entry_data: JournalEntryCreate,
    session: Session = Depends(get_session),
):
    """Saves a journal reflection and its check-in ratings to the student's profile."""
    require_student(session, student_id)
    title = entry_data.title.strip()
    note = entry_data.note.strip()
    if not title or not note:
        raise HTTPException(
            status_code=422, detail="Journal title and reflection cannot be blank."
        )

    entry = JournalEntry(
        user_id=student_id,
        title=title,
        note=note,
        mood_rating=entry_data.mood_rating,
        stress_level=entry_data.stress_level,
        energy_level=entry_data.energy_level,
    )
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return serialize_journal_entry(entry)
@router.get("/recommendations")
def get_recommendations_endpoint(
    student_id: int,
    session: Session = Depends(get_session),
    available_capacity: float = Query(
        default=None,
        ge=1,
        le=5,
        description="Available user capacity on a 1-5 scale.",
    ),
    capacity: float = Query(default=None, ge=1, le=5, include_in_schema=False),
):
    try:
        selected_capacity = (
            available_capacity if available_capacity is not None else capacity
        )
        return build_task_recommendations(
            session,
            student_id,
            available_capacity=selected_capacity,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
