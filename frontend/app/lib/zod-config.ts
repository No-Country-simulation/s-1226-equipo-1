import * as z from "zod";

// Friendly default messages for every zod schema in the app, including the
// ones generated from the OpenAPI contract (app/shared/api/zod/zod.gen.ts).
z.config({
  customError: (issue) => {
    if (issue.code === "invalid_type") {
      return issue.expected === "int" ? "Whole numbers only" : "Required";
    }
    if (issue.code === "too_small") {
      if (issue.origin === "string") {
        return issue.minimum === 1
          ? "Required"
          : `Min ${issue.minimum} characters`;
      }
      return `Must be at least ${issue.minimum}`;
    }
    if (issue.code === "too_big") {
      return issue.origin === "string"
        ? `Max ${issue.maximum} characters`
        : `Must be at most ${issue.maximum}`;
    }
  },
});
