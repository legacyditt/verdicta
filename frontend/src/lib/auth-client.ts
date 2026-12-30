import { adminClient, jwtClient } from "better-auth/client/plugins";
import { createAuthClient } from "better-auth/react";

/**
 * Browser-safe Better Auth client for Verdicta.
 *
 * Uses relative requests against the active origin so cookies stay same-site
 * across localhost development and tunneled staging domains.
 */
export const authClient = createAuthClient({
  // Omitting baseURL keeps requests same-origin (important for HttpOnly cookies).
  plugins: [adminClient(), jwtClient()],
});

export const { signIn, signUp, signOut, useSession } = authClient;