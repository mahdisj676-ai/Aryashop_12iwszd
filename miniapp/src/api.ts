export interface MiniAppUser {
  id: number;
  username: string | null;
  first_name: string;
  language: string;
}
export interface ApiProfile {
  id: number;
  username: string | null;
  language: string;
  created_at: string;
}
interface AuthResponse {
  access_token: string;
  token_type: "Bearer";
  expires_in: number;
  user: MiniAppUser;
}
export async function authenticate(initData: string): Promise<{ token: string; user: MiniAppUser }> {
  const response = await fetch("/api/v1/auth/telegram", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ init_data: initData }),
  });
  if (!response.ok) throw new Error("Telegram authentication failed.");
  const result = (await response.json()) as AuthResponse;
  return { token: result.access_token, user: result.user };
}
export async function getProfile(token: string): Promise<ApiProfile> {
  const response = await fetch("/api/v1/me", { headers: { Authorization: "Bearer " + token } });
  if (!response.ok) throw new Error("Could not load your profile.");
  return (await response.json()) as ApiProfile;
}
