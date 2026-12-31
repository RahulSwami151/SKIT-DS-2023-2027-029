"""Build dependency graph data for the frontend."""

from datetime import datetime, timezone
from typing import Any, Dict, Set

import networkx as nx
from sqlalchemy.orm import Session

from .models import JournalEntry, Task, TaskDependency
from .sor_scoring import calculate_sor_score


def calculate_overload_associations(graph: nx.DiGraph) -> Dict[int, int]:
    """Count each task's unique, incomplete prerequisite chain."""
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("Cannot calculate overload for a cyclic dependency graph.")

    prerequisite_first_graph = graph.reverse(copy=False)
    unresolved_prerequisites: Dict[int, Set[int]] = {}
    for task_id in nx.topological_sort(prerequisite_first_graph):
        unresolved: Set[int] = set()
        if graph.nodes[task_id].get("status") != "completed":
            for prerequisite_id in prerequisite_first_graph.predecessors(task_id):
                if graph.nodes[prerequisite_id].get("status") != "completed":
                    unresolved.add(prerequisite_id)
                    unresolved.update(unresolved_prerequisites[prerequisite_id])
        unresolved_prerequisites[task_id] = unresolved

    return {
        task_id: len(prerequisites)
        for task_id, prerequisites in unresolved_prerequisites.items()
    }


def calculate_prerequisite_priorities(graph: nx.DiGraph) -> Dict[int, int]:
    """Count unfinished tasks that each task unblocks through its prerequisite chain."""
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("Cannot calculate prerequisite priority for a cyclic dependency graph.")

    priorities = {task_id: 0 for task_id in graph.nodes}
    for dependent_id in graph.nodes:
        if graph.nodes[dependent_id].get("status") == "completed":
            continue

        pending = list(graph.successors(dependent_id))
        visited: Set[int] = set()
        while pending:
            prerequisite_id = pending.pop()
            if prerequisite_id in visited:
                continue
            visited.add(prerequisite_id)
            if graph.nodes[prerequisite_id].get("status") == "completed":
                continue
            priorities[prerequisite_id] += 1
            pending.extend(graph.successors(prerequisite_id))

    return priorities


def build_dependency_graph(session: Session, student_id: int) -> nx.DiGraph:
    graph = nx.DiGraph()
    tasks = session.query(Task).filter(Task.student_id == student_id).all()
    task_ids = {task.id for task in tasks}

    for task in tasks:
        graph.add_node(
            task.id,
            title=task.title,
            task_type=task.task_type.value,
            subject=task.subject,
            deadline=task.deadline,
            status=task.status,
            priority=task.priority,
            importance=task.importance,
            mood=task.mood,
        )

    dependencies = (
        session.query(TaskDependency)
        .filter(TaskDependency.task_id.in_(task_ids))
        .all()
        if task_ids
        else []
    )
    for dependency in dependencies:
        if dependency.prerequisite_task_id in task_ids:
            graph.add_edge(
                dependency.task_id,
                dependency.prerequisite_task_id,
                reason=dependency.reason,
            )

    return graph


def export_graph_for_frontend(graph: nx.DiGraph) -> Dict[str, Any]:
    overload_associations = calculate_overload_associations(graph)
    prerequisite_priorities = calculate_prerequisite_priorities(graph)
    now = datetime.now(timezone.utc)
    nodes = []
    for node_id, attributes in graph.nodes(data=True):
        score = calculate_sor_score(
            importance=attributes["importance"],
            overload_association=overload_associations[node_id],
            prerequisite_priority=prerequisite_priorities[node_id],
            deadline=attributes["deadline"],
            mood=attributes["mood"],
            now=now,
        )
        nodes.append(
            {
                "id": node_id,
                **attributes,
                "structural_impact": score["sor_components"]["structural_impact"],
                "prerequisite_priority": prerequisite_priorities[node_id],
                **score,
            }
        )
    nodes.sort(key=lambda node: (-node["prerequisite_priority"], node["id"]))

    return {
        "nodes": nodes,
        "edges": [
            {"source": source, "target": target, **attributes}
            for source, target, attributes in graph.edges(data=True)
        ],
    }
def get_available_capacity(session: Session, student_id: int) -> int:
    """Get the user's latest 1-5 energy rating as an available capacity value."""
    check_in = (
        session.query(JournalEntry)
        .filter(JournalEntry.user_id == student_id)
        .order_by(JournalEntry.created_at.desc())
        .first()
    )
    if check_in is None:
        return 3
    return max(1, min(5, int(check_in.energy_level)))


def estimate_task_effort(task: Dict[str, Any]) -> int:
    """Estimate task effort on a 1-5 scale from task priority or importance."""
    priority = task.get("priority")
    if priority is not None:
        try:
            return max(1, min(5, int(priority)))
        except (TypeError, ValueError):
            pass
    return {"High": 5, "Med": 3, "Low": 1}.get(task.get("importance"), 3)


def build_task_recommendations(
    session: Session,
    student_id: int,
    available_capacity: float = None,
) -> Dict[str, Any]:
    graph = build_dependency_graph(session, student_id)
    nodes = export_graph_for_frontend(graph)["nodes"]
    if available_capacity is None:
        available_capacity = get_available_capacity(session, student_id)
    try:
        capacity = float(available_capacity)
    except (TypeError, ValueError) as exc:
        raise ValueError("Available capacity must be a number from 1 to 5.") from exc
    if not 1 <= capacity <= 5:
        raise ValueError("Available capacity must be from 1 to 5.")

    eligible = [
        node
        for node in nodes
        if node["status"] != "completed"
        and all(
            graph.nodes[prerequisite_id]["status"] == "completed"
            for prerequisite_id in graph.successors(node["id"])
        )
    ]
    for node in eligible:
        effort = estimate_task_effort(node)
        node["estimated_effort"] = effort
        node["available_capacity"] = capacity
        node["capacity_fit"] = effort <= capacity
    eligible.sort(
        key=lambda node: (
            not node["capacity_fit"],
            -node["sor_score"],
            node["id"],
        )
    )

    return {
        "next_task": eligible[0] if eligible else None,
        "recommendations": eligible,
        "available_capacity": capacity,
    }
