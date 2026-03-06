from __future__ import annotations

from typing import Any

from google.genai import types

from mcp_server.src.app.ports import ApprovalStorePort, LanguageModelPort, SreToolGatewayPort
from mcp_server.src.utils.approval_store import apply_approved_patch, create_patch_proposal, set_patch_approval


class GeminiLanguageModelGateway(LanguageModelPort):
    def __init__(self, client: Any):
        self._client = client

    @classmethod
    def from_default_client(cls) -> "GeminiLanguageModelGateway":
        from mcp_server.src.models.get_model import client

        return cls(client)

    def generate_json(self, *, model_id: str, prompt: str, response_schema: type[Any]) -> Any:
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
        )
        response = self._client.models.generate_content(
            model=model_id,
            contents=prompt,
            config=config,
        )
        return response.parsed

    def generate_text(self, *, model_id: str, prompt: str) -> str:
        response = self._client.models.generate_content(
            model=model_id,
            contents=prompt,
        )
        return getattr(response, "text", "") or ""


class SreGuardianToolGateway(SreToolGatewayPort):
    def __init__(self) -> None:
        from mcp_server.src.mcp_tools import sre_guardian

        self._tools = sre_guardian

    def logs_query(self, *, context_id: str, query: str, limit: int = 200) -> Any:
        return self._tools.logs_query(context_id=context_id, query=query, limit=limit)

    def metrics_query(self, *, context_id: str, metric_name: str) -> Any:
        return self._tools.metrics_query(context_id=context_id, metric_name=metric_name)

    def deploys_list(self, *, context_id: str) -> Any:
        return self._tools.deploys_list(context_id=context_id)

    def incident_get_context(self, *, context_id: str) -> Any:
        return self._tools.incident_get_context(context_id=context_id)

    def runbooks_search(self, *, context_id: str, query: str, limit: int = 5) -> Any:
        return self._tools.runbooks_search_tool(context_id=context_id, query=query, limit=limit)

    def runbooks_get(self, *, context_id: str, runbook_id: str) -> Any:
        return self._tools.runbooks_get_tool(context_id=context_id, runbook_id=runbook_id)

    def patch_generate(self, *, original_text: str, updated_text: str, filename: str = "RUNBOOK.md") -> Any:
        return self._tools.patch_generate(
            original_text=original_text,
            updated_text=updated_text,
            filename=filename,
        )


class PatchApprovalStoreGateway(ApprovalStorePort):
    def create_patch_proposal(
        self,
        *,
        filename: str,
        updated_text: str,
        original_text: str = "",
        summary: str | None = None,
    ) -> dict[str, Any]:
        return create_patch_proposal(
            filename=filename,
            updated_text=updated_text,
            original_text=original_text,
            summary=summary,
        )

    def set_patch_approval(
        self,
        *,
        proposal_id: str,
        approved: bool,
        approved_by: str | None = None,
    ) -> dict[str, Any]:
        return set_patch_approval(
            proposal_id=proposal_id,
            approved=approved,
            approved_by=approved_by,
        )

    def apply_approved_patch(self, *, proposal_id: str) -> dict[str, Any]:
        return apply_approved_patch(proposal_id)
