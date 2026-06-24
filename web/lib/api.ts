const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * Auth-aware fetch wrapper.
 * - Attaches `Authorization: Bearer <token>` from localStorage when a token exists.
 * - localStorage is guarded against SSR with `typeof window !== "undefined"`.
 * - Returns the raw Response so callers can branch on status codes.
 */
export async function authFetch(
    path: string,
    init: RequestInit = {}
): Promise<Response> {
    const token =
        typeof window !== "undefined"
            ? localStorage.getItem("access_token")
            : null;

    const headers = new Headers(init.headers);
    headers.set("Content-Type", "application/json");
    if (token) headers.set("Authorization", `Bearer ${token}`);

    return fetch(`${API_BASE}${path}`, { ...init, headers });
}