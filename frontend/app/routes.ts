import {
  type RouteConfig,
  index,
  layout,
  route,
} from "@react-router/dev/routes";

export default [
  route("login", "accounts/pages/login.tsx"),
  index("home/pages/home.tsx"),
  layout("accounts/pages/protected-layout.tsx", [
    route("dashboard", "accounts/pages/dashboard-redirect.tsx"),
    route("dashboard/admin", "admin/pages/dashboard.tsx"),
    layout("resident/pages/resident-layout.tsx", [
      route("dashboard/resident", "resident/pages/dashboard.tsx"),
    ]),
    route("dashboard/security", "security/pages/dashboard.tsx"),
  ]),
] satisfies RouteConfig;
