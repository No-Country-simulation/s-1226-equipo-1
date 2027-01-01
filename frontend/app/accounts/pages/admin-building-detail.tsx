import { apiClient } from "~/shared/api/client";
import type { components } from "~/shared/api/schema";
import { authContext, destroySession } from "~/sessions.server";
import type { Route } from "./+types/admin-building-detail";
import { Form, data, Link, redirect, useNavigation } from "react-router";

type Building = components["schemas"]["Building"];
type Unit = components["schemas"]["Unit"];
type PageData =
  { building: Building; units: Unit[] } | { error: true } | { forbidden: true };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Detalle del edificio | Ediflow" }];
}

export async function loader({
  context,
  params,
}: Route.LoaderArgs): Promise<PageData> {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  const id = Number(params.buildingId);
  if (!token)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  if (!Number.isInteger(id) || id < 1) return { error: true };
  try {
    const options = { headers: { Authorization: `Bearer ${token}` } };
    const [building, units] = await Promise.all([
      apiClient.GET("/api/buildings/{id}/", {
        ...options,
        params: { path: { id } },
      }),
      apiClient.GET("/api/units/", options),
    ]);
    if (building.response.status === 401)
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    if (building.response.status === 403 || units.response.status === 403)
      return { forbidden: true };
    if (!building.data || !units.data) return { error: true };
    return {
      building: building.data,
      units: units.data.filter((unit) => unit.building === id),
    };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { error: true };
  }
}

export async function action({ context, params, request }: Route.ActionArgs) {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  const id = Number(params.buildingId);
  if (!token)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  const form = await request.formData();
  const name = String(form.get("name") ?? "").trim();
  const address = String(form.get("address") ?? "").trim();
  const floors = Number(form.get("floors"));
  if (!name || !address || !Number.isInteger(floors) || floors < 0) {
    return data(
      { error: "Completa todos los campos del edificio." },
      { status: 400 },
    );
  }
  const result = await apiClient.PATCH("/api/buildings/{id}/", {
    params: { path: { id } },
    headers: { Authorization: `Bearer ${token}` },
    body: { name, address, floors },
  });
  if (result.response.status === 401)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  if (!result.response.ok)
    return data(
      { error: "No se pudieron guardar los cambios del edificio." },
      { status: result.response.status },
    );
  return data({ saved: true });
}

export default function AdminBuildingDetail({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const navigation = useNavigation();
  if ("forbidden" in loaderData)
    return (
      <main className="mx-auto max-w-4xl p-5">
        <h1 className="text-2xl font-bold">Acceso denegado</h1>
      </main>
    );
  if ("error" in loaderData)
    return (
      <main className="mx-auto max-w-4xl p-5">
        <h1 className="text-2xl font-bold">No se pudo abrir el edificio</h1>
        <p className="mt-3">Comprueba que siga asignado a tu cuenta.</p>
      </main>
    );
  const { building, units } = loaderData;
  return (
    <main className="mx-auto grid max-w-5xl gap-6 p-4 sm:p-6">
      <Link to="/admin/buildings" className="text-sm font-semibold text-link">
        ← Edificios
      </Link>
      <h1 className="text-2xl font-bold">{building.name}</h1>
      {actionData && "error" in actionData && (
        <p role="alert" className="text-sm text-destructive">
          {actionData.error}
        </p>
      )}
      {actionData && "saved" in actionData && (
        <p role="status" className="text-sm text-green-700">
          Cambios guardados.
        </p>
      )}
      <section className="rounded-xl border border-border bg-card p-5">
        <h2 className="text-lg font-semibold">Información general</h2>
        <Form method="post" className="mt-4 grid gap-4 sm:grid-cols-2">
          <label className="grid gap-1 text-sm">
            Nombre
            <input
              name="name"
              defaultValue={building.name}
              required
              maxLength={120}
              className={inputClass}
            />
          </label>
          <label className="grid gap-1 text-sm">
            Dirección
            <input
              name="address"
              defaultValue={building.address}
              required
              maxLength={200}
              className={inputClass}
            />
          </label>
          <label className="grid gap-1 text-sm">
            Pisos
            <input
              name="floors"
              type="number"
              min="0"
              max="32767"
              defaultValue={building.floors}
              required
              className={inputClass}
            />
          </label>
          <button
            type="submit"
            disabled={navigation.state === "submitting"}
            className="min-h-11 rounded-xl bg-primary px-4 font-semibold text-primary-foreground disabled:opacity-60"
          >
            Guardar edificio
          </button>
        </Form>
      </section>
      <section className="rounded-xl border border-border bg-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">Unidades ({units.length})</h2>
          <Link className="text-sm font-semibold text-link" to="/admin/units">
            Administrar unidades
          </Link>
        </div>
        {units.length ? (
          <ul className="mt-4 flex flex-wrap gap-2">
            {units.map((unit) => (
              <li
                key={unit.id}
                className="rounded-full border border-border px-3 py-1.5 text-sm"
              >
                {unit.name}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-4 text-sm text-muted-foreground">
            Todavía no hay unidades en este edificio.
          </p>
        )}
      </section>
      <Link
        className="w-fit rounded-xl border border-border px-4 py-3 text-sm font-semibold hover:bg-accent"
        to={`/admin/users?building=${building.id}`}
      >
        Administrar usuarios vinculados
      </Link>
    </main>
  );
}

const inputClass =
  "min-h-11 rounded-xl border border-input bg-background px-3 py-2";
