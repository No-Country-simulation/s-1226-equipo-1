import {
  type RouteConfig,
  index,
  layout,
  route,
} from "@react-router/dev/routes";

export default [
  route("login", "accounts/pages/login.tsx"),
  route("request-access", "accounts/pages/request-access.tsx"),
  index("home/pages/home.tsx"),
  layout("accounts/pages/protected-layout.tsx", [
    route("residents/dashboard", "residents/pages/dashboard.tsx"),
  ]),
] satisfies RouteConfig;
