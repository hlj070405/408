import { forwardRef, type HTMLAttributes, type ReactNode } from "react";
import { LiquidGlass } from "../LiquidGlass";
import { getGlassSupport } from "./detect";

export interface GlassPanelProps extends HTMLAttributes<HTMLDivElement> {
  radius?: number;
  bezel?: number;
  centerBlur?: number;
  chromaticAberration?: boolean;
  width?: number;
  height?: number;
  children?: ReactNode;
}

export const GlassPanel = forwardRef<HTMLDivElement, GlassPanelProps>(
  function GlassPanel(
    { radius = 24, bezel = 12, centerBlur = 10, chromaticAberration = false, width, height, children, style, ...rest },
    ref
  ) {
    const support = getGlassSupport();

    if (support === "none") {
      return (
        <div ref={ref} {...rest} style={{
          position: "relative", width: width ?? "100%", height: height ?? "100%",
          borderRadius: radius, background: "rgba(255,255,255,0.12)",
          border: "1px solid rgba(255,255,255,0.25)", boxShadow: "0 8px 32px rgba(0,0,0,0.18)", ...style,
        }}>
          {children}
        </div>
      );
    }

    if (support === "blur") {
      return (
        <div ref={ref} {...rest} style={{
          position: "relative", width: width ?? "100%", height: height ?? "100%",
          borderRadius: radius, background: "rgba(255,255,255,0.06)",
          backdropFilter: `blur(${centerBlur || 12}px) saturate(1.3)`,
          WebkitBackdropFilter: `blur(${centerBlur || 12}px) saturate(1.3)`,
          border: "1px solid rgba(255,255,255,0.45)",
          boxShadow: "0 0 0 1px rgba(180,210,255,0.25), 0 0 10px rgba(130,180,255,0.2), 0 8px 32px rgba(20,30,60,0.22)",
          ...style,
        }}>
          {children}
        </div>
      );
    }

    return (
      <LiquidGlass width={width} height={height} radius={radius} bezel={bezel}
        centerBlur={centerBlur} centerBlurRadius={1} chromaticAberration={chromaticAberration} style={style}>
        <div {...rest} ref={ref} style={{ width: "100%", height: "100%" }}>
          {children}
        </div>
      </LiquidGlass>
    );
  }
);
