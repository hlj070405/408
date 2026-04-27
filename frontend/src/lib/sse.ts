import { useAuthStore } from "../stores/auth";
import { useChatStore, genMsgId, type ChatMessage, type AgentCard } from "../stores/chat";

const BASE = "/api/v1";

interface SSECallbacks {
  onToken?: (text: string) => void;
  onCanvas?: (md: string) => void;
  onToolStart?: (name: string, args: Record<string, unknown>) => void;
  onToolEnd?: (name: string, output: string) => void;
  onEnd?: () => void;
  onError?: (err: Error) => void;
}

export async function streamChat(
  messages: { role: string; content: string }[],
  conversationId: number | null,
  questionId: number | null = null,
  callbacks: SSECallbacks = {}
) {
  const token = useAuthStore.getState().token;
  const store = useChatStore.getState();

  const assistantMsg: ChatMessage = {
    id: genMsgId(),
    role: "assistant",
    content: "",
    isStreaming: true,
    toolCalls: [],
  };
  store.addMessage(assistantMsg);
  store.setStreaming(true);

  try {
    const res = await fetch(`${BASE}/agent/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        messages,
        conversation_id: conversationId,
        question_id: questionId,
      }),
    });

    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `HTTP ${res.status}`);
    }

    const reader = res.body?.getReader();
    if (!reader) throw new Error("No response body");

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const raw = line.slice(6).trim();
        if (!raw || raw === "[DONE]") continue;

        try {
          const evt = JSON.parse(raw);
          const s = useChatStore.getState();

          switch (evt.type) {
            case "token":
              s.appendToLastAssistant(evt.text || "");
              callbacks.onToken?.(evt.text || "");
              break;
            case "reasoning":
              s.appendReasoningToLastAssistant(evt.text || "");
              break;
            case "tool_call_start":
              callbacks.onToolStart?.(evt.name, evt.args);
              break;
            case "tool_call_end":
              callbacks.onToolEnd?.(evt.name, evt.output);
              break;
            case "canvas":
              s.setCanvas(evt.markdown || null);
              // 把本次 canvas 更新挂到当前 assistant 消息上，用于在对话流里显示提示片
              s.updateLastAssistant({ canvas: evt.markdown || null });
              callbacks.onCanvas?.(evt.markdown || "");
              break;
            case "card":
              console.log("[sse] card event received:", evt.card);
              if (evt.card) s.addCardToLastAssistant(evt.card as AgentCard);
              break;
            case "points":
              if (evt.delta) s.addPoints(evt.delta);
              break;
            case "conversation_id":
              s.setConversationId(evt.id);
              break;
            case "end":
              callbacks.onEnd?.();
              break;
          }
        } catch {
          // ignore malformed JSON lines
        }
      }
    }
  } catch (err) {
    const error = err instanceof Error ? err : new Error(String(err));
    useChatStore.getState().updateLastAssistant({
      content: `请求失败：${error.message}`,
    });
    callbacks.onError?.(error);
  } finally {
    const s = useChatStore.getState();
    s.updateLastAssistant({ isStreaming: false });
    s.setStreaming(false);
  }
}
