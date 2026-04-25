export type GlassSupport = "full" | "blur" | "none";

function detectSupport(): GlassSupport {
  if (typeof window === "undefined" || typeof CSS === "undefined") return "none";

  const supportsSvgFilter =
    CSS.supports?.("backdrop-filter", "url(#x) blur(1px)") ||
    CSS.supports?.("-webkit-backdrop-filter", "url(#x) blur(1px)");

  if (supportsSvgFilter) return "full";

  const supportsBlur =
    CSS.supports?.("backdrop-filter", "blur(4px)") ||
    CSS.supports?.("-webkit-backdrop-filter", "blur(4px)");

  if (supportsBlur) return "blur";
  return "none";
}

let cached: GlassSupport | null = null;

export function getGlassSupport(): GlassSupport {
  if (cached === null) cached = detectSupport();
  return cached;
}

export function prefersReducedMotion(): boolean {
  if (typeof window === "undefined" || !window.matchMedia) return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
