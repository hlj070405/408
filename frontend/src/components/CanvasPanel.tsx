import { useChatStore } from "../stores/chat";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { Sparkles } from "lucide-react";

const WELCOME_MD = `## 欢迎来到 Star Void ✨

我是你的 408 AI 助教。

### 我能做什么

- **真题解析** — 问我任意年份的 408 真题，我会检索并详细解答
- **概念辨析** — "TCP 和 UDP 的区别"、"进程和线程的关系"
- **知识串联** — "页表、TLB、多级页表之间是什么关系"
- **错题分析** — 分析你的薄弱知识点，给出针对性建议

### 试试这样问

> 帮我分析下 2024 年计网第 35 题

> 用表格对比 TCP 和 UDP

> 什么是虚拟内存？为什么需要它？

*在左侧输入框输入问题，我会在这里展示详细的分析内容。*
`;

export function CanvasPanel() {
  const canvas = useChatStore((s) => s.canvas);

  const content = canvas || WELCOME_MD;

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center gap-2 px-5 py-3 border-b border-white/10">
        <Sparkles size={16} className="text-purple-300" />
        <span className="text-xs text-white/50 font-medium tracking-wide uppercase">
          {canvas ? "AI 白板" : "快速开始"}
        </span>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto px-6 py-5 scrollbar-thin">
        <MarkdownRenderer content={content} />
      </div>
    </div>
  );
}
