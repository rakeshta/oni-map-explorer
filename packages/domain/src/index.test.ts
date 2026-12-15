import { expect, test } from "vitest";
import type { WorldGen } from "@oni-me/domain";

test("a WorldGen double satisfies the port", async () => {
  const gen: WorldGen = {
    version: async () => "744825+test",
    generate: async () => "{}",
    clusters: async () => "[]",
  };

  await expect(gen.version()).resolves.toBe("744825+test");
});
