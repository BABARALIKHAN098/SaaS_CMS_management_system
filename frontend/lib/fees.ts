const wholeAmount = new Intl.NumberFormat("en-PK", { maximumFractionDigits: 0 });

export function formatFee(minorUnits: string, currency: string) {
  const amount = BigInt(minorUnits);
  const magnitude = amount < 0n ? -amount : amount;
  const major = wholeAmount.format(magnitude / 100n);
  const minor = String(magnitude % 100n).padStart(2, "0");
  return (amount < 0n ? "−" : "") + currency + " " + major + "." + minor;
}
