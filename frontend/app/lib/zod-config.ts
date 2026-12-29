import * as z from "zod";
import { es } from "zod/locales";

// Spanish default messages for every zod schema in the app, including the
// ones generated from the OpenAPI contract (app/shared/api/zod/zod.gen.ts).
z.config(es());
