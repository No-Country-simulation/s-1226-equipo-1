import { useState } from "react";
import { Alert } from "~/shared/components/Alert";
import { Button } from "~/shared/components/button";
import { Card } from "~/shared/components/Card";
import { apiClient } from "~/shared/api/client";
import type { components } from "~/shared/api/schema";
import { authContext, destroySession } from "~/sessions.server";
import type { AuthSession } from "~/sessions.server";
import type { Route } from "./+types/admin-users";
import {
  Form,
  data,
  redirect,
  useNavigation,
  useRevalidator,
} from "react-router";

type User = components["schemas"]["UserAdmin"];
type Building = components["schemas"]["Building"];
type Unit = components["schemas"]["Unit"];
type Role = components["schemas"]["UserRoleEnum"];
type UnitAssignment = components["schemas"]["UnitResidentAssignment"];
type Invitation = components["schemas"]["InvitationAdmin"];
type InvitationLink = components["schemas"]["InvitationLinkResponse"];
type RelationshipType = components["schemas"]["RelationshipTypeEnum"];
type PageData =
  | {
      kind: "success";
      users: User[];
      buildings: Building[];
      units: Unit[];
      invitations: Invitation[];
    }
  | { kind: "forbidden" }
  | { kind: "error" };

const inviteRoles = ["resident", "security", "maintenance"] as const;
const allRoles = ["admin", ...inviteRoles] as const satisfies readonly Role[];
const roleLabels: Record<Role, string> = {
  admin: "Administración",
  resident: "Residente",
  security: "Recepción / seguridad",
  maintenance: "Mantenimiento",
};

export function meta(): Route.MetaDescriptors {
  return [{ title: "Usuarios | Ediflow" }];
}

export async function loader({
  context,
  request,
}: Route.LoaderArgs): Promise<PageData> {
  const session = context.get(authContext);
  const accessToken = session.get("accessToken");
  if (!accessToken) {
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  }

  try {
    const options = {
      headers: { Authorization: `Bearer ${accessToken}` },
    };
    const [usersResult, buildingsResult, unitsResult, invitationsResult] = await Promise.all([
      apiClient.GET("/api/users/", options),
      apiClient.GET("/api/buildings/", options),
      apiClient.GET("/api/units/", options),
      apiClient.GET("/api/invitations/", options),
    ]);

    if (
      usersResult.response.status === 401 ||
      buildingsResult.response.status === 401 ||
      unitsResult.response.status === 401
      || invitationsResult.response.status === 401
    ) {
      throw redirect("/login", {
        headers: { "Set-Cookie": await destroySession(session) },
      });
    }
    if (
      usersResult.response.status === 403 ||
      buildingsResult.response.status === 403 ||
      unitsResult.response.status === 403
      || invitationsResult.response.status === 403
    ) {
      return { kind: "forbidden" };
    }
    if (!usersResult.data || !buildingsResult.data || !unitsResult.data || !invitationsResult.data) {
      return { kind: "error" };
    }

    const buildingFilter = Number(
      new URL(request.url).searchParams.get("building"),
    );
    const unitIdsForBuilding = new Set(
      unitsResult.data
        .filter((unit) => unit.building === buildingFilter)
        .map((unit) => unit.id),
    );
    return {
      kind: "success",
      users:
        Number.isInteger(buildingFilter) && buildingFilter > 0
          ? usersResult.data.filter(
              (user) =>
                user.buildings?.includes(buildingFilter) ||
                user.units?.some((unitId) => unitIdsForBuilding.has(unitId)),
            )
          : usersResult.data,
      buildings: buildingsResult.data,
      units: unitsResult.data,
      invitations: invitationsResult.data,
    };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { kind: "error" };
  }
}

export async function action({ request, context }: Route.ActionArgs) {
  const session = context.get(authContext);
  const accessToken = session.get("accessToken");
  if (!accessToken) {
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  }

  const form = await request.formData();
  const intent = form.get("intent");
  const headers = { Authorization: `Bearer ${accessToken}` };

  try {
    if (intent === "invite") {
      const email = String(form.get("email") ?? "").trim();
      const role = String(form.get("role") ?? "");
      if (
        !email ||
        !inviteRoles.includes(role as (typeof inviteRoles)[number])
      ) {
        return data(
          { kind: "error", message: "Completa un correo y un rol válidos." },
          { status: 400 },
        );
      }

      const result = await apiClient.POST("/api/invitations/", {
        headers,
        body: {
          email,
          role: role as (typeof inviteRoles)[number],
          buildings: readIds(form, "buildings"),
          units: readIds(form, "units"),
        },
      });
      if (result.response.status === 401) return logout(session);
      if (!result.response.ok) {
        return data(
          {
            kind: "error",
            message: explainApiError(
              result.error,
              "No se pudo crear la invitación. Revisa el rol y las asignaciones del edificio.",
            ),
          },
          { status: result.response.status },
        );
      }
      if (result.data) {
        return data({ kind: "success", message: result.data.detail, invitationLink: result.data });
      }
      return data({ kind: "error", message: "La API no devolviÃ³ el enlace de activaciÃ³n." }, { status: 502 });
      return data({
        kind: "success",
        message:
          "La invitación fue procesada. La entrega del correo depende de la configuración SMTP del backend.",
      });
    }

    if (intent === "resend-invitation") {
      const id = Number(form.get("invitationId"));
      if (!Number.isInteger(id) || id < 1) {
        return data({ kind: "error", message: "La invitaciÃ³n no es vÃ¡lida." }, { status: 400 });
      }
      const result = await apiClient.POST("/api/invitations/{id}/resend/", {
        params: { path: { id } }, headers,
      });
      if (result.response.status === 401) return logout(session);
      if (!result.response.ok) return data({ kind: "error", message: explainApiError(result.error, "No se pudo renovar la invitaciÃ³n.") }, { status: result.response.status });
      if (!result.data) return data({ kind: "error", message: "La API no devolviÃ³ el enlace de activaciÃ³n." }, { status: 502 });
      return data({ kind: "success", message: result.data.detail, invitationLink: result.data });
    }

    if (intent === "revoke-invitation") {
      const id = Number(form.get("invitationId"));
      if (!Number.isInteger(id) || id < 1) {
        return data({ kind: "error", message: "La invitaciÃ³n no es vÃ¡lida." }, { status: 400 });
      }
      const result = await apiClient.DELETE("/api/invitations/{id}/", {
        params: { path: { id } }, headers,
      });
      if (result.response.status === 401) return logout(session);
      if (!result.response.ok) return data({ kind: "error", message: explainApiError(result.error, "No se pudo revocar la invitaciÃ³n.") }, { status: result.response.status });
      return data({ kind: "success", message: "La invitaciÃ³n fue revocada." });
    }

    if (intent === "update-user") {
      const id = Number(form.get("userId"));
      const role = String(form.get("role") ?? "");
      if (!Number.isInteger(id) || id < 1 || !allRoles.includes(role as Role)) {
        return data(
          { kind: "error", message: "Los datos del usuario no son válidos." },
          { status: 400 },
        );
      }
      const unit_relationships = readUnitRelationships(form);
      if (!unit_relationships) {
        return data(
          {
            kind: "error",
            message: "Las asignaciones de unidades no son válidas.",
          },
          { status: 400 },
        );
      }

      const result = await apiClient.PATCH("/api/users/{id}/", {
        params: { path: { id } },
        headers,
        body: {
          role: role as Role,
          buildings: readIds(form, "buildings"),
          unit_relationships,
        },
      });
      if (result.response.status === 401) return logout(session);
      if (!result.response.ok) {
        return data(
          {
            kind: "error",
            message: explainApiError(
              result.error,
              "No se pudieron guardar los cambios.",
            ),
          },
          { status: result.response.status },
        );
      }
      return data({ kind: "success", message: "Usuario actualizado." });
    }

    return data(
      { kind: "error", message: "La acción solicitada no es válida." },
      { status: 400 },
    );
  } catch {
    return data(
      {
        kind: "error",
        message: "No se pudo conectar con el backend. Intenta nuevamente.",
      },
      { status: 503 },
    );
  }
}

export default function AdminUsers({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const navigation = useNavigation();
  const revalidator = useRevalidator();
  const [inviteBuildings, setInviteBuildings] = useState<number[]>([]);
  const [inviteRole, setInviteRole] = useState<(typeof inviteRoles)[number]>("resident");
  const [copiedInvitationId, setCopiedInvitationId] = useState<number | null>(null);
  const invitationLink = actionData ? readInvitationLink(actionData) : undefined;

  if (loaderData.kind === "forbidden") {
    return (
      <main className="mx-auto max-w-5xl p-5">
        <Alert
          variant="error"
          title="Acceso denegado"
          description="Solo una cuenta con permiso de administración puede gestionar usuarios."
        />
      </main>
    );
  }

  if (loaderData.kind === "error") {
    return (
      <main className="mx-auto grid max-w-5xl gap-5 p-5">
        <h1 className="text-2xl font-bold">Administrar usuarios</h1>
        <Alert
          variant="error"
          title="No se pudieron cargar los datos"
          description="Comprueba la conexión y vuelve a intentarlo."
          actions={
            <Button
              variant="outline"
              loading={revalidator.state === "loading"}
              onClick={() => revalidator.revalidate()}
            >
              Reintentar
            </Button>
          }
        />
      </main>
    );
  }

  const { users, buildings, units, invitations } = loaderData;
  const busy = navigation.state === "submitting";
  const unitLabels = new Map(
    units.map((unit) => [unit.id, unitLabel(unit, buildings)]),
  );

  return (
    <main className="mx-auto grid max-w-6xl gap-6 p-4 sm:p-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
          Administrar usuarios
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          La lista y las asignaciones se limitan a los edificios habilitados
          para tu cuenta.
        </p>
      </header>

      {actionData && (
        <Alert
          variant={actionData.kind === "error" ? "error" : "success"}
          title={
            actionData.kind === "error" ? "No se completó la acción" : "Listo"
          }
          description={actionData.message}
        />
      )}

      <Card
        header={
          <h2 className="text-lg font-semibold">Invitar a una persona</h2>
        }
        className="border border-border shadow-sm"
        headerClassName="px-5 py-4"
        bodyClassName="p-5"
      >
        {buildings.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Tu cuenta no tiene edificios asignados. Un administrador debe
            asignarte un edificio antes de invitar personas.
          </p>
        ) : (
          <Form method="post" className="grid gap-5">
            <input type="hidden" name="intent" value="invite" />
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-1.5 text-sm font-medium">
                Correo electrónico
                <input
                  name="email"
                  type="email"
                  autoComplete="email"
                  required
                  className={inputClass}
                />
              </label>
              <label className="grid gap-1.5 text-sm font-medium">
                Rol
                <select
                  name="role"
                  required
                  className={inputClass}
                  defaultValue="resident"
                  onChange={(event) => setInviteRole(event.target.value as (typeof inviteRoles)[number])}
                >
                  {inviteRoles.map((role) => (
                    <option key={role} value={role}>
                      {roleLabels[role]}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <AssignmentChoices
              buildings={buildings}
              units={units}
              selectedBuildings={inviteBuildings}
              onBuildingChange={setInviteBuildings}
              unitLabels={unitLabels}
              showUnits={inviteRole === "resident"}
            />
            <Button type="submit" loading={busy} disabled={busy}>
              Crear invitación
            </Button>
            <p className="text-xs text-muted-foreground">
              El enlace se envía por correo solo si SMTP está configurado en el
              backend. La API no ofrece un listado de invitaciones pendientes.
            </p>
          </Form>
        )}
      </Card>

      {actionData?.kind === "success" && invitationLink && (
        <Card header={<h2 className="text-lg font-semibold">Enlace de activaciÃ³n</h2>} className="border border-border shadow-sm" headerClassName="px-5 py-4" bodyClassName="grid gap-3 p-5">
          <p className="text-sm">{actionData.message}</p>
          <div className="flex flex-col gap-2 sm:flex-row">
            <input aria-label="Enlace de activaciÃ³n" readOnly value={invitationLink.activation_url} className={`${inputClass} min-w-0 flex-1`} />
            <Button type="button" variant="outline" onClick={async () => {
              await navigator.clipboard.writeText(invitationLink.activation_url);
              setCopiedInvitationId(invitationLink.id);
            }}>
              {copiedInvitationId === invitationLink.id ? "Copiado" : "Copiar enlace"}
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">Vence: {new Date(invitationLink.expires_at).toLocaleString()}</p>
        </Card>
      )}

      <section className="grid gap-4" aria-labelledby="invitations-heading">
        <h2 id="invitations-heading" className="text-lg font-semibold">Invitaciones</h2>
        {invitations.length === 0 ? (
          <p className="rounded-lg border border-border p-5 text-sm text-muted-foreground">No hay invitaciones en tus edificios asignados.</p>
        ) : invitations.map((invitation) => (
          <Card key={invitation.id} className="border border-border shadow-sm" bodyClassName="grid gap-3 p-5 sm:grid-cols-[1fr_auto] sm:items-center">
            <div>
              <h3 className="font-semibold">{invitation.email}</h3>
              <p className="text-sm text-muted-foreground">{roleLabels[invitation.role]} · {invitation.status} · vence {new Date(invitation.expires_at).toLocaleString()}</p>
            </div>
            {["pending", "expired"].includes(invitation.status) && (
              <div className="flex flex-wrap gap-2">
                <Form method="post">
                  <input type="hidden" name="intent" value="resend-invitation" />
                  <input type="hidden" name="invitationId" value={invitation.id} />
                  <Button type="submit" variant="outline" loading={busy} disabled={busy}>Renovar enlace</Button>
                </Form>
                <Form method="post">
                  <input type="hidden" name="intent" value="revoke-invitation" />
                  <input type="hidden" name="invitationId" value={invitation.id} />
                  <Button type="submit" variant="outline" loading={busy} disabled={busy}>Revocar</Button>
                </Form>
              </div>
            )}
          </Card>
        ))}
      </section>

      <section className="grid gap-4" aria-labelledby="users-heading">
        <h2 id="users-heading" className="text-lg font-semibold">
          Usuarios con acceso a tus edificios
        </h2>
        {users.length === 0 ? (
          <p className="rounded-lg border border-border p-5 text-sm text-muted-foreground">
            No hay usuarios en los edificios asignados.
          </p>
        ) : (
          users.map((user) => (
            <Card
              key={`${user.id}:${user.role}:${JSON.stringify(user.buildings)}:${JSON.stringify(user.unit_relationships)}`}
              className="border border-border shadow-sm"
              bodyClassName="p-5"
            >
              <div className="mb-4">
                <h3 className="font-semibold">{user.email}</h3>
                <p className="text-sm text-muted-foreground">
                  Usuario: {user.username}
                </p>
              </div>
              <Form method="post" className="grid gap-5">
                <input type="hidden" name="intent" value="update-user" />
                <input type="hidden" name="userId" value={user.id} />
                <label className="grid max-w-sm gap-1.5 text-sm font-medium">
                  Rol
                  <select
                    name="role"
                    className={inputClass}
                    defaultValue={user.role}
                  >
                    {allRoles.map((role) => (
                      <option key={role} value={role}>
                        {roleLabels[role]}
                      </option>
                    ))}
                  </select>
                </label>
                <EditUserAssignments
                  buildings={buildings}
                  units={units}
                  initialBuildings={user.buildings ?? []}
                  initialRelationships={user.unit_relationships ?? []}
                />
                <Button
                  type="submit"
                  variant="outline"
                  loading={busy}
                  disabled={busy}
                >
                  Guardar usuario
                </Button>
              </Form>
            </Card>
          ))
        )}
      </section>
    </main>
  );
}

function AssignmentChoices({
  buildings,
  units,
  selectedBuildings,
  initialUnits = [],
  onBuildingChange,
  unitLabels,
  showUnits = true,
}: {
  buildings: Building[];
  units: Unit[];
  selectedBuildings: number[];
  initialUnits?: number[];
  onBuildingChange?: (ids: number[]) => void;
  unitLabels: Map<number, string>;
  showUnits?: boolean;
}) {
  const [currentBuildings, setCurrentBuildings] = useState(selectedBuildings);
  const [selectedUnits, setSelectedUnits] = useState(initialUnits);
  const buildingIds = onBuildingChange ? selectedBuildings : currentBuildings;
  const visibleUnits = units.filter((unit) =>
    buildingIds.includes(unit.building),
  );

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <fieldset className="grid content-start gap-2">
        <legend className="mb-1 text-sm font-semibold">
          Edificios asignados
        </legend>
        {buildings.map((building) => (
          <label key={building.id} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              name="buildings"
              value={building.id}
              checked={buildingIds.includes(building.id)}
              onChange={(event) => {
                const next = event.target.checked
                  ? [...buildingIds, building.id]
                  : buildingIds.filter((id) => id !== building.id);
                if (onBuildingChange) onBuildingChange(next);
                else setCurrentBuildings(next);
              }}
              className="size-4 accent-primary"
            />
            {building.name}
          </label>
        ))}
      </fieldset>
      {showUnits && <fieldset className="grid content-start gap-2">
        <legend className="mb-1 text-sm font-semibold">
          Unidades asignadas
        </legend>
        {visibleUnits.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Selecciona un edificio con unidades disponibles.
          </p>
        ) : (
          visibleUnits.map((unit) => (
            <label key={unit.id} className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                name="units"
                value={unit.id}
                checked={selectedUnits.includes(unit.id)}
                onChange={(event) =>
                  setSelectedUnits((current) =>
                    event.target.checked
                      ? [...new Set([...current, unit.id])]
                      : current.filter((id) => id !== unit.id),
                  )
                }
                className="size-4 accent-primary"
              />
              {unitLabels.get(unit.id) ?? unit.name}
            </label>
          ))
        )}
      </fieldset>}
    </div>
  );
}

function EditUserAssignments({
  buildings,
  units,
  initialBuildings,
  initialRelationships,
}: {
  buildings: Building[];
  units: Unit[];
  initialBuildings: number[];
  initialRelationships: UnitAssignment[];
}) {
  const [selectedBuildings, setSelectedBuildings] = useState(initialBuildings);
  const [relationships, setRelationships] = useState(initialRelationships);
  const relationByUnit = new Map(
    relationships.map((item) => [item.unit, item]),
  );

  function updateRelationship(
    unitId: number,
    changes: Partial<UnitAssignment>,
  ) {
    setRelationships((current) => {
      const existing = current.find((item) => item.unit === unitId);
      if (!existing) {
        return [
          ...current,
          {
            unit: unitId,
            relationship_type: "resident",
            is_primary: false,
            is_active: true,
            ...changes,
          },
        ];
      }
      return current.map((item) =>
        item.unit === unitId ? { ...item, ...changes } : item,
      );
    });
  }

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <fieldset className="grid content-start gap-2">
        <legend className="mb-1 text-sm font-semibold">
          Edificios asignados
        </legend>
        {buildings.map((building) => (
          <label key={building.id} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              name="buildings"
              value={building.id}
              checked={selectedBuildings.includes(building.id)}
              onChange={(event) =>
                setSelectedBuildings((current) =>
                  event.target.checked
                    ? [...current, building.id]
                    : current.filter((id) => id !== building.id),
                )
              }
              className="size-4 accent-primary"
            />
            {building.name}
          </label>
        ))}
      </fieldset>
      <fieldset className="grid content-start gap-2">
        <legend className="mb-1 text-sm font-semibold">
          Vínculos con unidades
        </legend>
        {units.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No hay unidades en tus edificios asignados.
          </p>
        ) : (
          units.map((unit) => {
            const assignment = relationByUnit.get(unit.id);
            return (
              <div
                key={unit.id}
                className="grid gap-2 rounded-lg border border-border p-3"
              >
                <label className="flex items-center gap-2 text-sm font-medium">
                  <input
                    type="checkbox"
                    checked={Boolean(assignment)}
                    onChange={(event) => {
                      if (event.target.checked) updateRelationship(unit.id, {});
                      else
                        setRelationships((current) =>
                          current.filter((item) => item.unit !== unit.id),
                        );
                    }}
                    className="size-4 accent-primary"
                  />
                  {unitLabel(unit, buildings)}
                </label>
                {assignment && (
                  <div className="ml-6 grid gap-2 sm:grid-cols-2">
                    <label className="grid gap-1 text-xs font-medium">
                      Relación
                      <select
                        value={assignment.relationship_type}
                        onChange={(event) =>
                          updateRelationship(unit.id, {
                            relationship_type: event.target
                              .value as RelationshipType,
                          })
                        }
                        className={inputClass}
                      >
                        <option value="owner">Propietario</option>
                        <option value="resident">Residente</option>
                      </select>
                    </label>
                    <label className="flex items-center gap-2 self-end pb-3 text-xs font-medium">
                      <input
                        type="checkbox"
                        checked={assignment.is_active ?? true}
                        onChange={(event) =>
                          updateRelationship(unit.id, {
                            is_active: event.target.checked,
                          })
                        }
                        className="size-4 accent-primary"
                      />
                      Relación activa
                    </label>
                  </div>
                )}
              </div>
            );
          })
        )}
      </fieldset>
      <input
        type="hidden"
        name="unitRelationships"
        value={JSON.stringify(relationships)}
      />
    </div>
  );
}

const inputClass =
  "min-h-11 rounded-lg border border-border bg-background px-3 py-2 text-sm";

function readIds(form: FormData, field: string) {
  return form
    .getAll(field)
    .map((value) => Number(value))
    .filter((id) => Number.isInteger(id) && id > 0);
}

function readInvitationLink(value: unknown): InvitationLink | undefined {
  if (!value || typeof value !== "object" || !("invitationLink" in value)) {
    return undefined;
  }
  const link = value.invitationLink;
  if (
    !link ||
    typeof link !== "object" ||
    !("activation_url" in link) ||
    typeof link.activation_url !== "string" ||
    !("id" in link) ||
    typeof link.id !== "number" ||
    !("expires_at" in link) ||
    typeof link.expires_at !== "string"
  ) {
    return undefined;
  }
  return link as InvitationLink;
}

function readUnitRelationships(form: FormData): UnitAssignment[] | undefined {
  const value = form.get("unitRelationships");
  if (typeof value !== "string") return undefined;
  try {
    const parsed: unknown = JSON.parse(value);
    return Array.isArray(parsed) ? (parsed as UnitAssignment[]) : undefined;
  } catch {
    return undefined;
  }
}

function unitLabel(unit: Unit, buildings: Building[]) {
  const building = buildings.find((item) => item.id === unit.building);
  return building ? `${unit.name} · ${building.name}` : unit.name;
}

function explainApiError(error: unknown, fallback: string) {
  if (
    error &&
    typeof error === "object" &&
    "detail" in error &&
    typeof error.detail === "string"
  ) {
    return error.detail;
  }
  return fallback;
}

async function logout(session: AuthSession) {
  return redirect("/login", {
    headers: { "Set-Cookie": await destroySession(session) },
  });
}
