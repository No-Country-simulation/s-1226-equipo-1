import { Form, data } from "react-router";

import { api, type Building } from "~/api/client";
import type { Route } from "./+types/buildings";

export function meta({}: Route.MetaArgs) {
  return [{ title: "Buildings" }];
}

export async function loader() {
  const { data: buildings, error } = await api.GET("/api/buildings/");
  if (error) {
    throw data("Could not load buildings", { status: 502 });
  }
  return { buildings };
}

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const { error } = await api.POST("/api/buildings/", {
    body: {
      name: String(form.get("name")),
      address: String(form.get("address")),
      floors: Number(form.get("floors")),
    },
  });
  if (error) {
    return { error: "Check the fields and try again." };
  }
  return { error: null };
}

function BuildingRow({ building }: { building: Building }) {
  return (
    <li className="flex justify-between border-b border-gray-200 py-2 dark:border-gray-700">
      <span>
        <strong>{building.name}</strong> · {building.address}
      </span>
      <span>{building.floors} floors</span>
    </li>
  );
}

export default function Buildings({ loaderData, actionData }: Route.ComponentProps) {
  return (
    <main className="container mx-auto max-w-xl p-6 space-y-6">
      <h1 className="text-3xl font-bold">Buildings</h1>

      <ul>
        {loaderData.buildings.map((building) => (
          <BuildingRow key={building.id} building={building} />
        ))}
      </ul>
      {loaderData.buildings.length === 0 && <p>No buildings yet.</p>}

      <Form method="post" className="grid gap-3">
        <input name="name" placeholder="Name" required className="rounded border p-2" />
        <input name="address" placeholder="Address" required className="rounded border p-2" />
        <input name="floors" type="number" min="1" placeholder="Floors" required className="rounded border p-2" />
        <button type="submit" className="rounded bg-black p-2 text-white dark:bg-white dark:text-black">
          Add building
        </button>
        {actionData?.error && <p className="text-red-600">{actionData.error}</p>}
      </Form>
    </main>
  );
}
