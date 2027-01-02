import { apiClient } from "~/shared/api/client";
import type { components } from "~/shared/api/schema";
import { authContext, destroySession } from "~/sessions.server";
import type { AppRole } from "../components/nav-items";
import type { Route } from "./+types/admin-operations";
import { Form, data, redirect, useNavigation } from "react-router";

type Building = components["schemas"]["Building"];
type Unit = components["schemas"]["Unit"];
type User = components["schemas"]["UserAdmin"];
type Section = "access" | "packages" | "events" | "maintenance";
type Row = Record<string, unknown>;
type PageData =
  | {
      section: Section;
      role: AppRole;
      rows: Row[];
      buildings: Building[];
      units: Unit[];
      users: User[];
    }
  | { error: true };
type ActionData = { message: string; error?: boolean };

const titles: Record<Section, string> = {
  access: "Visitantes y accesos",
  packages: "Paquetes",
  events: "Áreas comunes y mudanzas",
  maintenance: "Mantenimiento e incidencias",
};
const endpoints: Record<Section, string> = {
  access: "/api/access/authorizations/",
  packages: "/api/packages/",
  events: "/api/building-events/",
  maintenance: "/api/maintenance/tickets/",
};

export function meta(): Route.MetaDescriptors {
  return [{ title: "Operaciones | Ediflow" }];
}

export async function loader({
  context,
  request,
}: Route.LoaderArgs): Promise<PageData> {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token)
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  const pathname = new URL(request.url).pathname;
  const section = pathname.split("/").at(-1) as Section;
  if (!(section in endpoints)) return { error: true };
  try {
    const headers = { Authorization: `Bearer ${token}` };
    const [result, dashboardResult] = await Promise.all([
      requestForSection(section, { headers }),
      apiClient.GET("/api/dashboard/", { headers }),
    ]);
    if (result.response.status === 401)
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    if (!result.response.ok || !dashboardResult.data) return { error: true };
    const role = dashboardResult.data.role as AppRole;
    const buildings = dashboardResult.data.buildings as Building[];
    let units: Unit[] = [];
    if (role === "admin" || role === "resident") {
      const unitResult = await apiClient.GET("/api/units/", { headers });
      if (unitResult.response.status === 401)
        throw redirect("/login", {
          headers: { "Set-Cookie": await destroySession(session) },
        });
      if (!unitResult.response.ok || !unitResult.data) return { error: true };
      units = unitResult.data;
    }
    let users: User[] = [];
    if (
      role === "admin" &&
      (section === "maintenance" || section === "packages")
    ) {
      const usersResult = await apiClient.GET("/api/users/", { headers });
      if (usersResult.response.status === 401)
        throw redirect("/login", {
          headers: { "Set-Cookie": await destroySession(session) },
        });
      if (!usersResult.response.ok || !usersResult.data) return { error: true };
      users = usersResult.data;
    }
    let rows = getRows(result.data);
    if (section === "access") {
      const recordsResult = await apiClient.GET("/api/access/records/", {
        headers,
      });
      if (recordsResult.response.status === 401)
        throw redirect("/login", {
          headers: { "Set-Cookie": await destroySession(session) },
        });
      if (!recordsResult.response.ok) return { error: true };
      rows = [
        ...rows.map((row) => ({ ...row, record_kind: "authorization" })),
        ...getRows(recordsResult.data).map((row) => ({
          ...row,
          record_kind: "record",
        })),
      ];
    }
    return {
      section,
      role,
      rows,
      buildings,
      units,
      users,
    };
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
  const section = String(form.get("section")) as Section;
  const intent = String(form.get("intent") ?? "create");
  const headers = { Authorization: `Bearer ${token}` };
  try {
    if (section === "access" && intent === "create") {
      const result = await apiClient.POST("/api/access/authorizations/", {
        headers,
        body: {
          visitor_name: value(form, "visitor_name"),
          visitor_document: value(form, "visitor_document"),
          visitor_phone: value(form, "visitor_phone"),
          purpose: value(form, "purpose"),
          building: Number(form.get("building")),
          unit: optionalNumber(form.get("unit")),
          valid_from: dateValue(form.get("valid_from")),
          valid_until: dateValue(form.get("valid_until")),
        },
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Visita autorizada." });
      return apiError(result.response.status);
    }
    if (section === "access" && intent === "check-in") {
      const result = await apiClient.POST("/api/access/records/check-in/", {
        headers,
        body: { authorization_id: Number(form.get("id")) },
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Ingreso registrado." });
      return apiError(result.response.status);
    }
    if (section === "access" && intent === "check-out") {
      const result = await apiClient.POST(
        "/api/access/records/{id}/check-out/",
        {
          params: { path: { id: Number(form.get("id")) } },
          headers,
        },
      );
      if (result.response.ok)
        return data<ActionData>({ message: "Salida registrada." });
      return apiError(result.response.status);
    }
    if (section === "packages" && intent === "create") {
      const result = await apiClient.POST("/api/packages/", {
        headers,
        body: {
          carrier: value(form, "carrier"),
          tracking_reference: value(form, "tracking_reference"),
          description: value(form, "description"),
          building: Number(form.get("building")),
          unit: Number(form.get("unit")),
          recipient: Number(form.get("recipient")),
        },
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Paquete registrado." });
      return apiError(result.response.status);
    }
    if (section === "packages" && intent === "deliver") {
      const result = await apiClient.POST("/api/packages/{id}/deliver/", {
        params: { path: { id: Number(form.get("id")) } },
        headers,
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Entrega registrada." });
      return apiError(result.response.status);
    }
    if (section === "events" && intent === "create") {
      const dashboard = await apiClient.GET("/api/dashboard/", { headers });
      if (!dashboard.data) return apiError(dashboard.response.status);
      const eventType = value(
        form,
        "event_type",
      ) as components["schemas"]["BuildingEventTypeEnum"];
      const result = await apiClient.POST("/api/building-events/", {
        headers,
        body: {
          event_type: eventType,
          common_area_name:
            eventType === "common_area" ? value(form, "common_area_name") : "",
          building: Number(form.get("building")),
          unit: Number(form.get("unit")),
          starts_at: dateValue(form.get("starts_at")),
          ends_at: dateValue(form.get("ends_at")),
          ...(dashboard.data.role === "resident" ? {} : { status: "scheduled" }),
          notes: value(form, "notes"),
        },
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Evento registrado." });
      return apiError(result.response.status);
    }
    if (section === "events" && intent === "update") {
      const result = await apiClient.PATCH("/api/building-events/{id}/", {
        params: { path: { id: Number(form.get("id")) } },
        headers,
        body: {
          status: value(
            form,
            "status",
          ) as components["schemas"]["PatchedBuildingEventUpdateRequest"]["status"],
        },
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Estado del evento actualizado." });
      return apiError(result.response.status);
    }
    if (section === "maintenance" && intent === "create") {
      const unit = optionalNumber(form.get("unit"));
      const result = await apiClient.POST("/api/maintenance/tickets/", {
        headers,
        body: {
          title: value(form, "title"),
          description: value(form, "description"),
          building: Number(form.get("building")),
          unit,
          location: unit ? "" : value(form, "location"),
        },
      });
      if (result.response.ok)
        return data<ActionData>({ message: "Incidencia registrada." });
      return apiError(result.response.status);
    }
    if (section === "maintenance" && intent === "update") {
      const result = await apiClient.POST(
        "/api/maintenance/tickets/{id}/updates/",
        {
          params: { path: { id: Number(form.get("id")) } },
          headers,
          body: {
            comment: value(form, "comment"),
            visibility: "internal",
          },
        },
      );
      if (result.response.ok)
        return data<ActionData>({ message: "Actualización agregada al historial." });
      return apiError(result.response.status);
    }
    if (section === "maintenance" && intent === "close") {
      const result = await apiClient.POST(
        "/api/maintenance/tickets/{id}/close/",
        {
          params: { path: { id: Number(form.get("id")) } },
          headers,
          body: { solution: value(form, "solution") },
        },
      );
      if (result.response.ok)
        return data<ActionData>({ message: "Incidencia cerrada." });
      return apiError(result.response.status);
    }
    if (section === "maintenance" && intent === "assign") {
      const assignedTo = optionalNumber(form.get("assigned_to"));
      const assigneeName = value(form, "assignee_name");
      if (Boolean(assignedTo) === Boolean(assigneeName)) {
        return data<ActionData>(
          {
            message:
              "Selecciona personal interno o escribe el nombre del proveedor.",
            error: true,
          },
          { status: 400 },
        );
      }
      const result = await apiClient.POST(
        "/api/maintenance/tickets/{id}/assign/",
        {
          params: { path: { id: Number(form.get("id")) } },
          headers,
          body: assignedTo
            ? { assigned_to: assignedTo }
            : { assignee_name: assigneeName },
        },
      );
      if (result.response.ok)
        return data<ActionData>({ message: "Asignación guardada." });
      return apiError(result.response.status);
    }
    return data<ActionData>(
      { message: "Operación no válida.", error: true },
      { status: 400 },
    );
  } catch {
    return data<ActionData>(
      { message: "No se pudo conectar con el backend.", error: true },
      { status: 503 },
    );
  }
}

export default function AdminOperations({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const navigation = useNavigation();
  if ("error" in loaderData)
    return (
      <main className="mx-auto max-w-6xl p-5">
        <h1 className="text-2xl font-bold">No se pudieron cargar los datos.</h1>
        <p className="mt-2">
          Comprueba el acceso al backend y vuelve a intentar.
        </p>
      </main>
    );
  const { section, rows, buildings, units, users } = loaderData;
  const { role } = loaderData;
  const residents = users.filter((user) => user.role === "resident");
  const canCreate =
    role === "admin" ||
    (section === "access" && role === "security") ||
    (section === "events" && role === "resident") ||
    (section === "maintenance" &&
      (role === "security" || role === "resident"));
  return (
    <main className="mx-auto grid max-w-6xl gap-5 p-4 sm:p-6">
      <h1 className="text-2xl font-bold">{titles[section]}</h1>
      {actionData && (
        <p
          role={actionData.error ? "alert" : "status"}
          className={
            actionData.error
              ? "text-sm text-destructive"
              : "text-sm text-green-700"
          }
        >
          {actionData.message}
        </p>
      )}
      {canCreate && <section className="rounded-xl border border-border bg-card p-5">
        <h2 className="text-lg font-semibold">Registrar</h2>
        <Form method="post" className="mt-4 grid gap-3 sm:grid-cols-2">
          <input type="hidden" name="section" value={section} />
          <input type="hidden" name="intent" value="create" />
          {section === "access" && (
            <>
              <Field
                name="visitor_name"
                label="Nombre del visitante"
                required
              />
              <Field name="visitor_document" label="Documento" />
              <Field name="visitor_phone" label="Teléfono" />
              <Field name="purpose" label="Motivo" />
              <SelectField
                name="building"
                label="Edificio"
                items={buildings.map((item) => [item.id, item.name])}
              />
              <SelectField
                name="unit"
                label="Unidad (opcional)"
                items={units.map((item) => [item.id, item.name])}
                optional
              />
              <Field
                name="valid_from"
                label="Válida desde"
                type="datetime-local"
              />
              <Field
                name="valid_until"
                label="Válida hasta"
                type="datetime-local"
                required
              />
            </>
          )}
          {section === "packages" && (
            <>
              <Field name="carrier" label="Paquetería" required />
              <Field name="tracking_reference" label="Número de seguimiento" />
              <Field name="description" label="Descripción" />
              <SelectField
                name="building"
                label="Edificio"
                items={buildings.map((item) => [item.id, item.name])}
              />
              <SelectField
                name="unit"
                label="Unidad"
                items={units.map((item) => [item.id, item.name])}
              />
              <SelectField
                name="recipient"
                label="Residente destinatario"
                items={residents.map((item) => [
                  item.id,
                  `${item.username} · ${item.email}`,
                ])}
              />
            </>
          )}
          {section === "events" && (
            <>
              {role === "resident" ? (
                <input type="hidden" name="event_type" value="common_area" />
              ) : (
                <SelectField
                  name="event_type"
                  label="Tipo"
                  items={[
                    ["common_area", "Área común"],
                    ["move", "Mudanza"],
                  ]}
                />
              )}
              <Field name="common_area_name" label="Nombre del área común" />
              <SelectField
                name="building"
                label="Edificio"
                items={buildings.map((item) => [item.id, item.name])}
              />
              <SelectField
                name="unit"
                label="Unidad"
                items={units.map((item) => [item.id, item.name])}
              />
              <Field
                name="starts_at"
                label="Inicio"
                type="datetime-local"
                required
              />
              <Field
                name="ends_at"
                label="Fin"
                type="datetime-local"
                required
              />
              <Field name="notes" label="Notas" />
            </>
          )}
          {section === "maintenance" && (
            <>
              <Field name="title" label="Título" required />
              <Field name="description" label="Descripción" required />
              <SelectField
                name="building"
                label="Edificio"
                items={buildings.map((item) => [item.id, item.name])}
              />
              <SelectField
                name="unit"
                label="Unidad (opcional)"
                items={units.map((item) => [item.id, item.name])}
                optional
              />
              <Field
                name="location"
                label="Ubicación si no corresponde a una unidad"
              />
            </>
          )}
          <button
            type="submit"
            disabled={navigation.state === "submitting"}
            className="min-h-11 rounded-xl bg-primary px-4 font-semibold text-primary-foreground disabled:opacity-60"
          >
            Guardar
          </button>
        </Form>
      </section>}
      <section className="grid gap-3">
        <h2 className="text-lg font-semibold">Registros ({rows.length})</h2>
        {rows.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No hay registros para mostrar.
          </p>
        ) : (
          rows.map((row) => (
            <article
              key={`${String(row.record_kind ?? section)}-${String(row.id)}`}
              className="grid gap-3 rounded-xl border border-border bg-card p-4"
            >
              <dl className="grid gap-2 sm:grid-cols-2">
                {Object.entries(row)
                  .filter(([key]) => !["history", "photo"].includes(key))
                  .map(([key, value]) => (
                    <div key={key}>
                      <dt className="text-xs text-muted-foreground">
                        {key.replaceAll("_", " ")}
                      </dt>
                      <dd className="break-words text-sm">
                        {formatValue(value)}
                      </dd>
                    </div>
                  ))}
              </dl>
              {section === "packages" && role !== "resident" && role !== "maintenance" && row.status === "pending" && (
                <ActionButton
                  intent="deliver"
                  section={section}
                  id={Number(row.id)}
                  label="Registrar entrega"
                />
              )}
              {section === "access" && role !== "resident" && role !== "maintenance" &&
                row.record_kind === "authorization" &&
                row.used === false && (
                  <ActionButton
                    intent="check-in"
                    section={section}
                    id={Number(row.id)}
                    label="Registrar ingreso"
                  />
                )}
              {section === "access" && role !== "resident" && role !== "maintenance" &&
                row.record_kind === "record" &&
                row.status === "checked_in" && (
                  <ActionButton
                    intent="check-out"
                    section={section}
                    id={Number(row.id)}
                    label="Registrar salida"
                  />
                )}
              {section === "events" && (role === "admin" || role === "security") &&
                (row.status === "requested" || row.status === "scheduled") && (
                  <Form method="post" className="flex flex-wrap gap-2">
                    <input type="hidden" name="section" value={section} />
                    <input type="hidden" name="intent" value="update" />
                    <input type="hidden" name="id" value={String(row.id)} />
                    <select name="status" className={inputClass}>
                      {row.status === "requested" ? (
                        <>
                          <option value="scheduled">Programada</option>
                          <option value="cancelled">Cancelada</option>
                        </>
                      ) : (
                        <>
                          <option value="completed">Completada</option>
                          <option value="cancelled">Cancelada</option>
                        </>
                      )}
                    </select>
                    <button className={smallButton}>Actualizar evento</button>
                  </Form>
                )}
              {section === "maintenance" && role === "maintenance" && row.status !== "closed" && (
                <Form method="post" className="flex flex-wrap gap-2">
                  <input type="hidden" name="section" value={section} />
                  <input type="hidden" name="intent" value="update" />
                  <input type="hidden" name="id" value={String(row.id)} />
                  <input name="comment" required placeholder="Nota de trabajo" className={inputClass} />
                  <button className={smallButton}>Agregar actualización</button>
                </Form>
              )}
              {section === "maintenance" && role === "admin" && row.status !== "closed" && (
                <div className="grid gap-3">
                  <Form method="post" className="flex flex-wrap gap-2">
                    <input type="hidden" name="section" value={section} />
                    <input type="hidden" name="intent" value="assign" />
                    <input type="hidden" name="id" value={String(row.id)} />
                    <select
                      name="assigned_to"
                      className={inputClass}
                      defaultValue=""
                    >
                      <option value="">Asignar a personal interno</option>
                      {users
                        .filter((user) => user.role === "maintenance")
                        .map((user) => (
                          <option key={user.id} value={user.id}>
                            {user.username} · {user.email}
                          </option>
                        ))}
                    </select>
                    <input
                      name="assignee_name"
                      placeholder="o proveedor externo (nombre)"
                      className={inputClass}
                    />
                    <button className={smallButton}>Guardar asignación</button>
                  </Form>
                  <Form method="post" className="flex flex-wrap gap-2">
                    <input type="hidden" name="section" value={section} />
                    <input type="hidden" name="intent" value="close" />
                    <input type="hidden" name="id" value={String(row.id)} />
                    <input
                      name="solution"
                      required
                      placeholder="Solución aplicada"
                      className={inputClass}
                    />
                    <button className={smallButton}>Cerrar incidencia</button>
                  </Form>
                </div>
              )}
            </article>
          ))
        )}
      </section>
    </main>
  );
}

function getRows(data: unknown): Row[] {
  if (Array.isArray(data)) return data.filter(isRow);
  if (isRow(data) && Array.isArray(data.results))
    return data.results.filter(isRow);
  return [];
}
function isRow(value: unknown): value is Row {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function value(form: FormData, name: string) {
  return String(form.get(name) ?? "").trim();
}
function optionalNumber(value: FormDataEntryValue | null) {
  const text = String(value ?? "");
  return text ? Number(text) : null;
}
function dateValue(value: FormDataEntryValue | null) {
  const text = String(value ?? "");
  return text ? new Date(text).toISOString() : new Date().toISOString();
}
function formatValue(value: unknown) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
function apiError(status: number) {
  return data<ActionData>(
    {
      message: `La API rechazó la operación (HTTP ${status}). Revisa los permisos y las asignaciones.`,
      error: true,
    },
    { status },
  );
}
function ActionButton({
  section,
  id,
  intent,
  label,
}: {
  section: Section;
  id: number;
  intent: string;
  label: string;
}) {
  return (
    <Form method="post">
      <input type="hidden" name="section" value={section} />
      <input type="hidden" name="intent" value={intent} />
      <input type="hidden" name="id" value={id} />
      <button className={smallButton}>{label}</button>
    </Form>
  );
}
function Field({
  name,
  label,
  required = false,
  type = "text",
}: {
  name: string;
  label: string;
  required?: boolean;
  type?: string;
}) {
  return (
    <label className="grid gap-1 text-sm">
      {label}
      <input
        name={name}
        type={type}
        required={required}
        className={inputClass}
      />
    </label>
  );
}
function SelectField({
  name,
  label,
  items,
  optional = false,
}: {
  name: string;
  label: string;
  items: [number | string, string][];
  optional?: boolean;
}) {
  return (
    <label className="grid gap-1 text-sm">
      {label}
      <select name={name} required={!optional} className={inputClass}>
        {optional && <option value="">Sin asignar</option>}
        {items.map(([id, value]) => (
          <option key={id} value={id}>
            {value}
          </option>
        ))}
      </select>
    </label>
  );
}
const inputClass =
  "min-h-11 rounded-xl border border-input bg-background px-3 py-2 text-sm";
const smallButton =
  "min-h-10 rounded-xl border border-border px-3 text-sm font-semibold hover:bg-accent";

async function requestForSection(
  section: Section,
  options: { headers: { Authorization: string } },
) {
  switch (section) {
    case "access":
      return apiClient.GET("/api/access/authorizations/", options);
    case "packages":
      return apiClient.GET("/api/packages/", options);
    case "events":
      return apiClient.GET("/api/building-events/", options);
    case "maintenance":
      return apiClient.GET("/api/maintenance/tickets/", options);
  }
}
