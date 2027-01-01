import { apiClient } from "~/shared/api/client";
import { authContext, authMiddleware, destroySession } from "~/sessions.server";
import type { AuthSession } from "~/sessions.server";
import type { ReactNode } from "react";
import type { Route } from "./+types/protected-layout";
import { Form, Link, Outlet, redirect } from "react-router";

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
  const adminLinks = [
    ["Edificios", "/admin/buildings"],
    ["Unidades", "/admin/units"],
    ["Usuarios e invitaciones", "/admin/users"],
    ["Solicitudes de acceso", "/admin/access-requests"],
    ["Visitantes y accesos", "/admin/access"],
    ["Paquetes", "/admin/packages"],
    ["Áreas comunes y mudanzas", "/admin/events"],
    ["Mantenimiento e incidencias", "/admin/maintenance"],
  ];

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border bg-card">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link
            to="/residents/dashboard"
            className="font-extrabold tracking-tight"
          >
            EDIFLOW{" "}
            <span className="font-medium text-muted-foreground">
              · {roleTitle(loaderData.role)}
            </span>
          </Link>
          <Form method="post">
            <button
              type="submit"
              className="min-h-10 rounded-xl border border-border px-4 text-sm font-semibold hover:bg-accent"
            >
              Cerrar sesión
            </button>
          </Form>
        </div>
        <nav
          aria-label="Navegación principal"
          className="mx-auto flex max-w-7xl gap-2 overflow-x-auto px-4 pb-3 sm:px-6"
        >
          <NavLink to="/residents/dashboard">Panel principal</NavLink>
          {loaderData.role === "admin" &&
            adminLinks.map(([label, href]) => (
              <NavLink key={href} to={href}>
                {label}
              </NavLink>
            ))}
        </nav>
      </header>
      <Outlet />
    </div>
  );
}

function NavLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link
      to={to}
      className="shrink-0 rounded-lg px-3 py-2 text-sm font-medium text-muted-foreground hover:bg-accent hover:text-foreground"
    >
      {children}
    </Link>
  );
}

function roleTitle(role: string) {
  return (
    (
      {
        admin: "Administración",
        security: "Seguridad",
        resident: "Residente",
        maintenance: "Mantenimiento",
      } as Record<string, string>
    )[role] ?? "Cuenta"
  );
}

async function logout(session: AuthSession) {
  return redirect("/login", {
    headers: { "Set-Cookie": await destroySession(session) },
  });
}
