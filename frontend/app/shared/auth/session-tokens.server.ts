import { apiClient } from "~/shared/api/client";
import type { AuthSession } from "~/sessions.server";

export function isAccessTokenExpired(accessToken: string | undefined) {
  if (!accessToken) {
    return true;
  }

  try {
    const payload = accessToken
      .split(".")[1]
      .replace(/-/g, "+")
      .replace(/_/g, "/");
    const { exp } = JSON.parse(atob(payload)) as { exp: number };
    return exp * 1000 <= Date.now();
  } catch {
    return true;
  }
}

export async function refreshSessionTokens(session: AuthSession) {
  const refreshToken = session.get("refreshToken");
  if (!refreshToken) {
    return false;
  }

  const result = await apiClient.POST("/api/auth/refresh/", {
    body: { refresh: refreshToken },
  });
  if (!result.data) {
    return false;
  }

  session.set("accessToken", result.data.access);
  session.set("refreshToken", result.data.refresh);
  return true;
}
