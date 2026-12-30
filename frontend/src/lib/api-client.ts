import { authClient } from "@/lib/auth-client";

/**
 * Typed error raised when a FastAPI request returns a non-2xx HTTP status.
 */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  /** Whether to attach a Better Auth Bearer JWT (default: `true`). */
  auth?: boolean;
  /** JSON payload or `FormData` instance (for PDF/DOCX uploads). */
  body?: unknown;
}

/**
 * Sends a typed HTTP request to FastAPI via Next.js `/api/v1/*` rewrites.
 *
 * @param path - Endpoint path starting with `/` (e.g., `/knowledge/keadaan`).
 * @param options - Optional method, body, headers, and auth toggle.
 * @returns Parsed JSON response body, or `undefined` for HTTP `204 No Content`.
 * @throws {ApiError} When the token cannot be retrieved or the API returns non-2xx.
 */
export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { auth = true, body, headers: customHeaders, ...rest } = options;
  const headers = new Headers(customHeaders);

  if (auth) {
    const { data, error } = await authClient.token();
    if (error || !data?.token) {
      throw new ApiError(401, "Sesi login tidak valid. Silakan masuk kembali.");
    }
    headers.set("Authorization", `Bearer ${data.token}`);
  }

  let serializedBody: BodyInit | undefined;
  if (body instanceof FormData) {
    // Let the browser set multipart Content-Type with its boundary automatically.
    serializedBody = body;
  } else if (body !== undefined) {
    headers.set("Content-Type", "application/json");
    serializedBody = JSON.stringify(body);
  }

  const response = await fetch(`/api/v1${path}`, {
    ...rest,
    headers,
    body: serializedBody,
  });

  if (!response.ok) {
    let message = `Permintaan gagal (HTTP ${response.status}).`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (typeof payload.detail === "string" && payload.detail.trim()) {
        message = payload.detail;
      }
    } catch {
      // Keep fallback message when the error response body is not JSON.
    }
    throw new ApiError(response.status, message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}