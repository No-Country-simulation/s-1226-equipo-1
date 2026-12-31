import { redirect } from "react-router";
import { authContext } from "~/shared/auth/auth-middleware.server";
import { dashboardPathForRole } from "~/shared/auth/dashboard-path";
import type { Route } from "./+types/dashboard-redirect";

export function loader({ context }: Route.LoaderArgs) {
  const { role } = context.get(authContext);

  throw redirect(dashboardPathForRole(role));
}
