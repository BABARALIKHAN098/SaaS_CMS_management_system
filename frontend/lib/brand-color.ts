const DEFAULT_BRAND = "#2563eb";

function channels(hex: string) {
  return [1, 3, 5].map((offset) => Number.parseInt(hex.slice(offset, offset + 2), 16));
}

function luminance(hex: string) {
  const [red, green, blue] = channels(hex).map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return red * 0.2126 + green * 0.7152 + blue * 0.0722;
}

export function buildBrandColors(primary: string) {
  const brand = /^#[\da-f]{6}$/i.test(primary) ? primary : DEFAULT_BRAND;
  const lightness = luminance(brand);
  const blackContrast = (lightness + 0.05) / 0.05;
  const whiteContrast = 1.05 / (lightness + 0.05);
  const onBrand = blackContrast >= whiteContrast ? "#000000" : "#ffffff";
  // Move the fill away from the chosen foreground so hover improves contrast.
  const hoverTarget = onBrand === "#000000" ? 255 : 0;
  const hover = "#" + channels(brand)
    .map((channel) => Math.round(channel * 0.86 + hoverTarget * 0.14).toString(16).padStart(2, "0"))
    .join("");
  return { brand, hover, onBrand };
}
