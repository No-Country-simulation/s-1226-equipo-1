import {
  ArrowRight,
  Lock,
  Mail,
  Megaphone,
  QrCode,
  Sparkles,
  Wallet,
} from "lucide-react";
import {
  commitSession,
  getSessionFromRequest,
  redirectToLogin,
} from "~/sessions.server";
import type { Route } from "./+types/login";
import { apiClient } from "~/shared/api/client";
import type { components } from "~/shared/api/schema";
import { dashboardPathForRole, isUserRole } from "~/shared/auth/dashboard-path";
import { zLoginRequest } from "~/shared/api/zod/zod.gen";
import { data, redirect, useNavigation, useSubmit } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { BrandMark } from "~/shared/components/brand-mark";
import { PasswordInput } from "~/shared/components/form/password-input";
import { Input } from "~/shared/components/form/input";
import { Button } from "~/shared/components/button";
import { Checkbox } from "~/shared/components/checkbox";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Iniciar sesión | Ediflow" },
    {
      name: "description",
      content:
        "Ingresa a tu cuenta de Ediflow para acceder al portal del residente.",
    },
  ];
}

export async function loader({ request }: Route.LoaderArgs) {
  const session = await getSessionFromRequest(request);
  if (!session.has("refreshToken")) {
    return null;
  }

  const role = session.get("role");
  if (!isUserRole(role)) {
    return redirectToLogin(session);
  }

  return redirect(dashboardPathForRole(role));
}
type LoginError =
  | components["schemas"]["ErrorResponse"]
  | components["schemas"]["LoginValidationError"];

function loginErrorMessage(error: LoginError | undefined): string {
  if (!error) {
    return "No se pudo iniciar sesión. Intenta nuevamente.";
  }
  if ("detail" in error) {
    return error.detail;
  }
  const fieldMessage = Object.values(error).flat().find(Boolean);
  return fieldMessage ?? "Los datos ingresados no son válidos.";
}

export async function action({ request }: Route.ActionArgs) {
  const parsed = zLoginRequest.safeParse(await request.json());
  if (!parsed.success) {
    return data(
      { error: "Los datos ingresados no son válidos." },
      { status: 400 },
    );
  }

  const result = await apiClient.POST("/api/auth/login/", {
    body: parsed.data,
  });

  if (!result.data) {
    return data(
      { error: loginErrorMessage(result.error) },
      { status: result.response.status },
    );
  }

  const role = result.data.role;
  if (!isUserRole(role)) {
    return data(
      { error: "No se pudo iniciar sesión. Intenta nuevamente." },
      { status: 502 },
    );
  }

  const session = await getSessionFromRequest(request);
  session.set("accessToken", result.data.access);
  session.set("refreshToken", result.data.refresh);
  session.set("role", role);

  return redirect(dashboardPathForRole(role), {
    headers: { "Set-Cookie": await commitSession(session) },
  });
}

export default function Login({ actionData }: Route.ComponentProps) {
  const submit = useSubmit();
  const navigation = useNavigation();
  const isSubmitting = navigation.state === "submitting";

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(zLoginRequest),
  });

  return (
    <main className="relative isolate flex min-h-screen items-center justify-center bg-muted p-4 sm:p-6 dark:bg-background">
      <div
        aria-hidden="true"
        className="absolute inset-0 -z-20 bg-cover bg-center lg:hidden"
        style={{ backgroundImage: "url('/fondo-login.jpg')" }}
      />
      <div
        aria-hidden="true"
        className="absolute inset-0 -z-10 bg-background/50 lg:hidden"
      />

      <div className="grid w-full max-w-[1152px] items-center gap-8 lg:grid-cols-[1.43fr_1fr]">
        <aside
          className="relative hidden aspect-[660/585] overflow-hidden rounded-2xl bg-cover bg-center lg:flex lg:flex-col lg:p-6"
          style={{ backgroundImage: "url('/fondo-login.jpg')" }}
        >
          <div
            aria-hidden="true"
            className="absolute inset-0 bg-linear-to-t from-black/85 via-black/25 to-black/5"
          />

          <div className="relative z-10 flex flex-1 flex-col justify-between">
            <span className="inline-flex w-fit items-center gap-2 rounded-full bg-card/90 px-4 py-2 text-sm font-semibold text-card-foreground shadow-sm">
              <Sparkles aria-hidden="true" className="size-4 text-link" />
              EDIFLOW · Vida residencial
            </span>

            <div>
              <p className="max-w-[430px] text-2xl leading-tight font-extrabold text-white">
                Un hogar luminoso, conectado y en armonía con tu comunidad.
              </p>

              <ul className="mt-4 flex flex-wrap gap-2">
                <li className="inline-flex items-center gap-1.5 rounded-full bg-card/90 px-3 py-1.5 text-xs font-semibold text-card-foreground">
                  <QrCode aria-hidden="true" className="size-3.5 text-link" />
                  Visitas QR
                </li>
                <li className="inline-flex items-center gap-1.5 rounded-full bg-card/90 px-3 py-1.5 text-xs font-semibold text-card-foreground">
                  <Wallet aria-hidden="true" className="size-3.5 text-link" />
                  Pagos claros
                </li>
                <li className="inline-flex items-center gap-1.5 rounded-full bg-card/90 px-3 py-1.5 text-xs font-semibold text-card-foreground">
                  <Megaphone
                    aria-hidden="true"
                    className="size-3.5 text-link"
                  />
                  Avisos al día
                </li>
              </ul>
            </div>
          </div>
        </aside>

        <section className="mx-auto w-full max-w-md bg-card/85 p-5 backdrop-blur-md sm:p-8 lg:max-w-none lg:bg-card lg:p-6 lg:shadow-xl lg:shadow-slate-900/5 lg:backdrop-blur-none">
          <header>
            <a
              href="/"
              aria-label="Ediflow, inicio"
              title="Volver al inicio"
              className="inline-flex w-fit items-center gap-2.5 rounded-sm text-foreground transition-colors hover:text-link focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              <BrandMark className="size-8" />
              <span className="flex flex-col">
                <span className="font-display text-xl font-bold tracking-[-0.02em]">
                  ediflow
                </span>
                <span className="text-sm text-muted-foreground">
                  Portal del Residente
                </span>
              </span>
            </a>
          </header>

          <h1 className="mt-6 text-3xl leading-tight font-extrabold tracking-tight text-foreground">
            Bienvenido a EDIFLOW
          </h1>
          <p className="mt-3 text-base leading-relaxed text-muted-foreground">
            Selecciona tu edificio e ingresa tu contraseña para entrar a tu
            residencia.
          </p>

          <form
            noValidate
            className="mt-6 grid gap-4"
            onSubmit={handleSubmit((values) =>
              submit(values, { method: "post", encType: "application/json" }),
            )}
          >
            <Input
              label="Email"
              type="email"
              autoComplete="email"
              required
              disabled={isSubmitting}
              error={errors.email?.message}
              startIcon={<Mail className="text-link" />}
              {...register("email")}
            />
            <PasswordInput
              label="Contraseña"
              autoComplete="current-password"
              required
              disabled={isSubmitting}
              error={errors.password?.message}
              startIcon={<Lock className="text-primary" />}
              {...register("password")}
            />

            {actionData?.error && (
              <p className="text-sm text-destructive">{actionData.error}</p>
            )}

            <div className="mt-1 flex items-center justify-between gap-3">
              <Checkbox label="Recordar acceso" disabled={isSubmitting} />
              <a
                href="#"
                className="text-sm font-semibold whitespace-nowrap text-link hover:underline"
              >
                ¿Olvidaste tu contraseña?
              </a>
            </div>

            <Button
              type="submit"
              size="md"
              loading={isSubmitting}
              icon={<ArrowRight />}
              iconPosition="right"
              className="w-full font-bold shadow-lg shadow-primary/25"
            >
              Entrar a EDIFLOW
            </Button>
          </form>

          <footer className="mt-6 flex items-center justify-between gap-3 border-t border-border pt-5 text-sm">
            <p className="text-muted-foreground">¿Nuevo en el edificio?</p>
            <a
              href="#"
              className="font-semibold whitespace-nowrap text-link hover:underline"
            >
              Solicitar acceso
            </a>
          </footer>
        </section>
      </div>
    </main>
  );
}
