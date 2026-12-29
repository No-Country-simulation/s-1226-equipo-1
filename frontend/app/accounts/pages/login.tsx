import { commitSession, getSession } from "~/sessions.server";
import type { Route } from "./+types/login";
import { apiClient } from "~/shared/api/client";
import { zLoginRequest } from "~/shared/api/zod/zod.gen";
import { data, redirect, useNavigation, useSubmit } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { PasswordInput } from "~/shared/components/form/password-input";
import { Input } from "~/shared/components/form/input";
import { Button } from "~/shared/components/button";

export async function loader({ request }: Route.LoaderArgs) {
  const session = await getSession(request.headers.get("Cookie"));
  if (session.has("refreshToken")) {
    return redirect("/residents/dashboard");
  }
  return null;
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

  if (result.response.status === 401) {
    return data({ error: "Email o contraseña incorrectos." }, { status: 401 });
  }
  if (!result.data) {
    return data(
      { error: "No se pudo iniciar sesión. Intenta nuevamente." },
      { status: 502 },
    );
  }

  const session = await getSession(request.headers.get("Cookie"));
  session.set("accessToken", result.data.access);
  session.set("refreshToken", result.data.refresh);

  return redirect("/residents/dashboard", {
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
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center p-6">
      <h1 className="text-2xl font-semibold">Iniciar sesión</h1>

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
          {...register("email")}
        />
        <PasswordInput
          label="Contraseña"
          autoComplete="current-password"
          required
          disabled={isSubmitting}
          error={errors.password?.message}
          {...register("password")}
        />

        {actionData?.error && (
          <p className="text-sm text-destructive">{actionData.error}</p>
        )}

        <Button type="submit" loading={isSubmitting} className="w-full">
          Ingresar
        </Button>
      </form>
    </main>
  );
}
