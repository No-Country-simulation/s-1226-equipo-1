import { Building2, Mail } from "lucide-react";
import { Link } from "react-router";

export function meta() {
  return [{ title: "Solicitar acceso | Ediflow" }];
}

export default function RequestAccess() {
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
          El acceso a Ediflow se habilita mediante una invitación. Contacta al
          administrador de tu edificio por los canales habituales y pídele que
          envíe una invitación a tu correo electrónico.
        </p>
        <p className="mt-4 flex items-start gap-2 text-sm text-muted-foreground">
          <Mail aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
          Cuando recibas el correo, sigue el enlace de invitación para activar
          tu cuenta.
        </p>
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
