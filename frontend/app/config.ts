function resolveApiBase(): string {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL;
  if (process.env.NODE_ENV === "production") {
    if (!apiUrl) {
      throw new Error("NEXT_PUBLIC_API_URL is not configured.");
    }
    return apiUrl;
  }
  return apiUrl ?? "http://localhost:8000";
}

export const API_BASE = resolveApiBase();
