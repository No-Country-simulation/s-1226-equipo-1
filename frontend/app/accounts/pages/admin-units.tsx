import { apiClient } from "~/shared/api/client";
import type { components } from "~/shared/api/schema";
import { authContext, destroySession } from "~/sessions.server";
import type { Route } from "./+types/admin-units";
import { Form, data, redirect, useNavigation } from "react-router";

type Building = components["schemas"]["Building"];
type Unit = components["schemas"]["Unit"];
type PageData = { buildings: Building[]; units: Unit[] } | { error: true };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Unidades | Ediflow" }];
}

export async function loader({ context }: Route.LoaderArgs): Promise<PageData> {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  try {
    const options = { headers: { Authorization: `Bearer ${token}` } };
    const [buildings, units] = await Promise.all([
      apiClient.GET("/api/buildings/", options),
      apiClient.GET("/api/units/", options),
    ]);
    if (buildings.response.status === 401 || units.response.status === 401)
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    if (!buildings.data || !units.data) return { error: true };
    return { buildings: buildings.data, units: units.data };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { error: true };
  }
}

export async function action({ context, request }: Route.ActionArgs) {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  const form = await request.formData();
  const name = String(form.get("name") ?? "").trim();
  const building = Number(form.get("building"));
  if (!name || !Number.isInteger(building) || building < 1)
    return data({ error: "Indica nombre y edificio." }, { status: 400 });
  const result = await apiClient.POST("/api/units/", {
    headers: { Authorization: `Bearer ${token}` },
    body: { name, building },
  });
  if (result.response.status === 401)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  if (!result.response.ok)
    return data(
      { error: "No se pudo crear la unidad. Verifica el alcance y los datos." },
      { status: result.response.status },
    );
  return data({ saved: true });
}

export default function AdminUnits({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const navigation = useNavigation();
  if ("error" in loaderData)
    return (
      <main className="mx-auto max-w-5xl p-5">
        <h1 className="text-2xl font-bold">
          No se pudieron cargar las unidades.
        </h1>
      </main>
    );
  return (
    <main className="mx-auto grid max-w-5xl gap-5 p-4 sm:p-6">
      <h1 className="text-2xl font-bold">Unidades</h1>
      {actionData && "error" in actionData && (
        <p role="alert" className="text-sm text-destructive">
          {actionData.error}
        </p>
      )}
      {actionData && "saved" in actionData && (
        <p role="status" className="text-sm text-green-700">
          Unidad creada.
        </p>
      )}
      <Form
        method="post"
        className="grid gap-3 rounded-xl border border-border bg-card p-5 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
      >
        <label className="grid gap-1 text-sm">
          Nombre de unidad
          <input name="name" required maxLength={20} className={inputClass} />
        </label>
        <label className="grid gap-1 text-sm">
          Edificio
          <select name="building" required className={inputClass}>
            {loaderData.buildings.map((building) => (
              <option key={building.id} value={building.id}>
                {building.name}
              </option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={
            navigation.state === "submitting" || !loaderData.buildings.length
          }
          className="min-h-11 rounded-xl bg-primary px-4 font-semibold text-primary-foreground disabled:opacity-60"
        >
          Crear unidad
        </button>
      </Form>
      {loaderData.units.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          No hay unidades registradas.
        </p>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {loaderData.units.map((unit) => {
            const building = loaderData.buildings.find(
              (item) => item.id === unit.building,
            );
            return (
              <li
                key={unit.id}
                className="rounded-xl border border-border bg-card p-4"
              >
                <p className="font-semibold">Unidad {unit.name}</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  {building?.name ?? "Edificio"}
                </p>
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}

const inputClass =
  "min-h-11 rounded-xl border border-input bg-background px-3 py-2";
