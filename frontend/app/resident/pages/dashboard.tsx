import { requireRole } from "~/shared/auth/require-role.server";
import type { Route } from "./+types/dashboard";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Panel del residente | Ediflow" },
    {
      name: "description",
      content: "Consulta el resumen de tu edificio y tu comunidad en Ediflow.",
    },
  ];
}

export const middleware: Route.MiddlewareFunction[] = [requireRole("resident")];

export function loader() {
  return null;
}

export default function Dashboard() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-semibold">Panel del residente</h1>
    </main>
  );
}
