import { betterAuth } from "better-auth";
import { admin, jwt } from "better-auth/plugins";
import { Pool } from "pg";

const baseUrl = process.env.BETTER_AUTH_URL ?? "http://localhost:3000";

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
});

/**
 * Shared Better Auth server instance for Verdicta (Next.js BFF).
 *
 * Uses PostgreSQL on `asus-server` for account/session storage and exposes
 * asymmetric JWKS keys so FastAPI can verify Bearer JWTs statelessly.
 */
export const auth = betterAuth({
  database: pool,
  baseURL: baseUrl,
  secret: process.env.BETTER_AUTH_SECRET,
  emailAndPassword: {
    enabled: true,
    // Disabled during local/thesis dev because no SMTP mail server is configured.
    requireEmailVerification: false,
  },
  plugins: [
    admin({
      defaultRole: "user",
    }),
    jwt({
      jwt: {
        // Must match BETTER_AUTH_URL in backend/app/core/config.py for claim verification.
        issuer: baseUrl,
        audience: baseUrl,
        expirationTime: "1h",
        definePayload: ({ user }) => ({
          email: user.email,
          role: user.role ?? "user",
        }),
      },
    }),
  ],
});

/** Inferred server session type returned by `auth.api.getSession()`. */
export type ServerSession = typeof auth.$Infer.Session;