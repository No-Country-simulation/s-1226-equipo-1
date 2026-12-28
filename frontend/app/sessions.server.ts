import { createCookieSessionStorage } from "react-router";

export type SessionData = {
  accessToken: string;
  refreshToken: string;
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
