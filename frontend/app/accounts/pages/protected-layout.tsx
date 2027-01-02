import { apiClient } from "~/shared/api/client";
import { authContext, authMiddleware, destroySession } from "~/sessions.server";
import type { AuthSession } from "~/sessions.server";
import type { Route } from "./+types/protected-layout";
import { Form, Outlet, redirect } from "react-router";
import { Header } from "../components/header";
import { SidebarMenu } from "../components/sidebar-menu";
import type { AppRole } from "../components/nav-items";

export const middleware: Route.MiddlewareFunction[] = [authMiddleware];

export async function loader({ context, request }: Route.LoaderArgs) {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token) return logout(session);

  try {
    const result = await apiClient.GET("/api/dashboard/", {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (result.response.status === 401 || !result.data) return logout(session);
    const currentPath = new URL(request.url).pathname;
    if (
      result.data.role === "admin" &&
      result.data.initial_setup_required &&
      currentPath !== "/admin/setup"
    ) {
      throw redirect("/admin/setup");
    }
    return { role: result.data.role };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { role: "unknown" as const };
  }
}

export async function action({ context }: Route.ActionArgs) {
  const session = context.get(authContext);
  const refreshToken = session.get("refreshToken");
  if (refreshToken) {
    try {
      await apiClient.POST("/api/auth/logout/", {
        body: { refresh: refreshToken },
      });
    } catch {
      // The server-side session is cleared even if the backend cannot be reached.
    }
  }
  return logout(session);
}

export default function ProtectedLayout({ loaderData }: Route.ComponentProps) {
  return (
    <div className="min-h-screen bg-background">
      <SidebarMenu role={appRole(loaderData.role)} label="Ediflow" />
      <div className="pb-20 lg:pl-64 lg:pb-0">
        <Header
          title={"Ediflow · " + roleTitle(loaderData.role)}
          label={roleTitle(loaderData.role)}
          action={
            <Form method="post">
              <button
                type="submit"
                className="min-h-10 shrink-0 rounded-xl border border-border px-3 text-sm font-semibold hover:bg-accent sm:px-4"
              >
                Cerrar sesión
              </button>
            </Form>
          }
        />
        <Outlet />
      </div>
    </div>
  );
}

function roleTitle(role: string) {
  return (
    {
      admin: "Administración",
      security: "Seguridad",
      resident: "Residente",
      maintenance: "Mantenimiento",
    } as Record<string, string>
  )[role] ?? "Cuenta";
}

function appRole(role: string): AppRole {
  if (
    role === "admin" ||
    role === "security" ||
    role === "resident" ||
    role === "maintenance"
  ) {
    return role;
  }
  return "unknown";
}

async function logout(session: AuthSession) {
  return redirect("/login", {
    headers: { "Set-Cookie": await destroySession(session) },
  });
}
