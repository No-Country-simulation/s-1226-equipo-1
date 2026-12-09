import { useEffect, useState } from "react";
import { getHealth, type HealthResponse } from "@ediflow/api-client";

import "./App.css";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

type HealthState =
  | { kind: "loading" }
  | { kind: "ok"; data: HealthResponse }
  | { kind: "error"; message: string };

export default function App() {
  const [health, setHealth] = useState<HealthState>({ kind: "loading" });

  useEffect(() => {
    getHealth(apiBaseUrl)
      .then((data) => setHealth({ kind: "ok", data }))
      .catch((error: unknown) =>
        setHealth({
          kind: "error",
          message: error instanceof Error ? error.message : "Error desconocido",
        }),
      );
  }, []);

  return (
    <main className="app">
      <header>
        <h1>Ediflow</h1>
        <p className="subtitle">Gestión operativa de edificios</p>
      </header>

      <section className="card">
        <h2>Estado de la conexión</h2>
        {health.kind === "loading" && <p>Consultando la API…</p>}
        {health.kind === "ok" && (
          <p className="ok">
            API {health.data.status} · Base de datos {health.data.database}
          </p>
        )}
        {health.kind === "error" && (
          <p className="error">No se pudo conectar: {health.message}</p>
        )}
        <p className="hint">API en {apiBaseUrl}</p>
      </section>
    </main>
  );
}
