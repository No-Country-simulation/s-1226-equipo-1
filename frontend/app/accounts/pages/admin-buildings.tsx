import { apiClient } from "~/shared/api/client";
import type { components } from "~/shared/api/schema";
import { authContext, destroySession } from "~/sessions.server";
import type { Route } from "./+types/admin-buildings";
import { Link, redirect } from "react-router";

type Building = components["schemas"]["Building"];
type PageData = { buildings: Building[] } | { error: true };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Edificios | Ediflow" }];
}

export async function loader({ context }: Route.LoaderArgs): Promise<PageData> {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  try {
    const result = await apiClient.GET("/api/buildings/", {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (result.response.status === 401)
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    if (!result.data) return { error: true };
    return { buildings: result.data };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { error: true };
  }
}

export default function AdminBuildings({ loaderData }: Route.ComponentProps) {
  if ("error" in loaderData) {
    return (
      <main className="mx-auto max-w-5xl p-5">
        <h1 className="text-2xl font-bold">Edificios</h1>
        <p className="mt-4">No se pudieron cargar los edificios asignados.</p>
      </main>
    );
  }
  return (
    <main className="mx-auto grid max-w-5xl gap-5 p-4 sm:p-6">
      <h1 className="text-2xl font-bold">Edificios</h1>
      {loaderData.buildings.length === 0 ? (
        <p>No hay edificios asignados a esta cuenta.</p>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {loaderData.buildings.map((building) => (
            <li
              key={building.id}
              className="rounded-xl border border-border bg-card p-4"
            >
              <Link
                to={`/admin/buildings/${building.id}`}
                className="text-lg font-semibold text-link hover:underline"
              >
                {building.name}
              </Link>
              <p className="mt-1 text-sm text-muted-foreground">
                {building.address} · {building.floors} pisos
              </p>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
