const API_URL = process.env.NEXT_PUBLIC_API_URL;

if (!API_URL) {
  throw new Error("Backend API URL is not configured.");
}

export async function apiRequest(
  endpoint: string,
  options: RequestInit = {},
  workspaceToken?: string
) {
  // Prepare request headers.
  const headers = new Headers(options.headers);

  // Attach the active conversation's workspace token.
  if (workspaceToken) {
    headers.set("X-Workspace-Token", workspaceToken);
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers,
    credentials: "include",
  });

  // Handle API errors.
  if (!response.ok) {
    const errorData = await response.json().catch(() => null);

    throw new Error(
      errorData?.detail || "Something went wrong. Please try again."
    );
  }

  return response.json();
}