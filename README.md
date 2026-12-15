# PQIMS Engage — QRM Agent v1.1

**Multi-platform integration release | Local AI enabled**

I have upgraded the previous RC1 into a standalone QRM Agent with standardized integration interfaces, allowing you to connect it to different AI platforms without rewriting the deterministic risk engine.

## 1. Download the complete package

| Deliverable | Download |
|---|---|
| **Runtime application and integration connectors** | [QRM Agent v1.1 Runtime](https://chatgpt.com/library?file_id=libfile_fde3_f-ebe3bcb163088191a9ca4165ed90abc9_7545b73b638c81918a63b3998c704f5f&account_id=personal) |
| **Full source code, policies and automated tests** | [QRM Agent v1.1 Source](https://chatgpt.com/library?file_id=libfile_fde3_f-732f38f70f3c819196402cf8e8f431ad_7545b73b638c81918a63b3998c704f5f&account_id=personal) |
| **Integration guide and verification results** | [Interactive Integration Guide](https://chatgpt.com/library?file_id=libfile_fde3_f-54cf5a67d57481919c9d3929133a689e_7545b73b638c81918a63b3998c704f5f&account_id=personal) |

## 2. Platform compatibility

| Platform | Integration method | Delivered |
|---|---|---|
| CopilotKit | AG-UI / HttpAgent | Server-side connector |
| Google Antigravity | MCP | Configuration generator |
| Claude Desktop | MCP | Configuration generator |
| Claude Code | MCP | Configuration generator |
| OpenBot by CopilotKit | AG-UI | Endpoint configuration |
| OpenCode | MCP | Configuration generator |
| Ollama | Native local API | Model adapter |
| LM Studio | OpenAI-compatible API | Model adapter |
| llama.cpp / vLLM | Compatible Chat Completions endpoint | Configurable adapter |
| Other ERP / eQMS / AI platforms | REST / OpenAPI / MCP | Integration API |

The integration architecture follows the published interfaces for CopilotKit, Antigravity, Claude, OpenCode and OpenBot. [docs.copilotkit.ai](https://docs.copilotkit.ai/backend/copilot-runtime?utm_source=chatgpt.com)

## 3. New reference architecture

```mermaid
flowchart TD
    A["Claude · Antigravity · OpenCode"] --> M["MCP Server"]
    B["CopilotKit · OpenBot"] --> G["AG-UI"]
    C["ERP · eQMS · PQIMS"] --> R["REST / OpenAPI"]

    M --> Q["QRM Agent v1.1"]
    G --> Q
    R --> Q

    Q --> L["Local AI Model"]
    Q --> D["Deterministic Engine"]
    Q --> H["Human Review Inbox"]

    D --> F["Formality F1–F4"]
    D --> S["Risk Evaluation"]
    D --> K["Knowledge Loop"]

    H --> U["Quality Unit Approval"]
    U --> T["Audit Trail & Replay"]
```

The original separation of responsibilities remains intact.

- **AI** proposes classifications, explanations and controls.
- **Deterministic Engine** calculates scores, formality and governance requirements.
- **Human reviewers** retain classification and acceptance authority.

## 4. Six integration tools

Every connected AI platform can access the following tools through the supported interfaces.

| Tool | Function |
|---|---|
| `qrm_info` | Retrieve policy, configuration and controlled vocabulary |
| `qrm_demo` | Execute the reference HPLC scenario |
| `qrm_preview` | Perform an evidence-based, unverified risk simulation |
| `qrm_advise` | Obtain advisory suggestions from a local model |
| `qrm_submit` | Submit an assessment to the human review inbox |
| `qrm_status` | Retrieve permitted assessment status using a receipt |

External agents cannot autonomously approve, sign or close assessments.

## 5. Local AI model support

You can configure the model through `local-model.json` without modifying the source code.

### Option A — Ollama

```json
{
  "provider": "ollama",
  "model": "qwen2.5:7b",
  "port": 11434
}
```

### Option B — LM Studio or compatible local server

```json
{
  "provider": "openai-local",
  "model": "YOUR-LOADED-MODEL-ID",
  "port": 1234
}
```

### Option C — Deterministic operation without AI

```json
{
  "provider": "disabled"
}
```

The architecture allows you to change locally hosted models independently of the deterministic engine. The local inference adapters follow the Ollama and OpenAI-compatible interfaces. [Ollama](https://docs.ollama.com/api/generate?utm_source=chatgpt.com)

## 6. Installation and startup

### Windows

1. Extract the Runtime ZIP.
2. Install Python 3.10 or newer.
3. Run `Configure.cmd`.
4. Run `Start.cmd`.
5. Open [http://127.0.0.1:8765](http://127.0.0.1:8765).

The configuration generator creates the following integration files using your actual installation paths.

- `mcp_config.json`
- `claude_desktop_config.json`
- `claude_code.json`
- `opencode.json`
- `openbot.json`
- `openapi.json`

### First technical test

```bash
python Engage.pyz demo
```

Expected results:

| Parameter | Expected result |
|---|---|
| Initial RPN | 60 — HIGH |
| Formality | F3 |
| Residual RPN | 10 — LOW |
| Critical flag | Retained |
| Approval authority | QA Manager |
| Review period | 90 days |
| New signal | Escalation to F4 |

## 7. Actual verification results

| Verification | Result |
|---|---|
| Original 36 automated tests | ✅ PASS |
| MCP SDK initialization | ✅ PASS |
| MCP stdio tool discovery and execution | ✅ PASS |
| MCP Streamable HTTP | ✅ PASS |
| AG-UI event streaming | ✅ PASS |
| REST API and OpenAPI input schemas | ✅ PASS |
| Numeric score injection rejection | ✅ PASS |
| Duplicate submission prevention | ✅ PASS |
| Human review inbox | ✅ PASS |
| Unauthorized approval prevention | ✅ PASS |
| Local Ollama adapter with mock model | ✅ PASS |
| Local Chat Completions adapter with mock model | ✅ PASS |
| Deterministic operation without AI | ✅ PASS |
| Reproducible application build | ✅ PASS |

## 8. Release classification

| Field | Status |
|---|---|
| Software version | **1.1.0** |
| Release type | Integration and training release |
| Deployment | Local / On-premises workstation |
| Source code | Included separately |
| LLM dependency | Optional |
| Integration protocols | MCP, AG-UI, REST, OpenAPI |
| GMP production approval | Pending |

**Important limitations:** The integration protocols were tested using actual MCP SDK clients and HTTP clients. The individual commercial host applications, live local model inference, Windows installation and visual browser rendering have not been independently verified. Hosted or remote platforms require an appropriately secured, reachable gateway.

The current implementation also retains the simplified FTA, HACCP and HAZOP capabilities from RC1. Production-grade electronic signatures, enterprise identity management, authoritative evidence integration and site qualification remain outstanding.

My recommendation is to adopt **PQIMS QRM Agent v1.1 as the reusable integration baseline for the wider PQIMS multi-agent ecosystem**, maintaining one deterministic engine across all AI providers and deployment environments.

# PQIMS Engage A-QRM 1.1.0
Build with `python build.py` from this directory. The generated runtime/Engage.pyz needs Python 3.10+ with SQLite. Run `python runtime/Engage.pyz demo` offline or `python runtime/Engage.pyz` to launch. See runtime/Integration-Guide.html, docs/Engineering.md and docs/verification.txt. This is an integration and training release. Use synthetic data only.
