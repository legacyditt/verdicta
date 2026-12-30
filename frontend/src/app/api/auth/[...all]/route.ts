import { toNextJsHandler } from "better-auth/next-js";

import { auth } from "@/lib/auth";

/**
 * Catch-all Next.js App Router handler delegating `/api/auth/*` requests
 * (sign-in, sign-up, sign-out, session, token, and JWKS) to Better Auth.
 */
export const { GET, POST } = toNextJsHandler(auth);