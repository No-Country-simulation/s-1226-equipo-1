import {
  type RouteConfig,
  index,
  layout,
  route,
} from "@react-router/dev/routes";

export default [
  route("activate", "accounts/pages/activate-invitation.tsx"),
  route("login", "accounts/pages/login.tsx"),
  route("request-access", "accounts/pages/request-access.tsx"),
  route("forgot-password", "accounts/pages/forgot-password.tsx"),
  route("reset-password", "accounts/pages/reset-password.tsx"),
  index("home/pages/home.tsx"),
  layout("accounts/pages/protected-layout.tsx", [
    route("admin/users", "accounts/pages/admin-users.tsx"),
    route("admin/setup", "accounts/pages/initial-setup.tsx"),
    route("residents/dashboard", "residents/pages/dashboard.tsx"),
  ]),
] satisfies RouteConfig;
