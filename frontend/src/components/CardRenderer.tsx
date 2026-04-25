import { useState, useCallback } from "react";
import { ChevronDown, ChevronRight, FileText, CheckCircle2, Eye } from "lucide-react";
import type { AgentCard } from "../stores/chat";
import { fetchQuestionDetail, type QuestionDetail } from "../lib/api";
import { MarkdownRenderer } from "./MarkdownRenderer";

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
      </button>
      {expanded && (
        <div className="px-3 pb-3 pt-1 border-t border-white/10">
          {loading && <div className="text-xs text-white/40 py-2">加载中...</div>}
          {error && <div className="text-xs text-red-400 py-2">加载失败：{error}</div>}
          {detail && <QuestionBody detail={detail} />}
        </div>
      )}
    </div>
  );
}

function QuestionBody({ detail }: { detail: QuestionDetail }) {
  const [revealed, setRevealed] = useState(false);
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
        <div className="space-y-1 pl-2">
          {Object.entries(detail.options).map(([k, v]) => (
            <div key={k}>
              <span className="text-white/50 mr-2">{k}.</span>
              <span>{v}</span>
            </div>
          ))}
        </div>
      )}
      <button
        onClick={() => setRevealed((v) => !v)}
        className="mt-2 inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs bg-white/8 hover:bg-white/12 border border-white/10"
      >
        <Eye size={12} /> {revealed ? "隐藏答案" : "查看答案/解析"}
      </button>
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
  const [picked, setPicked] = useState<string | null>(null);
  const [revealed, setRevealed] = useState(false);
  const correct = card.answer.toUpperCase();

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
          const isCorrect = revealed && k === correct;
          const isWrong = revealed && isPicked && k !== correct;
          return (
            <button
              key={k}
              onClick={() => !revealed && setPicked(k)}
              disabled={revealed}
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
      <button
        onClick={() => setRevealed(true)}
        disabled={!picked || revealed}
        className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs bg-white/8 hover:bg-white/12 border border-white/10 disabled:opacity-40 disabled:cursor-not-allowed"
      >
        <CheckCircle2 size={12} /> 提交作答
      </button>
      {revealed && card.explain && (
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
              {card.columns.map((c, i) => (
                <th key={i} className="px-3 py-2 text-left font-medium text-white/60 border-b border-white/10">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {card.rows.map((row, i) => (
              <tr key={i} className="border-b border-white/5 last:border-b-0">
                {row.map((cell, j) => (
                  <td key={j} className="px-3 py-2 align-top">{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
