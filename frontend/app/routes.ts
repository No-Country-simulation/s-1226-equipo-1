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
    route("admin/access-requests", "accounts/pages/admin-access-requests.tsx"),
    route("admin/users", "accounts/pages/admin-users.tsx"),
    route("admin/setup", "accounts/pages/initial-setup.tsx"),
    route("admin/buildings", "accounts/pages/admin-buildings.tsx"),
    route(
      "admin/buildings/:buildingId",
      "accounts/pages/admin-building-detail.tsx",
    ),
    route("admin/units", "accounts/pages/admin-units.tsx"),
    route("admin/access", "accounts/pages/admin-operations.tsx", {
      id: "admin-access",
    }),
    route("admin/packages", "accounts/pages/admin-operations.tsx", {
      id: "admin-packages",
    }),
    route("admin/events", "accounts/pages/admin-operations.tsx", {
      id: "admin-events",
    }),
    route("admin/maintenance", "accounts/pages/admin-operations.tsx", {
      id: "admin-maintenance",
    }),
    route("residents/dashboard", "residents/pages/dashboard.tsx"),
  ]),
] satisfies RouteConfig;
