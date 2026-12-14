import { data } from "react-router";
import { apiClient } from "~/api/client";
import type { Route } from "./+types/buildings";

export function meta(): Route.MetaDescriptors {
  return [{ title: "Buildings" }];
}

export async function loader() {
  const { data: buildings } = await apiClient.GET("/api/buildings/");
  if (!buildings) {
    throw data("Could not load buildings", { status: 502 });
  }
  return { buildings };
}

export default function Buildings({ loaderData }: Route.ComponentProps) {
  const { buildings } = loaderData;

  return (
    <main className="mx-auto max-w-2xl p-6">
      <h1 className="text-2xl font-semibold">Buildings</h1>

      {buildings.length === 0 ? (
        <p className="mt-4 text-gray-500">No buildings yet.</p>
      ) : (
        <ul className="mt-4 divide-y">
          {buildings.map((building) => (
            <li key={building.id} className="py-3">
              <p className="font-medium">{building.name}</p>
              <p className="text-sm text-gray-500">
                {building.address} · {building.floors} floors · zone{" "}
                {building.zone}
              </p>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
