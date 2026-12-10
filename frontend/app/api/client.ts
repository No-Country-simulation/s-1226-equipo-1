import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

// Every request path, parameter and response below is checked against
// openapi.json, which Django generates. Regenerate with `npm run gen:api`.
export const api = createClient<paths>({
  baseUrl: import.meta.env.VITE_API_URL ?? "http://localhost:8000",
});

export type Building = components["schemas"]["Building"];
