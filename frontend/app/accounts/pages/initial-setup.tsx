import { Alert } from "~/shared/components/Alert";
import { Button } from "~/shared/components/button";
import { Card } from "~/shared/components/Card";
import { apiClient } from "~/shared/api/client";
import { authContext, destroySession } from "~/sessions.server";
import type { AuthSession } from "~/sessions.server";
import type { Route } from "./+types/initial-setup";
import { Form, data, redirect, useNavigation } from "react-router";

type SetupData = { kind: "ready" } | { kind: "forbidden" } | { kind: "error" };
type ActionData = { kind: "error"; message: string };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Configuración inicial | Ediflow" }];
}

export async function loader({ context }: Route.LoaderArgs): Promise<SetupData> {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token) {
    throw redirect("/login", {
      headers: { "Set-Cookie": await destroySession(session) },
    });
  }

  try {
    const result = await apiClient.GET("/api/dashboard/", {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (result.response.status === 401) throw await logout(session);
    if (result.response.status === 403) return { kind: "forbidden" };
    if (!result.data) return { kind: "error" };
    if (result.data.role !== "admin") return { kind: "forbidden" };
    if (!result.data.initial_setup_required) {
      throw redirect("/residents/dashboard");
    }
    return { kind: "ready" };
  } catch (error) {
    if (error instanceof Response) throw error;
    return { kind: "error" };
  }
}

export async function action({ request, context }: Route.ActionArgs) {
  const session = context.get(authContext);
  const token = session.get("accessToken");
  if (!token) return logout(session);

  const form = await request.formData();
  const zone_name = String(form.get("zone_name") ?? "").trim();
  const building_name = String(form.get("building_name") ?? "").trim();
  const address = String(form.get("address") ?? "").trim();
  const floors = Number(form.get("floors"));
  if (!zone_name || !building_name || !address || !Number.isInteger(floors) || floors < 0) {
    return data<ActionData>(
      { kind: "error", message: "Completa todos los campos con valores válidos." },
      { status: 400 },
    );
  }

  try {
    const result = await apiClient.POST("/api/setup/initial-building/", {
      headers: { Authorization: `Bearer ${token}` },
      body: { zone_name, building_name, address, floors },
    });
    if (result.response.status === 401) return logout(session);
    if (result.response.status === 409) {
      return data<ActionData>(
        {
          kind: "error",
          message: "La configuración inicial ya se completó. Actualiza la página para continuar.",
        },
        { status: 409 },
      );
    }
    if (!result.response.ok) {
      return data<ActionData>(
        { kind: "error", message: "No se pudo crear el edificio. Revisa los datos e inténtalo de nuevo." },
        { status: result.response.status },
      );
    }
    return redirect("/residents/dashboard");
  } catch {
    return data<ActionData>(
      { kind: "error", message: "No se pudo conectar con el backend. Inténtalo de nuevo." },
      { status: 503 },
    );
  }
}

export default function InitialSetup({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const navigation = useNavigation();
  const busy = navigation.state === "submitting";

  if (loaderData.kind === "forbidden") {
    return (
      <main className="mx-auto max-w-2xl p-5">
        <Alert
          variant="error"
          title="Acceso denegado"
          description="Solo una cuenta administradora puede configurar el primer edificio."
        />
      </main>
    );
  }
  if (loaderData.kind === "error") {
    return (
      <main className="mx-auto max-w-2xl p-5">
        <Alert
          variant="error"
          title="No se pudo comprobar la configuración"
          description="Comprueba la conexión con el backend y vuelve a cargar la página."
        />
      </main>
    );
  }

  return (
    <main className="mx-auto grid max-w-2xl gap-6 p-4 sm:p-6">
      <header>
        <p className="text-sm font-semibold text-primary">Configuración inicial</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">
          Registra el primer edificio
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Esta instalación todavía no tiene edificios. El edificio quedará asignado a tu cuenta administradora.
        </p>
      </header>
      {actionData?.kind === "error" && (
        <Alert variant="error" title="No se pudo guardar" description={actionData.message} />
      )}
      <Card className="border border-border shadow-sm" bodyClassName="p-5 sm:p-6">
        <Form method="post" className="grid gap-5">
          <label className="grid gap-2 text-sm font-medium">
            Nombre de la zona
            <input name="zone_name" required maxLength={100} className={inputClass} />
          </label>
          <label className="grid gap-2 text-sm font-medium">
            Nombre del edificio
            <input name="building_name" required maxLength={120} className={inputClass} />
          </label>
          <label className="grid gap-2 text-sm font-medium">
            Dirección
            <input name="address" required maxLength={200} className={inputClass} />
          </label>
          <label className="grid gap-2 text-sm font-medium">
            Cantidad de pisos
            <input name="floors" type="number" min={0} max={32767} required className={inputClass} />
          </label>
          <Button type="submit" loading={busy} disabled={busy}>
            Crear edificio
          </Button>
        </Form>
      </Card>
    </main>
  );
}

const inputClass =
  "min-h-11 rounded-xl border border-input bg-background px-3 py-2 text-base font-normal outline-none focus-visible:ring-2 focus-visible:ring-ring";

async function logout(session: AuthSession) {
  return redirect("/login", {
    headers: { "Set-Cookie": await destroySession(session) },
  });
}
