import type { components } from "~/shared/api/schema";

export type UserRole = components["schemas"]["RoleEnum"];

const DASHBOARD_PATHS: Record<UserRole, string> = {
  admin: "/dashboard/admin",
  resident: "/dashboard/resident",
  security: "/dashboard/security",
};

export function isUserRole(value: unknown): value is UserRole {
  return typeof value === "string" && Object.hasOwn(DASHBOARD_PATHS, value);
}

export function dashboardPathForRole(role: UserRole): string {
  return DASHBOARD_PATHS[role];
}
