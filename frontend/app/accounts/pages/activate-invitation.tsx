import { Form, data, useNavigation } from "react-router";
import type { Route } from "./+types/activate-invitation";
import { apiClient } from "~/shared/api/client";
import { Button } from "~/shared/components/button";
import { Link } from "react-router";

type LoaderData = { token: string } | { invalidLink: true };
type ActionState = { kind: "success" | "error"; message: string };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Activar invitación | Ediflow" }];
}

export function loader({ request }: Route.LoaderArgs): LoaderData {
  const token = new URL(request.url).searchParams.get("token") ?? "";
  return token ? { token } : { invalidLink: true };
}

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const token = String(form.get("token") ?? "");
  const username = String(form.get("username") ?? "").trim();
  const first_name = String(form.get("first_name") ?? "").trim();
  const last_name = String(form.get("last_name") ?? "").trim();
  const password = String(form.get("password") ?? "");

  if (!token || !username || !first_name || !last_name || !password) {
    return data<ActionState>(
      {
        kind: "error",
        message: "Completa todos los campos para activar la cuenta.",
      },
      { status: 400 },
    );
  }

  try {
    const result = await apiClient.POST("/api/invitations/activate/", {
      body: { token, username, first_name, last_name, password },
    });
    if (!result.response.ok) {
      return data<ActionState>(
        {
          kind: "error",
          message: explainApiError(
            result.error,
            "No se pudo activar la cuenta. El enlace puede haber vencido o ya haberse usado.",
          ),
        },
        { status: result.response.status },
      );
    }
    return data<ActionState>({
      kind: "success",
      message:
        "Tu cuenta quedó activada. Ya puedes iniciar sesión con tu correo y contraseña.",
    });
  } catch {
    return data<ActionState>(
      {
        kind: "error",
        message: "No se pudo conectar con el backend. Intenta nuevamente.",
      },
      { status: 503 },
    );
  }
}

export default function ActivateInvitation({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const isSubmitting = useNavigation().state === "submitting";
  const validLink = "token" in loaderData;

  return (
    <main className="flex min-h-screen items-center justify-center bg-muted p-4 dark:bg-background">
      <section className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-foreground">
          Activa tu cuenta de Ediflow
        </h1>
        {!validLink ? (
          <p role="alert" className="mt-4 text-sm text-destructive">
            El enlace de invitación está incompleto. Pide al administrador que
            envíe una invitación nueva.
          </p>
        ) : actionData?.kind === "success" ? (
          <>
            <p role="status" className="mt-4 text-sm text-foreground">
              {actionData.message}
            </p>
            <Link
              to="/login"
              className="mt-5 inline-flex text-sm font-semibold text-link hover:underline"
            >
              Iniciar sesión
            </Link>
          </>
        ) : (
          <>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
              Completa tus datos. El correo y el rol vienen definidos en la
              invitación.
            </p>
            <Form method="post" className="mt-6 grid gap-4">
              <input type="hidden" name="token" value={loaderData.token} />
              <label className="grid gap-1.5 text-sm font-medium">
                Nombre de usuario
                <input
                  name="username"
                  autoComplete="username"
                  required
                  className={inputClass}
                />
              </label>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="grid gap-1.5 text-sm font-medium">
                  Nombre
                  <input
                    name="first_name"
                    autoComplete="given-name"
                    required
                    className={inputClass}
                  />
                </label>
                <label className="grid gap-1.5 text-sm font-medium">
                  Apellido
                  <input
                    name="last_name"
                    autoComplete="family-name"
                    required
                    className={inputClass}
                  />
                </label>
              </div>
              <label className="grid gap-1.5 text-sm font-medium">
                Contraseña
                <input
                  name="password"
                  type="password"
                  autoComplete="new-password"
                  required
                  className={inputClass}
                />
              </label>
              {actionData?.kind === "error" && (
                <p role="alert" className="text-sm text-destructive">
                  {actionData.message}
                </p>
              )}
              <Button
                type="submit"
                loading={isSubmitting}
                disabled={isSubmitting}
              >
                Activar cuenta
              </Button>
            </Form>
          </>
        )}
      </section>
    </main>
  );
}

const inputClass =
  "min-h-11 rounded-lg border border-border bg-background px-3 py-2 text-sm";

function explainApiError(error: unknown, fallback: string) {
  if (!error || typeof error !== "object") return fallback;
  if ("detail" in error && typeof error.detail === "string")
    return error.detail;
  const messages = Object.values(error).flatMap((value) =>
    Array.isArray(value)
      ? value.filter((item): item is string => typeof item === "string")
      : [],
  );
  return messages.length ? messages.join(" ") : fallback;
}
