import { redirect, type MiddlewareFunction } from "react-router";
import { authContext } from "~/sessions.server";
import {
  dashboardPathForRole,
  isUserRole,
  type UserRole,
} from "./dashboard-path";

export function requireRole(
  requiredRole: UserRole,
): MiddlewareFunction<Response> {
  return async ({ context }, next) => {
    const role = context.get(authContext).get("role");

    if (!isUserRole(role)) {
      throw redirect("/login");
    }
    if (role !== requiredRole) {
      throw redirect(dashboardPathForRole(role));
    }

    return next();
  };
}
