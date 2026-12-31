import { requireRole } from "~/shared/auth/require-role.server";
import type { Route } from "./+types/dashboard";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Panel de administración | Ediflow" },
    {
      name: "description",
      content:
        "Gestiona usuarios, zonas, edificios y unidades desde el panel de administración de Ediflow.",
    },
  ];
}

export const middleware: Route.MiddlewareFunction[] = [requireRole("admin")];

export function loader() {
  return null;
}

export default function Dashboard() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-semibold">Panel de administración</h1>
    </main>
  );
}
