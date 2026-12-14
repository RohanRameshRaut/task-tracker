import type { Status, Task, TaskInput } from "./types";

const API_BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");
let accessToken: string | null = null;
export function setAccessToken(token: string | null) { accessToken = token; }

export class ApiError extends Error {
  constructor(message: string, public details: { field: string; message: string }[] = []) { super(message); }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}), ...init?.headers },
    });
  } catch { throw new ApiError("Can't reach the server. Is the backend running?"); }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const err=body?.error;
    throw new ApiError(err?.message ?? `Request failed (${res.status})`,err?.details ?? []);
  }
  return body as T;
}

export interface ListParams { status?: Status; sortBy?: "dueDate" | "priority"; order?: "asc" | "desc"; q?: string; limit?: number; offset?: number; }
export interface Page<T> { items: T[]; total: number; limit: number; offset: number; }
export interface AuthResponse { accessToken: string; tokenType: "bearer"; user: { id: number; email: string }; }

export const api = {
  login: (email: string,password: string) => request<AuthResponse>("/auth/login",{method:"POST",body:JSON.stringify({email,password})}),
  register: (email: string,password: string) => request<AuthResponse>("/auth/register",{method:"POST",body:JSON.stringify({email,password})}),
  me: () => request<{id:number;email:string}>("/auth/me"),
  list(params: ListParams = {}) {
    const q=new URLSearchParams();
    Object.entries(params).forEach(([k,v]) => { if(v !== undefined && v !== "") q.set(k,String(v)); });
    const qs=q.toString();
    return request<Page<Task>>(`/tasks${qs ? `?${qs}` : ""}`);
  },
  create: (input: TaskInput) => request<Task>("/tasks",{method:"POST",body:JSON.stringify(input)}),
  update: (id:number,changes:Partial<TaskInput>) => request<Task>(`/tasks/${id}`,{method:"PATCH",body:JSON.stringify(changes)}),
  remove: (id:number) => request<void>(`/tasks/${id}`,{method:"DELETE"}),
};
