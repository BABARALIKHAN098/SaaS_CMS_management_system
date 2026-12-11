import { describe, expect, it } from "vitest";
import { buildBrandColors } from "../lib/brand-color";

function luminance(hex: string) {
  return [0.2126, 0.7152, 0.0722].reduce((total, weight, index) => {
    const offset = 1 + index * 2;
    const channel = Number.parseInt(hex.slice(offset, offset + 2), 16) / 255;
    const linear = channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    return total + weight * linear;
  }, 0);
}

describe("tenant brand colors", () => {
  it.each(["#2563eb", "#16a34a", "#000000", "#ffffff", "#777777", "#ffff00", "#0000ff"])(
    "gives %s readable button text in its normal and hover states",
    (primary) => {
      const { brand, hover, onBrand } = buildBrandColors(primary);
      const foreground = luminance(onBrand);
      for (const background of [brand, hover]) {
        const fill = luminance(background);
        const contrast = (Math.max(fill, foreground) + 0.05) / (Math.min(fill, foreground) + 0.05);
        expect(contrast).toBeGreaterThanOrEqual(4.5);
      }
    },
  );

  it("falls back when the tenant color is invalid", () => {
    expect(buildBrandColors("invalid")).toEqual(buildBrandColors("#2563eb"));
  });
});
