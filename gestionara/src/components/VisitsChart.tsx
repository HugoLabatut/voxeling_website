/**
-> Gestionara - VisitsChart.tsx
-> Visits and page views chart
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import type { StatsDay } from '../core/repositories/StatsRepository';
import { formatDay } from '../core/formatStats';
import { useTranslation } from '../core/i18n';

type VisitsChartProps = {
    series: StatsDay[];
}

const HEIGHT = 260;
const MARGIN = { top: 16, right: 96, bottom: 28, left: 40 };

const LINES = [
    { key: 'views', label: 'Pages vues', className: 'chart-line-views' },
    { key: 'visits', label: 'Visites', className: 'chart-line-visits' },
] as const;

// Axis top: 4 round, readable ticks (0, 30, 60, 90, 120...)
function niceMax(value: number): number {
    const rawStep = Math.max(1, value / 4);
    const power = 10 ** Math.floor(Math.log10(rawStep));
    const step = [1, 2, 2.5, 3, 4, 5, 6, 8, 10].find((factor) => factor * power >= rawStep && Number.isInteger(factor * power)) ?? 10;
    return step * power * 4;
}

export default function VisitsChart({ series }: VisitsChartProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const { t, locale } = useTranslation();
    const [width, setWidth] = useState(720);
    const [active, setActive] = useState<number | null>(null);

    useEffect(() => {
        const container = containerRef.current;
        if (!container) {
            return;
        }
        const observer = new ResizeObserver(([entry]) => setWidth(Math.max(320, entry.contentRect.width)));
        observer.observe(container);
        return () => observer.disconnect();
    }, []);

    const plotWidth = width - MARGIN.left - MARGIN.right;
    const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
    const yMax = niceMax(Math.max(...series.map((day) => day.views)));
    const ticks = [0, 0.25, 0.5, 0.75, 1].map((ratio) => ratio * yMax);
    const labelEvery = Math.ceil(series.length / 7);

    function x(index: number): number {
        return MARGIN.left + (series.length === 1 ? plotWidth / 2 : index * plotWidth / (series.length - 1));
    }

    function y(value: number): number {
        return MARGIN.top + plotHeight - value / yMax * plotHeight;
    }

    function path(key: 'views' | 'visits'): string {
        return series.map((day, index) => `${index === 0 ? 'M' : 'L'}${x(index)},${y(day[key])}`).join(' ');
    }

    function handlePointerMove(event: PointerEvent<SVGRectElement>) {
        const bounds = event.currentTarget.getBoundingClientRect();
        const ratio = (event.clientX - bounds.left) / bounds.width;
        setActive(Math.round(ratio * (series.length - 1)));
    }

    function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
        const last = series.length - 1;
        const moves: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, Home: -last, End: last };
        if (!(event.key in moves)) {
            return;
        }
        event.preventDefault();
        setActive((current) => Math.min(last, Math.max(0, (current ?? last) + moves[event.key])));
    }

    // End-of-line labels, pushed apart when they overlap
    const last = series[series.length - 1];
    const endLabels = LINES.map((line) => ({ ...line, y: y(last[line.key]) }));
    if (Math.abs(endLabels[0].y - endLabels[1].y) < 16) {
        const middle = (endLabels[0].y + endLabels[1].y) / 2;
        endLabels[0].y = middle - 8;
        endLabels[1].y = middle + 8;
    }

    const activeDay = active !== null ? series[active] : null;

    return(
        <div className="chart">
            <div className="chart-legend" aria-hidden="true">
                {LINES.map((line) => (
                    <span key={line.key}><i className={`chart-swatch ${line.className}`} />{t(line.label)}</span>
                ))}
            </div>

            <div
                ref={containerRef}
                className="chart-plot"
                tabIndex={0}
                role="group"
                aria-label={t('Visites et pages vues du {start} au {end}. Flèches gauche et droite pour lire chaque jour.', { start: formatDay(series[0].day, locale), end: formatDay(last.day, locale) })}
                onKeyDown={handleKeyDown}
                onBlur={() => setActive(null)}
            >
                <svg width={width} height={HEIGHT} aria-hidden="true">
                    {ticks.map((tick) => (
                        <g key={tick}>
                            <line className="chart-grid" x1={MARGIN.left} x2={MARGIN.left + plotWidth} y1={y(tick)} y2={y(tick)} />
                            <text className="chart-axis-label" x={MARGIN.left - 8} y={y(tick)} dy="0.32em" textAnchor="end">{tick}</text>
                        </g>
                    ))}
                    {series.map((day, index) => index % labelEvery === 0 && (
                        <text key={day.day} className="chart-axis-label" x={x(index)} y={HEIGHT - 8} textAnchor="middle">{formatDay(day.day, locale)}</text>
                    ))}

                    {LINES.map((line) => <path key={line.key} className={`chart-line ${line.className}`} d={path(line.key)} />)}

                    {endLabels.map((line) => (
                        <text key={line.key} className="chart-end-label" x={MARGIN.left + plotWidth + 8} y={line.y} dy="0.32em">
                            {t(line.label)} {last[line.key]}
                        </text>
                    ))}

                    {active !== null && (
                        <g>
                            <line className="chart-crosshair" x1={x(active)} x2={x(active)} y1={MARGIN.top} y2={MARGIN.top + plotHeight} />
                            {LINES.map((line) => (
                                <circle key={line.key} className={`chart-dot ${line.className}`} cx={x(active)} cy={y(series[active][line.key])} r={5} />
                            ))}
                        </g>
                    )}

                    <rect
                        className="chart-hit-area"
                        x={MARGIN.left}
                        y={MARGIN.top}
                        width={plotWidth}
                        height={plotHeight}
                        onPointerMove={handlePointerMove}
                        onPointerLeave={() => setActive(null)}
                    />
                </svg>

                {activeDay && active !== null && (
                    <div
                        className="chart-tooltip"
                        style={{ left: Math.min(x(active) + 12, width - 170), top: MARGIN.top }}
                        aria-live="polite"
                    >
                        <span className="chart-tooltip-day">{formatDay(activeDay.day, locale, true)}</span>
                        <span><i className="chart-swatch chart-line-visits" />{t('{count} visites', { count: activeDay.visits })}</span>
                        <span><i className="chart-swatch chart-line-views" />{t('{count} pages vues', { count: activeDay.views })}</span>
                        {activeDay.contacts > 0 && <span>{t('{count} message(s)', { count: activeDay.contacts })}</span>}
                    </div>
                )}
            </div>

            <details className="chart-table">
                <summary>{t('Voir les données')}</summary>
                <table>
                    <thead>
                        <tr><th>{t('Jour')}</th><th>{t('Visites')}</th><th>{t('Pages vues')}</th><th>{t('Messages')}</th></tr>
                    </thead>
                    <tbody>
                        {series.map((day) => (
                            <tr key={day.day}>
                                <td>{formatDay(day.day, locale, true)}</td>
                                <td>{day.visits}</td>
                                <td>{day.views}</td>
                                <td>{day.contacts}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </details>
        </div>
    );
}
