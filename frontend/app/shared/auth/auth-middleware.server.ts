import { createContext, redirect, type MiddlewareFunction } from "react-router";
import {
  commitSession,
  getSessionFromRequest,
  redirectToLogin,
  type AuthSession,
} from "~/sessions.server";
import { isUserRole, type UserRole } from "./dashboard-path";
import {
  isAccessTokenExpired,
  refreshSessionTokens,
} from "./session-tokens.server";

export type AuthenticatedSession = {
  session: AuthSession;
  role: UserRole;
};

export const authContext = createContext<AuthenticatedSession>();

export const authMiddleware: MiddlewareFunction<Response> = async (
  { request, context },
  next,
) => {
  const session = await getSessionFromRequest(request);

  if (!session.has("refreshToken")) {
    throw redirect("/login");
  }

  const role = session.get("role");
  if (!isUserRole(role)) {
    throw await redirectToLogin(session);
  }

  let refreshed = false;
  if (isAccessTokenExpired(session.get("accessToken"))) {
    refreshed = await refreshSessionTokens(session);
    if (!refreshed) {
      throw await redirectToLogin(session);
    }
  }

  context.set(authContext, { session, role });

  const response = await next();
  if (refreshed) {
    response.headers.append("Set-Cookie", await commitSession(session));
  }
  return response;
};
