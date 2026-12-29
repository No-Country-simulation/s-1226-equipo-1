import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { data, useNavigation, useSubmit } from "react-router";
import { apiClient } from "~/shared/api/client";
import { zBuildingRequest } from "~/shared/api/zod/zod.gen";
import type { Route } from "./+types/buildings";

export function meta(): Route.MetaDescriptors {
  return [{ title: "Buildings" }];
}

export async function loader() {
  const [buildingsResult, zonesResult] = await Promise.all([
    apiClient.GET("/api/buildings/"),
    apiClient.GET("/api/zones/"),
  ]);
  if (!buildingsResult.data || !zonesResult.data) {
    throw data("Could not load buildings", { status: 502 });
  }
  return { buildings: buildingsResult.data, zones: zonesResult.data };
}

export async function action({ request }: Route.ActionArgs) {
  const parsed = zBuildingRequest.safeParse(await request.json());
  if (!parsed.success) {
    return data({ error: "Invalid building data" }, { status: 400 });
  }

  const { error } = await apiClient.POST("/api/buildings/", {
    body: parsed.data,
  });
  if (error) {
    return data({ error: "The API rejected the building" }, { status: 400 });
  }
  return { error: null };
}

export default function Buildings({
  loaderData,
  actionData,
}: Route.ComponentProps) {
  const { buildings, zones } = loaderData;
  const submit = useSubmit();
  const navigation = useNavigation();
  const isSubmitting = navigation.state === "submitting";

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(zBuildingRequest) });

  useEffect(() => {
    if (navigation.state === "idle" && actionData?.error === null) {
      reset();
    }
  }, [navigation.state, actionData, reset]);

  return (
    <main className="mx-auto max-w-2xl p-6">
      <h1 className="text-2xl font-semibold">Buildings</h1>

      <form
        onSubmit={handleSubmit((values) =>
          submit(values, { method: "post", encType: "application/json" }),
        )}
        className="mt-6 grid gap-3"
        noValidate
      >
        <label className="grid gap-1">
          <span className="text-sm font-medium">Name</span>
          <input
            {...register("name")}
            className="rounded border border-border bg-background px-3 py-2 text-foreground"
          />
          {errors.name && (
            <span className="text-sm text-destructive">
              {errors.name.message}
            </span>
          )}
        </label>

        <label className="grid gap-1">
          <span className="text-sm font-medium">Address</span>
          <input
            {...register("address")}
            className="rounded border border-border bg-background px-3 py-2 text-foreground"
          />
          {errors.address && (
            <span className="text-sm text-destructive">
              {errors.address.message}
            </span>
          )}
        </label>

        <label className="grid gap-1">
          <span className="text-sm font-medium">Floors</span>
          <input
            type="number"
            {...register("floors", { valueAsNumber: true })}
            className="rounded border border-border bg-background px-3 py-2 text-foreground"
          />
          {errors.floors && (
            <span className="text-sm text-destructive">
              {errors.floors.message}
            </span>
          )}
        </label>

        <label className="grid gap-1">
          <span className="text-sm font-medium">Zone</span>
          <select
            {...register("zone", { valueAsNumber: true })}
            defaultValue=""
            className="rounded border border-border bg-background px-3 py-2 text-foreground"
          >
            <option value="" disabled>
              Pick a zone
            </option>
            {zones.map((zone) => (
              <option key={zone.id} value={zone.id}>
                {zone.name}
              </option>
            ))}
          </select>
          {errors.zone && (
            <span className="text-sm text-destructive">
              {errors.zone.message}
            </span>
          )}
        </label>

        {actionData?.error && (
          <p className="text-sm text-destructive">{actionData.error}</p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50"
        >
          {isSubmitting ? "Saving..." : "Add building"}
        </button>
      </form>

      {buildings.length === 0 ? (
        <p className="mt-8 text-muted-foreground">No buildings yet.</p>
      ) : (
        <ul className="mt-8 divide-y divide-border">
          {buildings.map((building) => (
            <li key={building.id} className="py-3">
              <p className="font-medium">{building.name}</p>
              <p className="text-sm text-muted-foreground">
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
