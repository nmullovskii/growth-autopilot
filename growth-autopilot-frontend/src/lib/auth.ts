export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("ga_access_token");
}

export function setStoredToken(token: string): void {
  localStorage.setItem("ga_access_token", token);
}

export function clearStoredToken(): void {
  localStorage.removeItem("ga_access_token");
  localStorage.removeItem("ga_role");
  localStorage.removeItem("ga_tenant_id");
}

export function setStoredRole(role: string): void {
  localStorage.setItem("ga_role", role);
}

export function getStoredRole(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("ga_role");
}

export function setStoredTenantId(id: string): void {
  localStorage.setItem("ga_tenant_id", id);
}

export function getStoredTenantId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("ga_tenant_id");
}
