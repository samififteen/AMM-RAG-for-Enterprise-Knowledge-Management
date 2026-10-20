/**
 * Typed API client for the AMM-RAG backend. One function per endpoint,
 * all reading the bearer token from the caller — no hidden global
 * state here, that lives in lib/auth-context.tsx.
 */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    return JSON.stringify(body.detail ?? body);
  } catch {
    return res.statusText;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { token?: string | null } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: {
        ...(headers ?? {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new ApiError(
        0,
        `Cannot reach the API at ${API_BASE_URL}. Make sure the backend is running and NEXT_PUBLIC_API_BASE_URL points to it.`
      );
    }
    throw error;
  }
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ---- Auth ----

export interface RoleRead {
  id: string;
  name: string;
}

export interface UserRead {
  id: string;
  email: string;
  full_name: string;
  department: string | null;
  role: RoleRead;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserRead;
}

export function register(payload: {
  email: string;
  password: string;
  full_name: string;
  department?: string;
}): Promise<TokenResponse> {
  return request("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function login(email: string, password: string): Promise<TokenResponse> {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);
  return request("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form.toString(),
  });
}

export function fetchMe(token: string): Promise<UserRead> {
  return request("/api/auth/me", { token });
}

// ---- Documents ----

export interface DocumentRead {
  id: string;
  file_name: string;
  file_type: string;
  modality: string | null;
  status: "UPLOADED" | "PROCESSING" | "COMPLETED" | "FAILED";
  /** 0-100 ingestion progress reported by the backend pipeline. */
  processing_progress: number;
  /** Current pipeline stage label, e.g. "Generating embeddings". */
  processing_stage: string | null;
  error_message: string | null;
  processing_notes: string | null;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentChunkRead {
  id: string;
  document_id: string;
  content: string;
  modality: string;
  page_number: number | null;
  section: string | null;
  slide_number: number | null;
  sheet_name: string | null;
  cell_range: string | null;
  has_embedding: boolean;
  embedding_model: string | null;
  created_at: string;
}

export function listDocuments(token: string): Promise<DocumentRead[]> {
  return request("/api/documents", { token });
}

export function uploadDocument(
  token: string,
  file: File,
  onProgress?: (percent: number) => void
): Promise<DocumentRead> {
  // XHR rather than fetch: fetch has no upload-progress events, and for
  // a 50 MB PDF on a slow link the difference between a moving % and a
  // bare spinner is exactly what decides whether the user trusts the
  // upload is alive.
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/api/documents/upload`);
    xhr.setRequestHeader("Authorization", `Bearer ${token}`);

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText) as DocumentRead);
        } catch {
          reject(new ApiError(xhr.status, "The API returned an unreadable response."));
        }
        return;
      }
      let detail = xhr.statusText || `HTTP ${xhr.status}`;
      try {
        const body = JSON.parse(xhr.responseText);
        if (typeof body.detail === "string") detail = body.detail;
      } catch {
        // keep statusText
      }
      reject(new ApiError(xhr.status, detail));
    };
    xhr.onerror = () => {
      reject(
        new ApiError(
          0,
          `Cannot reach the API at ${API_BASE_URL}. Make sure the backend is running and NEXT_PUBLIC_API_BASE_URL points to it.`
        )
      );
    };
    xhr.ontimeout = () => reject(new ApiError(0, "The upload timed out."));

    const form = new FormData();
    form.set("file", file);
    xhr.send(form);
  });
}

export function getDocument(token: string, id: string): Promise<DocumentRead> {
  return request(`/api/documents/${id}`, { token });
}

export function deleteDocument(token: string, id: string): Promise<void> {
  return request(`/api/documents/${id}`, { method: "DELETE", token });
}

export function reindexDocument(token: string, id: string): Promise<DocumentRead> {
  return request(`/api/documents/${id}/reindex`, { method: "POST", token });
}

export function listDocumentChunks(token: string, id: string): Promise<DocumentChunkRead[]> {
  return request(`/api/documents/${id}/chunks`, { token });
}

// ---- Chat ----

export interface CitationRead {
  number: number;
  chunk_id: string;
  document_id: string;
  file_name: string;
  score: number;
  page_number: number | null;
  section: string | null;
  slide_number: number | null;
  sheet_name: string | null;
  cell_range: string | null;
}

export interface MessageRead {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations: CitationRead[] | null;
  pipeline: string | null;
  confidence_score: number | null;
  created_at: string;
}

export interface ExplanationRead {
  confidence_score: number;
  evidence_quality: "high" | "medium" | "low";
  verification_reason: string;
  retrieval_strategy: string;
  retrieval_attempts: number;
  modalities_searched: string[];
  num_supporting_sources: number;
  distinct_documents: number;
  contradictions: string[];
  intent: string | null;
}

export interface AgentTraceStepRead {
  agent: string;
  status: string;
  latency_ms: number;
  summary: string;
}

export interface ChatQueryResponse {
  conversation_id: string;
  message: MessageRead;
  latency_ms: number;
  pipeline: string;
  explanation: ExplanationRead | null;
  agent_trace: AgentTraceStepRead[] | null;
}

export interface ConversationRead {
  id: string;
  title: string | null;
  created_at: string;
}

export interface ConversationDetailRead extends ConversationRead {
  messages: MessageRead[];
}

/**
 * Asks the backend LLM (Ollama + llama model by default) to explain a
 * stored answer — the chat's "Explain" button. Falls back server-side
 * to a labelled structural explanation when no model is reachable, so
 * this resolves 200 in that case too (check `fallback`).
 */
export interface MessageExplanationRead {
  message_id: string;
  explanation: string;
  model: string | null;
  fallback: boolean;
}

export function explainMessage(token: string, messageId: string): Promise<MessageExplanationRead> {
  return request(`/api/chat/messages/${messageId}/explain`, { method: "POST", token });
}

export function sendChatQuery(
  token: string,
  payload: { query: string; conversation_id?: string | null; pipeline?: "amm_rag" | "baseline"; top_k?: number }
): Promise<ChatQueryResponse> {
  return request("/api/chat/query", {
    method: "POST",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function listConversations(token: string): Promise<ConversationRead[]> {
  return request("/api/chat/conversations", { token });
}

export function getConversation(token: string, id: string): Promise<ConversationDetailRead> {
  return request(`/api/chat/conversations/${id}`, { token });
}

export function deleteConversation(token: string, id: string): Promise<void> {
  return request(`/api/chat/conversations/${id}`, { method: "DELETE", token });
}

// ---- Document permissions (admin) ----

export interface DocumentPermissionRead {
  id: string;
  document_id: string;
  role: string;
}

export function listDocumentPermissions(token: string, documentId: string): Promise<DocumentPermissionRead[]> {
  return request(`/api/documents/${documentId}/permissions`, { token });
}

export function grantDocumentPermission(
  token: string,
  documentId: string,
  role: string
): Promise<DocumentPermissionRead> {
  return request(`/api/documents/${documentId}/permissions`, {
    method: "POST",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role }),
  });
}

export function revokeDocumentPermission(token: string, documentId: string, permissionId: string): Promise<void> {
  return request(`/api/documents/${documentId}/permissions/${permissionId}`, { method: "DELETE", token });
}

// ---- Admin ----

export interface AdminRoleRead {
  id: string;
  name: string;
  description: string | null;
}

export interface AdminUserRead {
  id: string;
  email: string;
  full_name: string;
  department: string | null;
  role: AdminRoleRead;
  is_active: boolean;
  created_at: string;
}

export function listAdminUsers(token: string): Promise<AdminUserRead[]> {
  return request("/api/admin/users", { token });
}

export function listAdminRoles(token: string): Promise<AdminRoleRead[]> {
  return request("/api/admin/roles", { token });
}

export function changeUserRole(token: string, userId: string, role: string): Promise<AdminUserRead> {
  return request(`/api/admin/users/${userId}/role`, {
    method: "PATCH",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role }),
  });
}

export interface DocumentCountRead {
  document_id: string;
  file_name: string;
  count: number;
}

export interface ModalityCountRead {
  modality: string;
  count: number;
}

export interface AgentStatRead {
  agent_name: string;
  avg_latency_ms: number;
  completed_count: number;
  failed_count: number;
}

export interface AdminStatsRead {
  total_documents: number;
  total_users: number;
  total_queries: number;
  average_confidence: number | null;
  low_confidence_queries: number;
  failed_ingestion_jobs: number;
  document_status_breakdown: Record<string, number>;
  most_queried_documents: DocumentCountRead[];
  most_used_modalities: ModalityCountRead[];
  agent_execution_stats: AgentStatRead[];
}

export function getAdminStats(token: string): Promise<AdminStatsRead> {
  return request("/api/admin/stats", { token });
}

// ---- Health ----

export interface HealthResponse {
  status: string;
  app: string;
  env: string;
}

export async function getHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new ApiError(res.status, "Health check failed");
  return res.json();
}
