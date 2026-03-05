# MCP Prompt Flow (Claude -> SRE First Responder)

```mermaid
flowchart TD
    A["User in Claude<br/>selects MCP prompt:<br/>sre_triage_execution_prompt"] --> B["Claude calls prompts/get<br/>with user_query + optional context_id"]
    B --> C["MCP Server register_mcp_prompts<br/>build_sre_execution_prompt returns instructions"]
    C --> D["Claude follows prompt instructions<br/>and starts tool execution loop"]

    D --> E{context_id provided?}
    E -- No --> F["Call tool incident_start_context<br/>infer service env start end"]
    F --> G["Receive context_id"]
    E -- Yes --> G["Use provided context_id"]

    G --> H["Phase 1 parallel tool calls"]
    H --> H1["logs_query"]
    H --> H2["metrics_query"]
    H --> H3["deploys_list"]
    H --> H4["runbooks_search_tool"]
    H1 --> I["Evidence aggregation"]
    H2 --> I
    H3 --> I
    H4 --> I

    I --> J{Deploy correlation likely?}
    J -- Yes --> K["Phase 2 patch_generate<br/>produce proposed diff"]
    J -- No --> L["Phase 2 expand investigation<br/>additional logs metrics runbooks"]
    K --> M["Build structured incident report JSON"]
    L --> M

    M --> N["Request approval gate"]
    N --> N1["tool request_patch_approval<br/>returns proposal_id approved false"]
    N1 --> O["Claude presents report and asks explicit y n"]

    O --> P{User decision}
    P -- No --> Q["tool set_patch_approval approved false"]
    Q --> R["Closed rejected<br/>no apply next actions escalation"]
    P -- Yes --> S["tool set_patch_approval approved true"]
    S --> T["tool apply_approved_patch"]
    T --> U["Closed approved and applied<br/>return applied_path and summary"]

    subgraph V["Tool backend resolution per call"]
      V1["_call_mcp tries _mcp_runtime"]
      V2["if missing then tries _sre_guardian_bindings"]
      V3["if missing and MCP_ENABLE_LOCAL_FALLBACK true<br/>use local scenario data from data/scenarios"]
      V1 --> V2 --> V3
    end

    H1 -.-> V
    H2 -.-> V
    H3 -.-> V
    H4 -.-> V
    F  -.-> V
    K  -.-> V
```

## Notes
- Patch application is server-enforced and requires explicit approval state.
- In local/dev mode, tool calls can resolve against `data/scenarios` fixtures.
- In MCP stdio mode, server stdout must stay JSON-only.
