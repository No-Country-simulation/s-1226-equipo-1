import { Outlet } from "react-router";
import { authMiddleware } from "~/sessions.server";
import type { Route } from "./+types/protected-layout";

export const middleware: Route.MiddlewareFunction[] = [authMiddleware];

export function loader() {
  return null;
}

export default function ProtectedLayout() {
  return <Outlet />;
}
