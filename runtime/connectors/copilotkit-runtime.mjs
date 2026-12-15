import { CopilotRuntime } from "@copilotkit/runtime/v2";
import { qrmAgent } from "./copilotkit.mjs";
export const runtime = new CopilotRuntime({ agents: { pqims_qrm: qrmAgent() } });
