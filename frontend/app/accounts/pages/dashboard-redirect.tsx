import { redirect } from "react-router";
import { authContext } from "~/sessions.server";
import { dashboardPathForRole, isUserRole } from "~/shared/auth/dashboard-path";
import type { Route } from "./+types/dashboard-redirect";

export function loader({ context }: Route.LoaderArgs) {
  const role = context.get(authContext).get("role");

  if (!isUserRole(role)) {
    throw redirect("/login");
  }

  throw redirect(dashboardPathForRole(role));
}
