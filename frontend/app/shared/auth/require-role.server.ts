import { redirect, type MiddlewareFunction } from "react-router";
import { authContext } from "./auth-middleware.server";
import { dashboardPathForRole, type UserRole } from "./dashboard-path";

export function requireRole(
  requiredRole: UserRole,
): MiddlewareFunction<Response> {
  return async ({ context }, next) => {
    const { role } = context.get(authContext);

    if (role !== requiredRole) {
      throw redirect(dashboardPathForRole(role));
    }

    return next();
  };
}
