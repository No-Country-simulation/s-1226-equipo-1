import { requireRole } from "~/shared/auth/require-role.server";
import type { Route } from "./+types/dashboard";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Panel de seguridad | Ediflow" },
    {
      name: "description",
      content:
        "Registra el ingreso y la salida de visitas y consulta el historial de accesos en Ediflow.",
    },
  ];
}

export const middleware: Route.MiddlewareFunction[] = [requireRole("security")];

export function loader() {
  return null;
}

export default function Dashboard() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-semibold">Panel de seguridad</h1>
    </main>
  );
}
