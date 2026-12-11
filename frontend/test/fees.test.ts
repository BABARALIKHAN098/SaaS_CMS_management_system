import { expect, test } from "vitest";
import { formatFee } from "../lib/fees";

test("formats minor units without rounding through a JavaScript number", () => {
  expect(formatFee("9007199254740993", "PKR")).toBe("PKR 90,071,992,547,409.93");
  expect(formatFee("-1", "PKR")).toBe("−PKR 0.01");
});
