import { data, Form, redirect, useNavigation } from "react-router";
import { authContext, destroySession } from "~/sessions.server";
import type { Route } from "./+types/admin-access-requests";
import { Button } from "~/shared/components/button";
import { Card } from "~/shared/components/Card";

type AccessRequest = {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  building_name: string;
  unit_label: string;
  requested_role: string;
  message: string;
  status: "pending" | "approved" | "rejected";
  created_at: string;
};
type Building = { id: number; name: string };
type Unit = { id: number; name: string; building: number };

const apiBase = process.env.API_URL || "http://localhost:8000";

export function meta(): Route.MetaDescriptors {
  return [{ title: "Solicitudes de acceso | Ediflow" }];
}

export async function loader({ context, request }: Route.LoaderArgs) {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token) {
    throw redirect("/login", { headers: { "Set-Cookie": await destroySession(session) } });
  }
  try {
    const [response, buildingsResponse, unitsResponse] = await Promise.all([
      fetch(`${apiBase}/api/admin/access-requests/`, { headers: { Authorization: `Bearer ${token}` }, signal: request.signal }),
      fetch(`${apiBase}/api/buildings/`, { headers: { Authorization: `Bearer ${token}` }, signal: request.signal }),
      fetch(`${apiBase}/api/units/`, { headers: { Authorization: `Bearer ${token}` }, signal: request.signal }),
    ]);
    if (response.status === 401) throw redirect("/login", { headers: { "Set-Cookie": await destroySession(session) } });
    if (response.status === 403) return { kind: "forbidden" as const };
    if (!response.ok || !buildingsResponse.ok || !unitsResponse.ok) return { kind: "error" as const };
    const [requests, buildings, units] = await Promise.all([response.json(), buildingsResponse.json(), unitsResponse.json()]);
    return { kind: "success" as const, requests: requests as AccessRequest[], buildings: buildings as Building[], units: units as Unit[] };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { kind: "error" as const };
  }
}

export async function action({ context, request }: Route.ActionArgs) {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token) throw redirect("/login", { headers: { "Set-Cookie": await destroySession(session) } });
  const form = await request.formData();
  const id = String(form.get("id") || "");
  const decision = String(form.get("status") || "");
  if (!/^\d+$/.test(id) || !["approved", "rejected"].includes(decision)) {
    return data({ error: "La decisión no es válida." }, { status: 400 });
  }
  const body: Record<string, string | number> = { status: decision };
  if (decision === "approved") {
    const building = Number(form.get("building"));
    if (!Number.isInteger(building) || building < 1) return data({ error: "Selecciona el edificio asignado antes de aprobar." }, { status: 400 });
    body.building = building;
    const unitValue = String(form.get("unit") || "");
    if (unitValue) body.unit = Number(unitValue);
  }
  try {
    const response = await fetch(`${apiBase}/api/admin/access-requests/${id}/review/`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const result = await response.json();
    if (response.ok && typeof result.activation_url === "string") {
      return { success: result.detail || "La solicitud se procesó correctamente.", activationUrl: result.activation_url };
    }
    if (!response.ok) return data({ error: result.detail || "No se pudo procesar la solicitud." }, { status: response.status });
    return { success: "La solicitud se procesó correctamente." };
  } catch {
    return data({ error: "No se pudo conectar con el servidor." }, { status: 503 });
  }
}

export default function AdminAccessRequests({ loaderData, actionData }: Route.ComponentProps) {
  const navigation = useNavigation();
  if (loaderData.kind === "forbidden") return <main className="p-6">No tienes permiso para revisar solicitudes.</main>;
  if (loaderData.kind === "error") return <main className="p-6">No se pudieron cargar las solicitudes. Intenta nuevamente.</main>;

  return (
    <main className="mx-auto grid max-w-5xl gap-5 p-4 sm:p-6">
      <header>
        <h1 className="text-2xl font-bold text-foreground">Solicitudes de acceso</h1>
        <p className="mt-1 text-muted-foreground">Revisa las solicitudes de los edificios que tienes asignados.</p>
      </header>
      {actionData && "error" in actionData && <p role="alert" className="text-sm text-destructive">{actionData.error}</p>}
      {actionData && "success" in actionData && <p role="status" className="text-sm text-foreground">{actionData.success}</p>}
      {actionData && "activationUrl" in actionData && typeof actionData.activationUrl === "string" && (
        <Card className="grid gap-3">
          <label className="grid gap-1 text-sm font-medium">
            Enlace de activación
            <input readOnly value={actionData.activationUrl} className="min-h-10 rounded-lg border border-border bg-background px-3" />
          </label>
          <Button type="button" variant="outline" className="justify-self-start" onClick={() => navigator.clipboard.writeText(actionData.activationUrl as string)}>
            Copiar enlace
          </Button>
        </Card>
      )}
      {loaderData.requests.length === 0 ? (
        <Card><p className="text-muted-foreground">No hay solicitudes para tus edificios.</p></Card>
      ) : loaderData.requests.map((request) => (
        <Card key={request.id}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-semibold text-foreground">{request.full_name}</h2>
              <p className="text-sm text-muted-foreground">{request.email}{request.phone ? ` · ${request.phone}` : ""}</p>
              <p className="mt-2 text-sm text-foreground">{request.building_name}{request.unit_label ? ` · Unidad ${request.unit_label}` : ""} · {request.requested_role === "owner" ? "Propietario" : "Residente"}</p>
              {request.message && <p className="mt-2 text-sm text-muted-foreground">{request.message}</p>}
            </div>
            <span className="rounded-full bg-muted px-3 py-1 text-xs text-foreground">{request.status}</span>
          </div>
          {request.status === "pending" && (
            <Form method="post" className="mt-5 flex flex-wrap items-end gap-3">
              <input type="hidden" name="id" value={request.id} />
              <label className="grid gap-1 text-sm text-foreground">
                Edificio validado
                <select name="building" required defaultValue={loaderData.buildings.find((building) => building.name.toLowerCase() === request.building_name.toLowerCase())?.id ?? ""} className="min-h-10 rounded-lg border border-border bg-background px-3">
                  <option value="">Selecciona edificio</option>
                  {loaderData.buildings.map((building) => <option key={building.id} value={building.id}>{building.name}</option>)}
                </select>
              </label>
              <label className="grid gap-1 text-sm text-foreground">
                Unidad validada
                <select name="unit" defaultValue="" className="min-h-10 rounded-lg border border-border bg-background px-3">
                  <option value="">{request.unit_label ? "Selecciona la unidad solicitada" : "Sin unidad"}</option>
                  {loaderData.units.map((unit) => <option key={unit.id} value={unit.id}>{unit.name} · {loaderData.buildings.find((building) => building.id === unit.building)?.name}</option>)}
                </select>
              </label>
              <Button name="status" value="approved" type="submit" disabled={navigation.state === "submitting"}>Aprobar e invitar</Button>
              <Button name="status" value="rejected" type="submit" disabled={navigation.state === "submitting"}>Rechazar</Button>
            </Form>
          )}
        </Card>
      ))}
    </main>
  );
}
