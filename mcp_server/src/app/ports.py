from __future__ import annotations

from typing import Any, Protocol


class LanguageModelPort(Protocol):
    def generate_json(self, *, model_id: str, prompt: str, response_schema: type[Any]) -> Any:
        ...

    def generate_text(self, *, model_id: str, prompt: str) -> str:
        ...


class SreToolGatewayPort(Protocol):
    def logs_query(self, *, context_id: str, query: str, limit: int = 200) -> Any:
        ...

    def metrics_query(self, *, context_id: str, metric_name: str) -> Any:
        ...

    def deploys_list(self, *, context_id: str) -> Any:
        ...

    def incident_get_context(self, *, context_id: str) -> Any:
        ...

    def runbooks_search(self, *, context_id: str, query: str, limit: int = 5) -> Any:
        ...

    def runbooks_get(self, *, context_id: str, runbook_id: str) -> Any:
        ...

    def patch_generate(self, *, original_text: str, updated_text: str, filename: str = "RUNBOOK.md") -> Any:
        ...


class ApprovalStorePort(Protocol):
    def create_patch_proposal(
        self,
        *,
        filename: str,
        updated_text: str,
        original_text: str = "",
        summary: str | None = None,
    ) -> dict[str, Any]:
        ...

    def set_patch_approval(
        self,
        *,
        proposal_id: str,
        approved: bool,
        approved_by: str | None = None,
    ) -> dict[str, Any]:
        ...

    def apply_approved_patch(self, *, proposal_id: str) -> dict[str, Any]:
        ...
