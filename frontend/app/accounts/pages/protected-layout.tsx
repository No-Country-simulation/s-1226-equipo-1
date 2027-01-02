import { Outlet } from "react-router";
import { authMiddleware } from "~/shared/auth/auth-middleware.server";
import type { Route } from "./+types/protected-layout";

export const middleware: Route.MiddlewareFunction[] = [authMiddleware];

export function loader() {
  return null;
}

export default function ProtectedLayout() {
  return <Outlet />;
}
