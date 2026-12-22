import { useEffect, useRef, useState } from 'react';

// Width of an element, kept up to date as it resizes.
function useWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    if (!ref.current) return undefined;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

// A "nice" axis maximum and step (1, 2 or 5 times a power of ten) for about four gridlines.
function niceScale(max) {
  if (max <= 0) return { top: 4, step: 1 };
  const rough = max / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= rough);
  return { top: Math.ceil(max / step) * step, step };
}

// A bar with its top corners rounded (4px) and its base flat on the axis.
function barPath(x, y, w, h) {
  const r = Math.min(4, w / 2, h);
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
}

const PAD = { top: 12, right: 8, bottom: 26, left: 44 };

/**
 * Single-series vertical bar chart with a hover/focus tooltip.
 * data: [{ key, label, title, value }]; `label` is the axis text, `title` the tooltip heading.
 */
export function BarChart({ data, formatValue = String, formatTick = formatValue, height = 220, ariaLabel }) {
  const [ref, width] = useWidth();
  const [active, setActive] = useState(null);

  const plotW = Math.max(0, width - PAD.left - PAD.right);
  const plotH = height - PAD.top - PAD.bottom;
  const { top, step } = niceScale(Math.max(...data.map((d) => d.value), 0));
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
  const band = data.length ? plotW / data.length : 0;
  const barW = Math.max(2, Math.min(36, band - 2)); // 2px gap between bars
  const y = (v) => PAD.top + plotH - (v / top) * plotH;
  const labelEvery = Math.max(1, Math.ceil(data.length / Math.max(1, Math.floor(plotW / 56))));
  const current = active === null ? null : data[active];

  return (
    <div ref={ref} className="chart" onMouseLeave={() => setActive(null)}>
      {width > 0 && (
        <svg width={width} height={height} role="img" aria-label={ariaLabel}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={PAD.left} x2={width - PAD.right} y1={y(t)} y2={y(t)} className="chart-grid" />
              <text x={PAD.left - 8} y={y(t)} className="chart-tick" textAnchor="end" dominantBaseline="middle">
                {formatTick(t)}
              </text>
            </g>
          ))}
          {data.map((d, i) => {
            const x = PAD.left + i * band + (band - barW) / 2;
            const h = (d.value / top) * plotH;
            return (
              <g key={d.key}>
                {h > 0 && (
                  <path
                    d={barPath(x, y(d.value), barW, h)}
                    className={`chart-bar ${active !== null && active !== i ? 'is-dim' : ''}`}
                  />
                )}
                {i % labelEvery === 0 && (
                  <text x={PAD.left + i * band + band / 2} y={height - 8} className="chart-tick" textAnchor="middle">
                    {d.label}
                  </text>
                )}
                {/* Hit target: the whole column, larger than the bar. */}
                <rect
                  x={PAD.left + i * band}
                  y={PAD.top}
                  width={band}
                  height={plotH}
                  fill="transparent"
                  tabIndex={0}
                  aria-label={`${d.title}: ${formatValue(d.value)}`}
                  onMouseEnter={() => setActive(i)}
                  onFocus={() => setActive(i)}
                  onBlur={() => setActive(null)}
                />
              </g>
            );
          })}
          <line x1={PAD.left} x2={width - PAD.right} y1={y(0)} y2={y(0)} className="chart-axis" />
        </svg>
      )}
      {current && (
        <div
          className="chart-tooltip"
          style={{
            left: Math.min(Math.max(PAD.left + active * band + band / 2, 70), width - 70),
            top: Math.max(y(current.value) - 8, 0),
          }}
        >
          <div className="chart-tooltip-title">{current.title}</div>
          <div className="chart-tooltip-value">{formatValue(current.value)}</div>
        </div>
      )}
    </div>
  );
}

/** Horizontal bars as an HTML list: name, bar and value text. rows: [{ key, name, value, detail }] */
export function BarList({ rows, formatValue = String, empty = 'No data for this period.' }) {
  const max = Math.max(...rows.map((r) => r.value), 0);
  if (!rows.length || max === 0) return <p className="text-muted small mb-0">{empty}</p>;
  return (
    <ul className="bar-list">
      {rows.map((r) => (
        <li key={r.key}>
          <div className="d-flex justify-content-between gap-2 small">
            <span className="fw-semibold text-truncate">{r.name}</span>
            <span className="text-nowrap">
              {formatValue(r.value)}
              {r.detail && <span className="text-muted"> · {r.detail}</span>}
            </span>
          </div>
          <div className="bar-track" aria-hidden="true">
            <div className="bar-fill" style={{ width: `${(r.value / max) * 100}%` }} />
          </div>
        </li>
      ))}
    </ul>
  );
}
