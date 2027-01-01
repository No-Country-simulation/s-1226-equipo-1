import { Link, redirect, useNavigation, useRevalidator } from "react-router";
import type { ReactNode } from "react";
import type { Route } from "./+types/dashboard";
import { Alert } from "~/shared/components/Alert";
import { Button } from "~/shared/components/button";
import { Card } from "~/shared/components/Card";
import { Spinner } from "~/shared/components/spinner";
import { authContext, destroySession } from "~/sessions.server";

type DashboardRole = "admin" | "security" | "resident" | "maintenance";

type DashboardBuilding = {
  id: number;
  name: string;
};

type DashboardActivity = {
  type: "package" | "move" | "common_area" | "maintenance_ticket";
  id: number;
  title: string;
  status: string;
  occurred_at: string;
  building: DashboardBuilding;
  unit: DashboardBuilding | null;
};

// Mirrors the response serializers in backend/config/dashboard.py.
type DashboardResponse = {
  role: DashboardRole;
  initial_setup_required: boolean;
  buildings: DashboardBuilding[];
  summary: {
    pending_packages: number | null;
    pending_common_area_requests: number | null;
    upcoming_moves: number | null;
    open_maintenance_tickets: number | null;
  };
  recent_activity: DashboardActivity[];
};

type DashboardLoaderData =
  | { kind: "success"; dashboard: DashboardResponse }
  | { kind: "forbidden" }
  | { kind: "http-error"; status: number }
  | { kind: "network-error" };

const roleTitles: Record<DashboardRole, string> = {
  admin: "Panel de administración",
  security: "Panel de seguridad",
  resident: "Panel del residente",
  maintenance: "Panel de mantenimiento",
};

const summaryCards = {
  pending_packages: "Paquetes pendientes",
  pending_common_area_requests: "Solicitudes de áreas comunes",
  upcoming_moves: "Mudanzas futuras",
  open_maintenance_tickets: "Incidencias abiertas o en progreso",
} as const;

type SummaryKey = keyof DashboardResponse["summary"];

const cardsByRole: Record<DashboardRole, SummaryKey[]> = {
  admin: [
    "pending_packages",
    "pending_common_area_requests",
    "upcoming_moves",
    "open_maintenance_tickets",
  ],
  security: [
    "pending_packages",
    "pending_common_area_requests",
    "upcoming_moves",
    "open_maintenance_tickets",
  ],
  resident: [
    "pending_packages",
    "pending_common_area_requests",
    "open_maintenance_tickets",
  ],
  maintenance: ["open_maintenance_tickets"],
};

const activityLabels: Record<DashboardActivity["type"], string> = {
  package: "Paquete",
  move: "Mudanza",
  common_area: "Área común",
  maintenance_ticket: "Incidencia",
};

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Panel | Ediflow" },
    {
      name: "description",
      content: "Consulta el resumen y la actividad de tu comunidad en Ediflow.",
    },
  ];
}

export async function loader({ context }: Route.LoaderArgs) {
  const session = context.get(authContext);
  const accessToken = session.get("accessToken");

  if (!accessToken) {
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  }

  try {
    const response = await fetch(
      `${process.env.API_URL || "http://localhost:8000"}/api/dashboard/`,
      {
        headers: {
          Accept: "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
      },
    );

    if (response.status === 401) {
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    }

    if (response.status === 403) {
      return { kind: "forbidden" } satisfies DashboardLoaderData;
    }

    if (!response.ok) {
      return {
        kind: "http-error",
        status: response.status,
      } satisfies DashboardLoaderData;
    }

    const dashboard = (await response.json()) as DashboardResponse;
    if (dashboard.role === "admin" && dashboard.initial_setup_required) {
      throw redirect("/admin/setup");
    }
    return { kind: "success", dashboard } satisfies DashboardLoaderData;
  } catch (error) {
    if (error instanceof Response) {
      throw error;
    }
    return { kind: "network-error" } satisfies DashboardLoaderData;
  }
}

export function HydrateFallback() {
  return (
    <main className="mx-auto flex min-h-64 max-w-6xl items-center justify-center p-6">
      <Spinner label="Cargando el panel" size="lg" />
    </main>
  );
}

export default function Dashboard({ loaderData }: Route.ComponentProps) {
  const navigation = useNavigation();
  const revalidator = useRevalidator();

  if (navigation.state !== "idle") {
    return <HydrateFallback />;
  }

  if (loaderData.kind === "forbidden") {
    return (
      <DashboardShell title="Panel de Ediflow">
        <Alert
          variant="error"
          title="Acceso denegado"
          description="Tu cuenta no tiene permiso para consultar este panel."
        />
      </DashboardShell>
    );
  }

  if (loaderData.kind === "network-error" || loaderData.kind === "http-error") {
    const description =
      loaderData.kind === "network-error"
        ? "No se pudo conectar con el servicio. Revisa la conexión e inténtalo de nuevo."
        : `El servicio respondió con el estado ${loaderData.status}. Inténtalo de nuevo.`;

    return (
      <DashboardShell title="Panel de Ediflow">
        <Alert
          variant="error"
          title="No se pudo cargar el panel"
          description={description}
          actions={
            <Button
              type="button"
              variant="outline"
              loading={navigation.state !== "idle"}
              onClick={() => revalidator.revalidate()}
            >
              Reintentar
            </Button>
          }
        />
      </DashboardShell>
    );
  }

  const { dashboard } = loaderData;
  const visibleCards = cardsByRole[dashboard.role].filter(
    (key) => dashboard.summary[key] !== null,
  );

  return (
    <DashboardShell title={roleTitles[dashboard.role]}>
      {dashboard.role === "admin" && (
        <Link
          to="/admin/users"
          className="inline-flex w-fit rounded-xl border border-border px-4 py-3 text-sm font-semibold hover:bg-accent"
        >
          Administrar usuarios
        </Link>
      )}
      <section
        aria-label="Resumen"
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {visibleCards.map((key) => (
          <Card
            key={key}
            className="border border-border shadow-sm"
            bodyClassName="p-5"
          >
            <p className="text-sm font-medium text-muted-foreground">
              {summaryCards[key]}
            </p>
            <p className="mt-3 text-3xl font-bold tabular-nums">
              {dashboard.summary[key]}
            </p>
          </Card>
        ))}
      </section>

      <Card
        header={<h2 className="text-lg font-semibold">Edificios</h2>}
        className="border border-border shadow-sm"
        headerClassName="px-5 py-4"
        bodyClassName="p-5"
      >
        {dashboard.buildings.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No hay edificios disponibles para tu cuenta.
          </p>
        ) : (
          <ul className="flex flex-wrap gap-2">
            {dashboard.buildings.map((building) => (
              <li key={building.id}>
                {dashboard.role === "admin" ? (
                  <Link
                    to={`/admin/buildings/${building.id}`}
                    className="inline-flex rounded-full border border-border bg-muted px-3 py-1.5 text-sm font-medium text-link hover:bg-accent hover:underline"
                  >
                    {building.name}
                  </Link>
                ) : (
                  <span className="inline-flex rounded-full border border-border bg-muted px-3 py-1.5 text-sm">
                    {building.name}
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card
        header={<h2 className="text-lg font-semibold">Actividad reciente</h2>}
        className="border border-border shadow-sm"
        headerClassName="px-5 py-4"
        bodyClassName="p-0"
      >
        {dashboard.recent_activity.length === 0 ? (
          <p className="p-5 text-sm text-muted-foreground">
            Todavía no hay actividad reciente.
          </p>
        ) : (
          <ul className="divide-y divide-border">
            {dashboard.recent_activity.map((activity) => (
              <li
                key={`${activity.type}-${activity.id}`}
                className="flex flex-col gap-2 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <p className="font-medium">{activity.title}</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {activityLabels[activity.type]} · {activity.status} ·{" "}
                    {activity.building.name}
                    {activity.unit ? ` · Unidad ${activity.unit.name}` : ""}
                  </p>
                </div>
                <time
                  className="shrink-0 text-sm text-muted-foreground"
                  dateTime={activity.occurred_at}
                >
                  {formatDate(activity.occurred_at)}
                </time>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </DashboardShell>
  );
}

function DashboardShell({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto grid max-w-6xl gap-6 p-4 sm:p-6">
      <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
      {children}
    </main>
  );
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("es", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}
