import { Form, data, useNavigation } from "react-router";
import type { Route } from "./+types/forgot-password";
import { apiClient } from "~/shared/api/client";
import { Button } from "~/shared/components/button";
import { Link } from "react-router";

type ActionState = { kind: "success" | "error"; message: string };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Recuperar contraseña | Ediflow" }];
}

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const email = String(form.get("email") ?? "").trim();
  if (!email) {
    return data<ActionState>(
      { kind: "error", message: "Escribe el correo asociado a tu cuenta." },
      { status: 400 },
    );
  }

  try {
    const result = await apiClient.POST("/api/auth/password-reset/", {
      body: { email },
    });
    const message = readDetail(result.data ?? result.error);
    if (!result.response.ok) {
      return data<ActionState>(
        {
          kind: "error",
          message:
            message ??
            "No se pudo solicitar la recuperación. Revisa el correo e inténtalo otra vez.",
        },
        { status: result.response.status },
      );
    }
    return data<ActionState>({
      kind: "success",
      message:
        message ??
        "Si existe una cuenta activa con ese correo, recibirás un enlace para cambiar la contraseña.",
    });
  } catch {
    return data<ActionState>(
      {
        kind: "error",
        message:
          "No se pudo conectar con el backend. Intenta nuevamente más tarde.",
      },
      { status: 503 },
    );
  }
}

export default function ForgotPassword({ actionData }: Route.ComponentProps) {
  const isSubmitting = useNavigation().state === "submitting";
  return (
    <main className="flex min-h-screen items-center justify-center bg-muted p-4 dark:bg-background">
      <section className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-foreground">
          Recupera tu contraseña
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
          Ingresa el correo de tu cuenta. Si el backend tiene SMTP configurado y
          la cuenta está activa, te enviaremos un enlace seguro.
        </p>
        <Form method="post" className="mt-6 grid gap-4">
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
          {actionData && (
            <p
              role={actionData.kind === "error" ? "alert" : "status"}
              className={
                actionData.kind === "error"
                  ? "text-sm text-destructive"
                  : "text-sm text-foreground"
              }
            >
              {actionData.message}
            </p>
          )}
          <Button type="submit" loading={isSubmitting} disabled={isSubmitting}>
            Solicitar enlace
          </Button>
        </Form>
        <Link
          to="/login"
          className="mt-5 inline-flex text-sm font-semibold text-link hover:underline"
        >
          Volver a iniciar sesión
        </Link>
      </section>
    </main>
  );
}

const inputClass =
  "min-h-11 rounded-lg border border-border bg-background px-3 py-2 text-sm";

function readDetail(value: unknown) {
  if (
    value &&
    typeof value === "object" &&
    "detail" in value &&
    typeof value.detail === "string"
  ) {
    return value.detail;
  }
  return undefined;
}
