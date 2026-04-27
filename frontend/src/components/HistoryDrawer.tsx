import { useEffect, useState } from "react";
import { X, Plus, Trash2, MessageSquare } from "lucide-react";
import { GlassPanel, GlassButton } from "../glass";
import { useChatStore, type ConversationBrief, type AgentCard } from "../stores/chat";
import { fetchConversations, fetchConversationDetail, deleteConversation } from "../lib/api";

// 从历史消息的 meta.tool_calls 重建前端卡片
function rebuildCards(toolCalls: Array<{ name: string; args: Record<string, unknown> }>): {
  cards: AgentCard[];
  canvas: string | null;
} {
  const cards: AgentCard[] = [];
  let canvas: string | null = null;
  for (const tc of toolCalls) {
    const args = tc.args || {};
    if (tc.name === "update_canvas") {
      canvas = (args.markdown as string) ?? canvas;
    } else if (tc.name === "show_question_card") {
      // args.question_id 可能是 "2025/39"（年/题号）、"201543"（拼接）或纯数字
      // 优先尝试纯数字解析；年/题号格式无法在前端解析时设为 0 并在展开时显示错误
      const rawId = args.question_id;
      const numId = typeof rawId === "number" ? rawId
        : typeof rawId === "string" && /^\d+$/.test(String(rawId)) ? Number(rawId)
        : 0;
      cards.push({
        type: "question",
        question_id: numId,
        // 历史里没存 year/subject/is_real_exam，展开时会拉详情补全
        is_real_exam: false,
        subject: null,
        year: null,
      });
    } else if (tc.name === "show_quiz_card") {
      const optsList = (args.options as string[]) || [];
      const optsDict: Record<string, string> = {};
      optsList.slice(0, 4).forEach((opt, i) => {
        const letter = String.fromCharCode(65 + i);
        let text = String(opt);
        for (const prefix of [`${letter}.`, `${letter}．`, `${letter}、`, `${letter}:`, `${letter} `]) {
          if (text.startsWith(prefix)) {
            text = text.slice(prefix.length).trim();
            break;
          }
        }
        optsDict[letter] = text;
      });
      cards.push({
        type: "quiz",
        question_id: typeof args.question_id === "number" ? args.question_id : Number(args.question_id) || 0,
        is_real_exam: false,
        stem: String(args.stem || ""),
        options: optsDict,
        answer: String(args.answer || "A").toUpperCase(),
        explain: String(args.explain || ""),
        subject: (args.subject as string) ?? null,
      });
    } else if (tc.name === "show_compare_card") {
      cards.push({
        type: "compare",
        title: String(args.title || ""),
        columns: (args.columns as string[]) || [],
        rows: (args.rows as string[][]) || [],
      });
    }
  }
  return { cards, canvas };
}

interface Props {
  open: boolean;
  onClose: () => void;
}

export function HistoryDrawer({ open, onClose }: Props) {
  const conversations = useChatStore((s) => s.conversations);
  const setConversations = useChatStore((s) => s.setConversations);
  const currentId = useChatStore((s) => s.conversationId);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (open) {
      setLoading(true);
      fetchConversations()
        .then((list) => setConversations(list))
        .catch(() => {})
        .finally(() => setLoading(false));
    }
  }, [open, setConversations]);

  const handleSelect = async (conv: ConversationBrief) => {
    try {
      const detail = await fetchConversationDetail(conv.id);
      const store = useChatStore.getState();
      store.clearMessages();
      store.setConversationId(detail.id);

      let lastCanvas: string | null = null;

      for (const m of detail.messages) {
        // 跳过幕后工具/系统消息
        if (m.role === "tool" || m.role === "system") continue;

        if (m.role === "user") {
          store.addMessage({ id: `hist_${m.id}`, role: "user", content: m.content });
          continue;
        }

        // assistant
        const meta = m.meta as {
          tool_calls?: Array<{ name: string; args: Record<string, unknown> }>;
          reasoning?: string;
        } | null;
        const toolCalls = meta?.tool_calls;
        const reasoning = meta?.reasoning;
        const { cards, canvas: msgCanvas } = toolCalls
          ? rebuildCards(toolCalls)
          : { cards: [] as AgentCard[], canvas: null };

        if (msgCanvas !== null) lastCanvas = msgCanvas;

        // 跳过纯工具调用中间消息（既无文本也无用户可见卡片/白板）
        if (!m.content && cards.length === 0 && msgCanvas === null) continue;

        store.addMessage({
          id: `hist_${m.id}`,
          role: "assistant",
          content: m.content,
          reasoning: reasoning || undefined,
          cards: cards.length ? cards : undefined,
          canvas: msgCanvas,
        });
      }

      store.setCanvas(lastCanvas);
      onClose();
    } catch {
      // ignore
    }
  };

  const handleDelete = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    await deleteConversation(id);
    setConversations(conversations.filter((c) => c.id !== id));
    if (currentId === id) {
      useChatStore.getState().newChat();
    }
  };

  const handleNewChat = () => {
    useChatStore.getState().newChat();
    onClose();
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[90] flex items-end justify-start p-4">
      <div className="absolute inset-0 bg-black/20" onClick={onClose} />
      <div className="relative z-10 w-72 max-h-[70vh]">
        <GlassPanel radius={20} bezel={10} centerBlur={12}>
          <div className="flex flex-col max-h-[70vh]">
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-white/10">
              <span className="text-white text-sm font-medium">对话历史</span>
              <div className="flex items-center gap-1">
                <GlassButton size="sm" shape="rounded" onClick={handleNewChat}>
                  <Plus size={14} />
                </GlassButton>
                <button onClick={onClose} className="text-white/40 hover:text-white/70 p-1">
                  <X size={16} />
                </button>
              </div>
            </div>

            {/* List */}
            <div className="flex-1 overflow-y-auto p-2 space-y-1">
              {loading && (
                <p className="text-white/30 text-xs text-center py-4">加载中...</p>
              )}
              {!loading && conversations.length === 0 && (
                <p className="text-white/30 text-xs text-center py-4">暂无对话</p>
              )}
              {conversations.map((conv) => (
                <div
                  key={conv.id}
                  onClick={() => handleSelect(conv)}
                  className={`group flex items-center gap-2 px-3 py-2 rounded-xl cursor-pointer transition ${
                    currentId === conv.id
                      ? "bg-white/15 text-white"
                      : "text-white/60 hover:bg-white/8 hover:text-white/80"
                  }`}
                >
                  <MessageSquare size={14} className="shrink-0" />
                  <span className="flex-1 text-xs truncate">
                    {conv.title || "未命名对话"}
                  </span>
                  <button
                    onClick={(e) => handleDelete(conv.id, e)}
                    className="opacity-0 group-hover:opacity-100 text-white/30 hover:text-red-400 transition p-0.5"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}
