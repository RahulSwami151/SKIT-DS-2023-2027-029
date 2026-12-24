"""
api.py
--------
User Story: Dependency Detection
Week 3 (final 30%) — FastAPI endpoints exposing dependency detection
and graph data to the frontend.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_session
from .persistence import detect_and_persist_dependencies
from .graph_builder import build_dependency_graph,build_task_recommendations, export_graph_for_frontend

router = APIRouter(prefix="/students/{student_id}", tags=["dependencies"])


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

@router.get("/recommendations")
def get_recommendations_endpoint(
    student_id: int,
    session: Session = Depends(get_session),
):
    try:
        return build_task_recommendations(session, student_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
