import { createCookieSessionStorage, redirect } from "react-router";

export type SessionData = {
  accessToken: string;
  refreshToken: string;
  // Cookie values arrive untrusted; validate with isUserRole before using them.
  role: string;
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

export function getSessionFromRequest(request: Request) {
  return getSession(request.headers.get("Cookie"));
}

export async function redirectToLogin(session: AuthSession) {
  return redirect("/login", {
    headers: { "Set-Cookie": await destroySession(session) },
  });
}
