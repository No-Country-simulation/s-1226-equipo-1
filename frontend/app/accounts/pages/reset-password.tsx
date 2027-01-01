import { Form, data, useNavigation } from "react-router";
import type { Route } from "./+types/reset-password";
import { apiClient } from "~/shared/api/client";
import { Button } from "~/shared/components/button";
import { Link } from "react-router";

type LoaderData = { uid: string; token: string } | { invalidLink: true };
type ActionState = { kind: "success" | "error"; message: string };

export function meta(): Route.MetaDescriptors {
  return [{ title: "Cambiar contraseña | Ediflow" }];
}

export function loader({ request }: Route.LoaderArgs): LoaderData {
  const url = new URL(request.url);
  const uid = url.searchParams.get("uid") ?? "";
  const token = url.searchParams.get("token") ?? "";
  return uid && token ? { uid, token } : { invalidLink: true };
}

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const uid = String(form.get("uid") ?? "");
  const token = String(form.get("token") ?? "");
  const new_password = String(form.get("new_password") ?? "");
  if (!uid || !token || !new_password) {
    return data<ActionState>(
      {
        kind: "error",
        message: "El enlace o la contraseña están incompletos.",
      },
      { status: 400 },
    );
  }

  try {
    const result = await apiClient.POST("/api/auth/password-reset/confirm/", {
      body: { uid, token, new_password },
    });
    const message = readDetail(result.data ?? result.error);
    if (!result.response.ok) {
      return data<ActionState>(
        {
          kind: "error",
          message:
            message ??
            "El enlace no es válido o la contraseña no cumple los requisitos.",
        },
        { status: result.response.status },
      );
    }
    return data<ActionState>({
      kind: "success",
      message: message ?? "La contraseña se cambió. Ya puedes iniciar sesión.",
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

export default function ResetPassword({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const isSubmitting = useNavigation().state === "submitting";
  const validLink = "uid" in loaderData;
  const completed = actionData?.kind === "success";

  return (
    <main className="flex min-h-screen items-center justify-center bg-muted p-4 dark:bg-background">
      <section className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-foreground">
          Crea una contraseña nueva
        </h1>
        {!validLink ? (
          <>
            <p role="alert" className="mt-4 text-sm text-destructive">
              Este enlace está incompleto. Solicita una recuperación nueva desde
              el inicio de sesión.
            </p>
            <Link
              to="/forgot-password"
              className="mt-5 inline-flex text-sm font-semibold text-link hover:underline"
            >
              Solicitar otro enlace
            </Link>
          </>
        ) : completed ? (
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
              El enlace se verifica con el backend y solo se puede usar una vez.
            </p>
            <Form method="post" className="mt-6 grid gap-4">
              <input type="hidden" name="uid" value={loaderData.uid} />
              <input type="hidden" name="token" value={loaderData.token} />
              <label className="grid gap-1.5 text-sm font-medium">
                Nueva contraseña
                <input
                  name="new_password"
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={8}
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
                Cambiar contraseña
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
