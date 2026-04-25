import { useEffect, useId, useMemo, useRef, useState, type CSSProperties, type ReactNode } from "react";

function generateDisplacementMap(
  w: number,
  h: number,
  radius: number,
  bezel: number
): string {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d")!;
  const img = ctx.createImageData(w, h);
  const data = img.data;

  const hw = w / 2;
  const hh = h / 2;
  const r = Math.min(radius, hw, hh);

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const px = x - hw;
      const py = y - hh;

      const qx = Math.abs(px) - hw + r;
      const qy = Math.abs(py) - hh + r;
      const outsideLen = Math.hypot(Math.max(qx, 0), Math.max(qy, 0));
      const insideMax = Math.min(Math.max(qx, qy), 0);
      const d = outsideLen + insideMax - r;

      const i = (y * w + x) * 4;

      if (d >= 0) {
        data[i] = 128;
        data[i + 1] = 128;
        data[i + 2] = 128;
        data[i + 3] = 255;
        continue;
      }

      const distFromEdge = -d;

      if (distFromEdge >= bezel) {
        data[i] = 128;
        data[i + 1] = 128;
        data[i + 2] = 128;
        data[i + 3] = 255;
        continue;
      }

      const nx_raw = px / hw;
      const ny_raw = py / hh;
      const nLen = Math.hypot(nx_raw, ny_raw) || 1;
      const nx = nx_raw / nLen;
      const ny = ny_raw / nLen;

      const t = distFromEdge / bezel;
      const mag = Math.cos((t * Math.PI) / 2);

      const dx = nx * mag;
      const dy = ny * mag;

      data[i] = Math.round(128 + dx * 127);
      data[i + 1] = Math.round(128 + dy * 127);
      data[i + 2] = 128;
      data[i + 3] = 255;
    }
  }

  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL("image/png");
}

export interface LiquidGlassProps {
  width?: number;
  height?: number;
  radius?: number;
  bezel?: number;
  displacementScale?: number;
  blur?: number;
  centerBlur?: number;
  centerBlurRadius?: number;
  chromaticAberration?: boolean;
  style?: CSSProperties;
  className?: string;
  children?: ReactNode;
}

export function LiquidGlass({
  width,
  height,
  radius = 24,
  bezel = 24,
  displacementScale,
  blur = 0,
  centerBlur = 0,
  centerBlurRadius = 0.55,
  chromaticAberration = false,
  style,
  className,
  children,
}: LiquidGlassProps) {
  const filterId = useId().replace(/:/g, "_");

  const rootRef = useRef<HTMLDivElement>(null);
  const [measured, setMeasured] = useState<{ w: number; h: number } | null>(null);
  const needsFit = width === undefined || height === undefined;

  useEffect(() => {
    if (!needsFit) return;
    const el = rootRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      for (const e of entries) {
        const cr = e.contentRect;
        const w = Math.max(40, Math.round(cr.width));
        const h = Math.max(40, Math.round(cr.height));
        setMeasured((prev) => (prev && prev.w === w && prev.h === h ? prev : { w, h }));
      }
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [needsFit]);

  const effW = width ?? measured?.w ?? 0;
  const effH = height ?? measured?.h ?? 0;
  const ready = effW > 0 && effH > 0;

  const mapUrl = useMemo(
    () => (ready ? generateDisplacementMap(effW, effH, radius, bezel) : ""),
    [ready, effW, effH, radius, bezel]
  );

  const scale = displacementScale ?? bezel * 2;

  return (
    <>
      <svg
        aria-hidden
        width={0}
        height={0}
        style={{ position: "absolute", pointerEvents: "none" }}
      >
        <defs>
          <filter
            id={filterId}
            x="0"
            y="0"
            width={effW}
            height={effH}
            filterUnits="userSpaceOnUse"
            colorInterpolationFilters="sRGB"
          >
            <feImage
              href={mapUrl}
              x="0"
              y="0"
              width={effW}
              height={effH}
              result="map"
              preserveAspectRatio="none"
            />
            {chromaticAberration ? (
              <>
                <feDisplacementMap in="SourceGraphic" in2="map" scale={scale + 2} xChannelSelector="R" yChannelSelector="G" result="dispR" />
                <feColorMatrix in="dispR" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="R" />
                <feDisplacementMap in="SourceGraphic" in2="map" scale={scale} xChannelSelector="R" yChannelSelector="G" result="dispG" />
                <feColorMatrix in="dispG" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="G" />
                <feDisplacementMap in="SourceGraphic" in2="map" scale={scale - 2} xChannelSelector="R" yChannelSelector="G" result="dispB" />
                <feColorMatrix in="dispB" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="B" />
                <feBlend in="R" in2="G" mode="screen" result="RG" />
                <feBlend in="RG" in2="B" mode="screen" />
              </>
            ) : (
              <feDisplacementMap in="SourceGraphic" in2="map" scale={scale} xChannelSelector="R" yChannelSelector="G" />
            )}
          </filter>
        </defs>
      </svg>

      <div
        ref={rootRef}
        className={className}
        style={{
          position: "relative",
          width: width ?? "100%",
          height: height ?? "100%",
          borderRadius: radius,
          ...style,
        }}
      >
        {ready && (
          <>
            <div
              style={{
                position: "absolute",
                inset: 0,
                borderRadius: radius,
                backdropFilter: `${blur ? `blur(${blur}px) ` : ""}url(#${filterId}) saturate(1.4)`,
                WebkitBackdropFilter: `${blur ? `blur(${blur}px) ` : ""}saturate(1.4)`,
                background: "transparent",
                border: "1px solid rgba(255,255,255,0.55)",
                boxShadow: [
                  "0 0 0 1px rgba(180,210,255,0.25)",
                  "0 0 10px rgba(130,180,255,0.2)",
                  "0 0 22px rgba(255,180,220,0.12)",
                  "0 8px 32px rgba(20,30,60,0.22)",
                ].join(", "),
                pointerEvents: "none",
              }}
            />
            {centerBlur > 0 && (() => {
              const inset = bezel;
              const innerRadius = Math.max(0, radius - inset);
              return (
                <div
                  aria-hidden
                  style={{
                    position: "absolute",
                    top: inset,
                    left: inset,
                    right: inset,
                    bottom: inset,
                    borderRadius: innerRadius,
                    pointerEvents: "none",
                    backdropFilter: `blur(${centerBlur}px)`,
                    WebkitBackdropFilter: `blur(${centerBlur}px)`,
                    ...(centerBlurRadius < 1
                      ? {
                          maskImage: `radial-gradient(ellipse at center, #000 0%, #000 ${centerBlurRadius * 60}%, transparent ${centerBlurRadius * 100}%)`,
                          WebkitMaskImage: `radial-gradient(ellipse at center, #000 0%, #000 ${centerBlurRadius * 60}%, transparent ${centerBlurRadius * 100}%)`,
                        }
                      : {}),
                  }}
                />
              );
            })()}
          </>
        )}
        {children != null && (
          <div style={{ position: "relative", zIndex: 1, width: "100%", height: "100%" }}>
            {children}
          </div>
        )}
      </div>
    </>
  );
}
