import { Link } from "react-router";

import type { Route } from "./+types/home";

export function meta({}: Route.MetaArgs) {
  return [{ title: "Ediflow" }];
}

export default function Home() {
  return (
    <main className="container mx-auto max-w-xl p-6">
      <h1 className="text-3xl font-bold">Ediflow</h1>
      <Link to="/buildings" className="underline">
        Go to buildings
      </Link>
    </main>
  );
}
