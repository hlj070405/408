import { useState, useCallback, useRef, useEffect } from "react";
import { ChevronDown, ChevronRight, FileText, CheckCircle2, Eye, Loader2, PartyPopper, XCircle } from "lucide-react";
import confetti from "canvas-confetti";
import { useChatStore, genMsgId, type AgentCard } from "../stores/chat";
import { fetchQuestionDetail, fetchQuestionStatus, submitAnswer, type QuestionDetail, type QuestionUserStatus, type SubmitAnswerResponse } from "../lib/api";
import { useAuthStore } from "../stores/auth";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { streamChat } from "../lib/sse";

function notifyAIAnswerResult(questionId: number, userAnswer: string, isCorrect: boolean, correctAnswer: string) {
  const store = useChatStore.getState();
  if (store.isStreaming) return;

  const resultText = isCorrect
    ? `我回答了题目#${questionId}，选了${userAnswer}，回答正确！`
    : `我回答了题目#${questionId}，选了${userAnswer}，回答错误，正确答案是${correctAnswer}。`;

  const userMsg = { id: genMsgId(), role: "user" as const, content: resultText };
  store.addMessage(userMsg);

  const latestStore = useChatStore.getState();
  const apiMessages = [
    ...latestStore.messages
      .filter((m) => m.role === "user" || m.role === "assistant")
      .map((m) => ({ role: m.role, content: m.content })),
  ];

  streamChat(apiMessages, latestStore.conversationId, questionId);
}

function fireConfetti() {
  confetti({
    particleCount: 80,
    spread: 70,
    origin: { y: 0.6 },
    colors: ["#4ade80", "#22c55e", "#86efac", "#fbbf24", "#facc15"],
  });
  setTimeout(() => {
    confetti({
      particleCount: 40,
      angle: 60,
      spread: 55,
      origin: { x: 0, y: 0.6 },
      colors: ["#4ade80", "#22c55e", "#86efac"],
    });
    confetti({
      particleCount: 40,
      angle: 120,
      spread: 55,
      origin: { x: 1, y: 0.6 },
      colors: ["#4ade80", "#22c55e", "#86efac"],
    });
  }, 200);
}

interface Props {
  card: AgentCard;
}

export function CardRenderer({ card }: Props) {
  if (card.type === "question") return <QuestionCard card={card} />;
  if (card.type === "quiz") return <QuizCard card={card} />;
  if (card.type === "compare") return <CompareCard card={card} />;
  return null;
}

// ---------- 真题卡（需要按需拉详情）----------

function QuestionCard({ card }: { card: Extract<AgentCard, { type: "question" }> }) {
  const [expanded, setExpanded] = useState(false);
  const [detail, setDetail] = useState<QuestionDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<QuestionUserStatus | null>(null);
  const isLoggedIn = useAuthStore((s) => s.token !== null);

  useEffect(() => {
    if (!isLoggedIn) return;
    fetchQuestionStatus(card.question_id)
      .then(setStatus)
      .catch(() => {});
  }, [card.question_id, isLoggedIn]);

  const toggle = useCallback(async () => {
    const next = !expanded;
    setExpanded(next);
    if (next && !detail && !loading) {
      setLoading(true);
      setError(null);
      try {
        const d = await fetchQuestionDetail(card.question_id);
        setDetail(d);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    }
  }, [expanded, detail, loading, card.question_id]);

  return (
    <div className="rounded-xl border border-white/15 bg-white/5 overflow-hidden">
      <button
        onClick={toggle}
        className="w-full flex items-center gap-2 px-3 py-2 hover:bg-white/5 transition text-left"
      >
        {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        <FileText size={14} className="text-white/50" />
        <span className="text-xs text-white/70">
          {card.is_real_exam ? "真题" : "题目"}
          {card.year ? ` · ${card.year}` : ""}
          {card.subject ? ` · ${card.subject.toUpperCase()}` : ""}
          {` · #${card.question_id}`}
        </span>
        {status?.attempted && (
          <span
            className={`ml-auto text-[10px] px-1.5 py-0.5 rounded-full font-medium shrink-0 ${
              status.last_is_correct
                ? "bg-green-500/20 text-green-400 border border-green-400/30"
                : "bg-red-500/20 text-red-400 border border-red-400/30"
            }`}
          >
            {status.last_is_correct ? "✓ 已做" : "✗ 错过"}
          </span>
        )}
      </button>
      {expanded && (
        <div className="px-3 pb-3 pt-1 border-t border-white/10">
          {loading && <div className="text-xs text-white/40 py-2">加载中...</div>}
          {error && <div className="text-xs text-red-400 py-2">加载失败：{error}</div>}
          {detail && (
            <QuestionBody
              detail={detail}
              onAnswerSubmitted={(isCorrect) =>
                setStatus({ attempted: true, attempt_count: (status?.attempt_count ?? 0) + 1, last_is_correct: isCorrect })
              }
            />
          )}
        </div>
      )}
    </div>
  );
}

function QuestionBody({ detail, onAnswerSubmitted }: { detail: QuestionDetail; onAnswerSubmitted?: (isCorrect: boolean) => void }) {
  const isLoggedIn = useAuthStore((s) => s.token !== null);
  const [picked, setPicked] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitResult, setSubmitResult] = useState<SubmitAnswerResponse | null>(null);
  const [revealed, setRevealed] = useState(false);
  const confettiFired = useRef(false);
  const correct = (detail.answer || "").toUpperCase();

  const aiNotified = useRef(false);

  const handleSubmit = useCallback(async () => {
    if (!picked || submitted || submitting) return;
    setSubmitting(true);
    try {
      const res = await submitAnswer(detail.id, picked);
      setSubmitResult(res);
      setSubmitted(true);
      if (res.is_correct && !confettiFired.current) {
        confettiFired.current = true;
        fireConfetti();
      }
      onAnswerSubmitted?.(res.is_correct);
      if (!aiNotified.current) {
        aiNotified.current = true;
        notifyAIAnswerResult(detail.id, picked, res.is_correct, res.correct_answer);
      }
    } catch {
      // 未登录或其他错误，仍允许查看答案
      setSubmitted(true);
    } finally {
      setSubmitting(false);
    }
  }, [picked, submitted, submitting, detail.id]);

  return (
    <div className="space-y-2 text-sm text-white/85">
      <MarkdownRenderer content={detail.content} />
      {detail.images && detail.images.length > 0 && (
        <div className="space-y-2">
          {detail.images.map((url, i) => (
            <img
              key={i}
              src={url}
              alt={`题目配图 ${i + 1}`}
              className="max-w-full rounded-lg border border-white/10"
              loading="lazy"
            />
          ))}
        </div>
      )}
      {detail.options && (
        <div className="space-y-1">
          {Object.entries(detail.options).map(([k, v]) => {
            const isPicked = picked === k;
            const isCorrect = submitted && k === correct;
            const isWrong = submitted && isPicked && k !== correct;
            return (
              <button
                key={k}
                onClick={() => !submitted && setPicked(k)}
                disabled={submitted}
                className={`w-full text-left text-sm px-3 py-1.5 rounded-lg border transition ${
                  isCorrect
                    ? "bg-green-500/15 border-green-400/40 text-green-200"
                    : isWrong
                      ? "bg-red-500/15 border-red-400/40 text-red-200"
                      : isPicked
                        ? "bg-white/10 border-white/30"
                        : "bg-white/3 border-white/10 hover:bg-white/6"
                }`}
              >
                <span className="text-white/50 mr-2">{k}.</span>
                {v}
              </button>
            );
          })}
        </div>
      )}
      <div className="flex items-center gap-2 mt-2">
        {detail.options && (
          <button
            onClick={handleSubmit}
            disabled={!picked || submitted || submitting}
            className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs bg-white/8 hover:bg-white/12 border border-white/10 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {submitting ? <Loader2 size={12} className="animate-spin" /> : <CheckCircle2 size={12} />}
            {submitted ? "已提交" : "提交作答"}
          </button>
        )}
        {!isLoggedIn && !submitted && (
          <span className="text-[10px] text-white/30">登录后作答可记录到错题本</span>
        )}
        <button
          onClick={() => setRevealed((v) => !v)}
          className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs bg-white/8 hover:bg-white/12 border border-white/10"
        >
          <Eye size={12} /> {revealed ? "隐藏答案" : "查看答案/解析"}
        </button>
      </div>
      {submitted && submitResult && (
        <div
          className={`text-xs flex items-center gap-1.5 animate-fade-in ${
            submitResult.is_correct ? "text-green-400" : "text-red-400"
          }`}
        >
          {submitResult.is_correct ? (
            <>
              <PartyPopper size={14} className="shrink-0" />
              <span className="font-medium">太棒了，回答正确！</span>
            </>
          ) : (
            <>
              <XCircle size={14} className="shrink-0" />
              <span>
                回答错误，正确答案：
                <span className="text-green-400 font-medium">{submitResult.correct_answer}</span>
              </span>
            </>
          )}
        </div>
      )}
      {revealed && (
        <div className="mt-1 space-y-1">
          {detail.answer && (
            <div className="text-xs">
              <span className="text-white/50">答案：</span>
              <span className="text-green-400 font-medium">{detail.answer}</span>
            </div>
          )}
          {detail.explanation && (
            <div className="text-xs text-white/70">
              <div className="text-white/50 mb-1">解析：</div>
              <MarkdownRenderer content={detail.explanation} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ---------- 现编练习卡（数据齐全，无需再拉）----------

function QuizCard({ card }: { card: Extract<AgentCard, { type: "quiz" }> }) {
  const isLoggedIn = useAuthStore((s) => s.token !== null);
  const [picked, setPicked] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [submitResult, setSubmitResult] = useState<SubmitAnswerResponse | null>(null);
  const confettiFired = useRef(false);
  const correct = card.answer.toUpperCase();

  const aiNotified = useRef(false);

  const handleSubmit = useCallback(async () => {
    if (!picked || submitted || submitting) return;
    setSubmitting(true);
    try {
      const res = await submitAnswer(card.question_id, picked);
      setSubmitResult(res);
      if (res.is_correct && !confettiFired.current) {
        confettiFired.current = true;
        fireConfetti();
      }
      if (!aiNotified.current) {
        aiNotified.current = true;
        notifyAIAnswerResult(card.question_id, picked, res.is_correct, res.correct_answer);
      }
    } catch {
      // 未登录等，仍显示结果
    } finally {
      setSubmitting(false);
      setSubmitted(true);
    }
  }, [picked, submitted, submitting, card.question_id]);

  return (
    <div className="rounded-xl border border-white/15 bg-white/5 p-3 space-y-2">
      <div className="flex items-center gap-2 text-xs text-white/50">
        <FileText size={12} /> 练习题
        {card.subject ? ` · ${card.subject.toUpperCase()}` : ""}
      </div>
      <div className="text-sm text-white/90">
        <MarkdownRenderer content={card.stem} />
      </div>
      <div className="space-y-1">
        {Object.entries(card.options).map(([k, v]) => {
          const isPicked = picked === k;
          const isCorrect = submitted && k === correct;
          const isWrong = submitted && isPicked && k !== correct;
          return (
            <button
              key={k}
              onClick={() => !submitted && setPicked(k)}
              disabled={submitted}
              className={`w-full text-left text-sm px-3 py-1.5 rounded-lg border transition ${
                isCorrect
                  ? "bg-green-500/15 border-green-400/40 text-green-200"
                  : isWrong
                    ? "bg-red-500/15 border-red-400/40 text-red-200"
                    : isPicked
                      ? "bg-white/10 border-white/30"
                      : "bg-white/3 border-white/10 hover:bg-white/6"
              }`}
            >
              <span className="text-white/50 mr-2">{k}.</span>
              {v}
            </button>
          );
        })}
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={handleSubmit}
          disabled={!picked || submitted || submitting}
          className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs bg-white/8 hover:bg-white/12 border border-white/10 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {submitting ? <Loader2 size={12} className="animate-spin" /> : <CheckCircle2 size={12} />}
          {submitted ? "已提交" : "提交作答"}
        </button>
        {!isLoggedIn && !submitted && (
          <span className="text-[10px] text-white/30">登录后作答可记录到错题本</span>
        )}
      </div>
      {submitted && submitResult && (
        <div
          className={`text-xs flex items-center gap-1.5 animate-fade-in ${
            submitResult.is_correct ? "text-green-400" : "text-red-400"
          }`}
        >
          {submitResult.is_correct ? (
            <>
              <PartyPopper size={14} className="shrink-0" />
              <span className="font-medium">太棒了，回答正确！</span>
            </>
          ) : (
            <>
              <XCircle size={14} className="shrink-0" />
              <span>
                回答错误，正确答案：
                <span className="text-green-400 font-medium">{submitResult.correct_answer}</span>
              </span>
            </>
          )}
        </div>
      )}
      {submitted && card.explain && (
        <div className="text-xs text-white/70 pt-2 border-t border-white/10">
          <div className="text-white/50 mb-1">解析：</div>
          <MarkdownRenderer content={card.explain} />
        </div>
      )}
    </div>
  );
}

// ---------- 对比表格 ----------

function CompareCard({ card }: { card: Extract<AgentCard, { type: "compare" }> }) {
  // 防御：LLM 偶发会把 rows 传成对象 / 把 row 传成对象而非数组，
  // 如果不挡，整棵 React 树会崩塌成空白页。这里把任何非数组转成空数组，
  // 把非数组的 row 用 Object.values 兜底转换。
  const columns: unknown[] = Array.isArray(card.columns) ? card.columns : [];
  const rawRows: unknown[] = Array.isArray(card.rows) ? card.rows : [];
  const rows: unknown[][] = rawRows.map((row) => {
    if (Array.isArray(row)) return row;
    if (row && typeof row === "object") return Object.values(row);
    return [row];
  });

  if (columns.length === 0 && rows.length === 0) {
    return (
      <div className="rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs text-white/50">
        {card.title || "对比卡片"}（数据格式异常，已跳过渲染）
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-white/15 bg-white/5 overflow-hidden">
      {card.title && (
        <div className="px-3 py-2 text-xs text-white/70 border-b border-white/10 bg-white/3">
          {card.title}
        </div>
      )}
      <div className="overflow-x-auto">
        <table className="w-full text-xs text-white/85">
          <thead>
            <tr className="bg-white/5">
              {columns.map((c, i) => (
                <th key={i} className="px-3 py-2 text-left font-medium text-white/60 border-b border-white/10">
                  {String(c ?? "")}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i} className="border-b border-white/5 last:border-b-0">
                {row.map((cell, j) => (
                  <td key={j} className="px-3 py-2 align-top">
                    {cell == null
                      ? ""
                      : typeof cell === "object"
                      ? JSON.stringify(cell)
                      : String(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
