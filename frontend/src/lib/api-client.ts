import type { ReadinessStatus } from "@/types/platform";

export const apiBaseUrl =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  const payload = (await response.json()) as T | { detail?: string; error?: { message?: string } };
  if (!response.ok) {
    const errorMessage =
      (typeof payload === "object" && payload !== null && "error" in payload && payload.error?.message) ||
      (typeof payload === "object" && payload !== null && "detail" in payload && payload.detail) ||
      `Request failed with status ${response.status}`;
    throw new Error(errorMessage);
  }
  return payload as T;
}

export function fetchReadiness(): Promise<ReadinessStatus> {
  return apiFetch<ReadinessStatus>("/health/ready");
}

