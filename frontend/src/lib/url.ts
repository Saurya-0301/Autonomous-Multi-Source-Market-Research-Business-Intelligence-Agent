export function isClickableExternalUrl(url: string | null | undefined, isMock = false): boolean {
  if (!url || isMock) return false;
  try {
    const parsed = new URL(url);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

