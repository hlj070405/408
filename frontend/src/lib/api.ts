import { useAuthStore } from "../stores/auth";
import { useChatStore } from "../stores/chat";

const BASE = "/api/v1";

function authHeaders(): Record<string, string> {
  const token = useAuthStore.getState().token;
  if (!token) return {};
  return { Authorization: `Bearer ${token}` };
}

export async function apiFetch<T = unknown>(
  path: string,
  init?: RequestInit
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = body.detail;
    let msg: string;
    if (typeof detail === "string") {
      msg = detail;
    } else if (Array.isArray(detail)) {
      // FastAPI 校验错误：[{msg,loc,...}]
      msg = detail.map((d) => d?.msg || JSON.stringify(d)).join("; ");
    } else if (detail && typeof detail === "object") {
      msg = detail.msg || JSON.stringify(detail);
    } else {
      msg = `HTTP ${res.status}`;
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function login(username: string, password: string) {
  const data = await apiFetch<{ access_token: string; user_id: number }>(
    "/auth/login",
    {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }
  );
  useAuthStore.getState().setAuth(data.access_token, username, data.user_id);
  // 登录后同步积分余额
  fetchPointsMe().then((p) => useChatStore.getState().setPointsBalance(p.balance)).catch(() => {});
  return data;
}

export async function register(username: string, email: string, password: string) {
  return apiFetch<{ id: number; username: string }>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, email, password }),
  });
}

export async function fetchConversations(limit = 20) {
  return apiFetch<
    { id: number; title: string | null; session_key: string | null; created_at: string; updated_at: string }[]
  >(`/conversations?limit=${limit}`);
}

export async function fetchConversationDetail(id: number) {
  return apiFetch<{
    id: number;
    title: string | null;
    messages: { id: number; role: string; content: string; meta: Record<string, unknown> | null; created_at: string }[];
  }>(`/conversations/${id}`);
}

export async function deleteConversation(id: number) {
  await fetch(`${BASE}/conversations/${id}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
}

export interface QuestionDetail {
  id: number;
  subject: string | null;
  question_type: string | null;
  source: string | null;
  year: number | null;
  content: string;
  options: Record<string, string> | null;
  answer: string | null;
  explanation: string | null;
  score: number | null;
  images: string[];
}

export async function fetchQuestionDetail(id: number) {
  return apiFetch<QuestionDetail>(`/quiz/questions/${id}`);
}

export interface QuestionUserStatus {
  attempted: boolean;
  attempt_count: number;
  last_is_correct: boolean | null;
}

export async function fetchQuestionStatus(id: number) {
  return apiFetch<QuestionUserStatus>(`/quiz/questions/${id}/my-status`);
}

export async function submitAnswer(questionId: number, userAnswer: string, timeSpentSec?: number) {
  return apiFetch<SubmitAnswerResponse>("/quiz/submit", {
    method: "POST",
    body: JSON.stringify({
      question_id: questionId,
      user_answer: userAnswer,
      time_spent_sec: timeSpentSec ?? null,
    }),
  });
}

export interface SubmitAnswerResponse {
  is_correct: boolean;
  correct_answer: string;
  explanation: string | null;
}

export async function fetchHome() {
  return apiFetch<{
    greeting: string;
    profile_summary: string | null;
    recent_wrong_count: number;
    total_answered_7d: number;
    correct_rate_7d: number | null;
    points_balance: number;
  }>("/me/home");
}

export async function fetchPointsMe() {
  return apiFetch<{ balance: number; recent_ledger: { id: number; delta: number; reason: string; created_at: string }[] }>("/points/me");
}
