import { defineConfig } from "@neon/config/v1";

export default defineConfig({
  // FastAPI and Alembic both read this file after the root .env.
  envFiles: [".env.local"],
  // Twiggy Genie handles authentication in FastAPI.
  auth: false,
  branch: (branch) => {
    // Keep Neon's seven-day expiry only for newly created preview branches.
    if (branch.isDefault || branch.exists) return {};
    return { ttl: "7d" };
  },
});
