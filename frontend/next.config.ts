import type { NextConfig } from "next";

const apiUrl = process.env.API_URL ?? "http://127.0.0.1:8000";

/**
 * Next.js runtime and proxy configuration.
 *
 * Rewrites only `/api/v1/*` to FastAPI so `/api/auth/*` remains handled locally
 * by Better Auth inside the Next.js server.
 */
const nextConfig: NextConfig = {
  // Produces a minimal server bundle suitable for low-RAM Docker hosting.
  output: "standalone",
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiUrl}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;