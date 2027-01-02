import {
  createContext,
  createCookieSessionStorage,
  redirect,
} from "react-router";
import type { MiddlewareFunction } from "react-router";
import { apiClient } from "~/shared/api/client";
import { isUserRole, type UserRole } from "~/shared/auth/dashboard-path";

export type SessionData = {
  accessToken: string;
  refreshToken: string;
  role: UserRole;
};

const secret = process.env.SESSION_SECRET;

if (!secret) {
  throw new Error("SESSION_SECRET is not set");
}

const { getSession, commitSession, destroySession } =
  createCookieSessionStorage<SessionData>({
    cookie: {
      name: "__session",
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: process.env.NODE_ENV === "production",
      secrets: [secret],
      maxAge: 60 * 60 * 24,
    },
  });

export { getSession, commitSession, destroySession };

export type AuthSession = Awaited<ReturnType<typeof getSession>>;

export const authContext = createContext<AuthSession>();

export const authMiddleware: MiddlewareFunction<Response> = async (
  { request, context },
  next,
) => {
  const session = await getSession(request.headers.get("Cookie"));

  if (!session.has("refreshToken")) {
    throw redirect("/login");
  }

  if (!isUserRole(session.get("role"))) {
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  }

  let refreshed = false;
  if (isAccessTokenExpired(session.get("accessToken"))) {
    refreshed = await refreshTokens(session);
    if (!refreshed) {
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    }
  }

  context.set(authContext, session);

  const response = await next();
  if (refreshed) {
    response.headers.append("Set-Cookie", await commitSession(session));
  }
  return response;
};

function isAccessTokenExpired(accessToken: string | undefined) {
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

async function refreshTokens(session: AuthSession) {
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
