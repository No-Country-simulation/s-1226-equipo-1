import { Building2, Mail } from "lucide-react";
import { data, Form, Link, useNavigation } from "react-router";
import type { Route } from "./+types/request-access";
import { Input } from "~/shared/components/form/input";
import { Button } from "~/shared/components/button";

export async function action({ request }: Route.ActionArgs) {
  const values = Object.fromEntries(await request.formData());
  const payload = {
    full_name: String(values.full_name ?? "").trim(),
    email: String(values.email ?? "").trim(),
    phone: String(values.phone ?? "").trim(),
    building_name: String(values.building_name ?? "").trim(),
    unit_label: String(values.unit_label ?? "").trim(),
    requested_role: String(values.requested_role ?? "resident"),
    message: String(values.message ?? "").trim(),
  };
  try {
    const response = await fetch(`${process.env.API_URL || "http://localhost:8000"}/api/access-requests/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) return data({ error: result.detail || "Revisa los datos e inténtalo nuevamente." }, { status: response.status });
    return { success: result.detail };
  } catch {
    return data({ error: "No se pudo conectar con Ediflow. Intenta más tarde." }, { status: 503 });
  }
}

export function meta() {
  return [{ title: "Solicitar acceso | Ediflow" }];
}

export default function RequestAccess({ actionData }: Route.ComponentProps) {
  const navigation = useNavigation();
  const isSubmitting = navigation.state === "submitting";
  return (
    <main className="flex min-h-screen items-center justify-center bg-muted p-4 dark:bg-background">
      <section className="w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-8">
        <span className="flex size-12 items-center justify-center rounded-2xl border border-sky-200 bg-sky-50 text-sky-500">
          <Building2 aria-hidden="true" className="size-6" />
        </span>
        <h1 className="mt-6 text-2xl font-bold text-foreground">
          Solicita una invitación
        </h1>
        <p className="mt-3 leading-relaxed text-muted-foreground">
          Completa este formulario para que el administrador de tu edificio
          revise tu solicitud. Si se aprueba, recibirás una invitación por
          correo para activar tu cuenta.
        </p>
        <p className="mt-4 flex items-start gap-2 text-sm text-muted-foreground">
          <Mail aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
          El acceso se habilita mediante invitación después de la revisión.
        </p>
        {actionData && "success" in actionData ? (
          <p role="status" className="mt-6 rounded-xl border border-border bg-muted p-4 text-sm text-foreground">
            {actionData.success}
          </p>
        ) : (
          <Form method="post" className="mt-6 grid gap-4">
            {actionData && "error" in actionData && <p role="alert" className="text-sm text-destructive">{actionData.error}</p>}
            <Input label="Nombre completo" name="full_name" autoComplete="name" required maxLength={150} />
            <Input label="Correo electrónico" name="email" type="email" autoComplete="email" required maxLength={254} />
            <Input label="Teléfono (opcional)" name="phone" type="tel" autoComplete="tel" maxLength={40} />
            <Input label="Edificio" name="building_name" required maxLength={150} description="Escribe el nombre que usa la administración." />
            <Input label="Unidad (opcional)" name="unit_label" maxLength={80} />
            <label className="grid gap-2 text-sm font-semibold text-foreground">
              Tipo de acceso
              <select name="requested_role" className="min-h-12 rounded-xl border border-border bg-background px-3">
                <option value="resident">Residente</option>
                <option value="owner">Propietario</option>
              </select>
            </label>
            <label className="grid gap-2 text-sm font-semibold text-foreground">
              Mensaje (opcional)
              <textarea name="message" maxLength={2000} rows={3} className="rounded-xl border border-border bg-background p-3 font-normal" />
            </label>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Enviando…" : "Enviar solicitud"}
            </Button>
          </Form>
        )}
        <Link
          to="/login"
          className="mt-6 inline-flex font-semibold text-link hover:underline"
        >
          Volver a iniciar sesión
        </Link>
      </section>
    </main>
  );
}
