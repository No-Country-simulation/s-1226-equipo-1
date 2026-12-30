import type { Route } from "./+types/home";

export function meta(): Route.MetaDescriptors {
  return [
    { title: "Inicio | Ediflow" },
    {
      name: "description",
      content:
        "Ediflow centraliza la gestión de tu edificio: residentes, accesos, reservas e incidencias en un solo lugar.",
    },
  ];
}

export default function Home() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-semibold">Home</h1>
    </main>
  );
}
