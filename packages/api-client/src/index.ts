import type { paths } from "./schema";

export type ApiPaths = paths;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly body: unknown,
  ) {
    super(`API request failed with status ${status}`);
    this.name = "ApiError";
  }
}

/**
 * Fetch a path that exists in the generated OpenAPI schema.
 * The path is typed, so a typo or a removed endpoint fails at compile time.
 */
export async function apiFetch<T>(
  baseUrl: string,
  path: keyof paths,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  const body = await response.json().catch(() => null);

  if (!response.ok) {
    throw new ApiError(response.status, body);
  }

  return body as T;
}

export type HealthResponse = {
  status: string;
  database: string;
};

export function getHealth(baseUrl: string): Promise<HealthResponse> {
  return apiFetch<HealthResponse>(baseUrl, "/api/v1/health/");
}
