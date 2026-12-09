export interface FormattedDate {
  iso: string;
  display: string;
}

export function formatPostDate(
  rawDate?: string | null,
  monthFormat: "short" | "long" = "long",
): FormattedDate | null {
  if (!rawDate) {
    return null;
  }
  const parsed = new Date(rawDate);
  if (Number.isNaN(parsed.getTime())) {
    return null;
  }
  return {
    iso: parsed.toISOString(),
    display: parsed.toLocaleDateString("en-US", {
      year: "numeric",
      month: monthFormat,
      day: "numeric",
    }),
  };
}
