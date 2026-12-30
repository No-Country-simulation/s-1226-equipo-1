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

export default function Dashboard() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-semibold">Dashboard</h1>
    </main>
  );
}
