"""In-memory patch approval state for MCP workflows."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

_PROPOSALS: dict[str, dict[str, Any]] = {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def create_patch_proposal(
    filename: str,
    updated_text: str,
    original_text: str = "",
    summary: str | None = None,
) -> dict[str, Any]:
    proposal_id = f"patch-{uuid4().hex[:10]}"
    proposal = {
        "proposal_id": proposal_id,
        "filename": filename,
        "original_text": original_text,
        "updated_text": updated_text,
        "summary": summary or "Patch proposal created",
        "approval_required": True,
        "approved": False,
        "approval_decision": "pending",
        "approved_by": None,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "applied": False,
        "applied_at": None,
    }
    _PROPOSALS[proposal_id] = proposal
    return proposal


def get_patch_proposal(proposal_id: str) -> dict[str, Any]:
    proposal = _PROPOSALS.get(proposal_id)
    if proposal is None:
        raise ValueError(f"Unknown proposal_id: {proposal_id}")
    return proposal


def set_patch_approval(proposal_id: str, approved: bool, approved_by: str | None = None) -> dict[str, Any]:
    proposal = get_patch_proposal(proposal_id)
    proposal["approved"] = bool(approved)
    proposal["approval_decision"] = "approved" if approved else "rejected"
    proposal["approved_by"] = approved_by or "human"
    proposal["updated_at"] = _now_iso()
    return proposal


def apply_approved_patch(proposal_id: str) -> dict[str, Any]:
    proposal = get_patch_proposal(proposal_id)
    if not proposal["approved"]:
        raise PermissionError("Patch cannot be applied: proposal is not approved.")

    path = Path(proposal["filename"]).resolve()
    cwd = Path.cwd().resolve()
    if not str(path).startswith(str(cwd)):
        raise PermissionError("Patch target must be inside the current workspace.")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(proposal["updated_text"], encoding="utf-8")

    proposal["applied"] = True
    proposal["applied_at"] = _now_iso()
    proposal["updated_at"] = _now_iso()
    proposal["applied_path"] = str(path)
    return proposal
