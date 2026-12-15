// Server-side only. Expose through your authenticated CopilotKit runtime.
import { HttpAgent } from "@ag-ui/client";
import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export function qrmAgent() {
  const home = process.env.QRM_HOME || join(homedir(), "PQIMS-Engage-1.1");
  const token = readFileSync(join(home, "integration.token"), "utf8").trim();
  const port = Number(process.env.QRM_PORT || "8765");
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw Error("Invalid QRM_PORT");
  return new HttpAgent({ url: "http://127.0.0.1:" + port + "/ag-ui", headers: {Authorization: "Bearer " + token} });
}
