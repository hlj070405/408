/**
 * KaTeX auto-render 辅助。依赖 index.html 中引入的 CDN 脚本。
 * 对元素内部的 $...$、$$...$$ 自动渲染。
 */
declare global {
  interface Window {
    renderMathInElement?: (el: HTMLElement, options?: unknown) => void
  }
}

export function renderMath(el: HTMLElement | null | undefined): void {
  if (!el) return
  const run = () => {
    if (typeof window.renderMathInElement === 'function') {
      try {
        window.renderMathInElement(el, {
          delimiters: [
            { left: '$$', right: '$$', display: true },
            { left: '$', right: '$', display: false },
          ],
          throwOnError: false,
        })
      } catch {
        /* ignore */
      }
    } else {
      // CDN 还未加载，轮询 3 次
      setTimeout(run, 200)
    }
  }
  run()
}
