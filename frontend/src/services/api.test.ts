import { describe, expect, it } from "vitest";
import { HealthResponseSchema } from "./api";

describe("IntelliSys API Schemas", () => {
  it("validates health response schema accurately", () => {
    const sample = {
      status: "ok",
      app: "IntelliSys AI",
      version: "2.4.0",
      mode: "SIMULATION",
      live_agent_connected: false,
      models_loaded: true,
    };
    const parsed = HealthResponseSchema.parse(sample);
    expect(parsed.status).toBe("ok");
    expect(parsed.models_loaded).toBe(true);
  });

  it("rejects malformed health payloads", () => {
    expect(() => HealthResponseSchema.parse({ status: "ok" })).toThrow();
  });
});
