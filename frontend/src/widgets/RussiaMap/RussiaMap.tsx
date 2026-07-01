import React, { useCallback, useMemo, useRef, useState } from 'react';
import type { RegionMapItem } from '@/entities/region/model/types';
import { FEDERAL_DISTRICTS } from '@/entities/region/model/types';
import { MAP_VIEWBOX, REGION_PATHS } from './mapPaths';
import { EXTRA_REGION_PATHS } from './extraPaths';
import styles from './RussiaMap.module.css';

interface RussiaMapProps {
  regions: RegionMapItem[];
  selectedCode: string | null;
  onSelect: (region: RegionMapItem) => void;
}

interface TooltipState {
  name: string;
  x: number;
  y: number;
}

interface FocusLabel {
  code: string;
  x: number;
  y: number;
  lines: string[];
}

interface FocusState {
  district: string;
  codes: Set<string>;
  transform: string;
  labels: FocusLabel[];
}

const ALL_PATHS = [...REGION_PATHS, ...EXTRA_REGION_PATHS];
const [VB_X, VB_Y, VB_W, VB_H] = MAP_VIEWBOX.split(/\s+/).map(Number);
const CENTER_X = VB_X + VB_W / 2;
const CENTER_Y = VB_Y + VB_H / 2;

/** Короткая подпись для карты: убираем родовые слова, оставляя суть. */
function shortLabel(name: string): string {
  let s = name;
  s = s.replace(/^Республика\s+/i, '');
  s = s.replace(/\s*—\s*Алания$/i, '');
  s = s.replace(/\s*—\s*Кузбасс$/i, '');
  s = s.replace(/\s*—\s*Югра$/i, '');
  s = s.replace(/\s+Народная Республика$/i, '');
  s = s.replace(/\s+автономный округ.*$/i, ' АО');
  s = s.replace(/\s+автономная область$/i, '');
  s = s.replace(/\s+область$/i, '');
  s = s.replace(/\s+край$/i, '');
  s = s.replace(/\s+Республика$/i, '');
  return s.trim();
}

/** Разбивает подпись на максимум две сбалансированные строки (по пробелу,
 * для длинных дефисных названий — по дефису). */
function splitName(name: string): string[] {
  const label = shortLabel(name);
  const words = label.split(' ');
  if (words.length === 1) {
    if (label.length > 12 && label.includes('-')) {
      const idx = label.indexOf('-');
      return [label.slice(0, idx + 1), label.slice(idx + 1)];
    }
    return [label];
  }
  let best = 1;
  let bestDiff = Infinity;
  for (let i = 1; i < words.length; i += 1) {
    const a = words.slice(0, i).join(' ').length;
    const b = words.slice(i).join(' ').length;
    if (Math.abs(a - b) < bestDiff) {
      bestDiff = Math.abs(a - b);
      best = i;
    }
  }
  return [words.slice(0, best).join(' '), words.slice(best).join(' ')];
}

/**
 * Интерактивная SVG-карта России. Базовый слой — вся страна (hover, выбор,
 * клавиатура, aria). При выборе федерального округа базовый слой размывается,
 * а поверх по центру выводится увеличенный слой округа с подписями регионов.
 */
export const RussiaMap: React.FC<RussiaMapProps> = ({ regions, selectedCode, onSelect }) => {
  const [tooltip, setTooltip] = useState<TooltipState | null>(null);
  const [focus, setFocus] = useState<FocusState | null>(null);
  const baseRef = useRef<SVGSVGElement>(null);

  const byCode = useMemo(() => {
    const map = new Map<string, RegionMapItem>();
    for (const region of regions) map.set(region.map_path_id ?? region.code, region);
    return map;
  }, [regions]);

  const handleMove = useCallback((event: React.MouseEvent, name: string) => {
    const bounds = (event.currentTarget as SVGPathElement).ownerSVGElement?.parentElement?.getBoundingClientRect();
    if (!bounds) return;
    setTooltip({ name, x: event.clientX - bounds.left, y: event.clientY - bounds.top });
  }, []);

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent, region: RegionMapItem) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        onSelect(region);
      }
    },
    [onSelect],
  );

  const focusDistrict = useCallback(
    (district: string | null) => {
      setTooltip(null);
      if (!district || !baseRef.current) {
        setFocus(null);
        return;
      }
      const nodes = baseRef.current.querySelectorAll<SVGPathElement>(
        `path[data-district="${CSS.escape(district)}"]`,
      );
      let minX = Infinity;
      let minY = Infinity;
      let maxX = -Infinity;
      let maxY = -Infinity;
      const centers: { code: string; cx: number; cy: number }[] = [];
      nodes.forEach((node) => {
        const b = node.getBBox();
        minX = Math.min(minX, b.x);
        minY = Math.min(minY, b.y);
        maxX = Math.max(maxX, b.x + b.width);
        maxY = Math.max(maxY, b.y + b.height);
        const code = node.getAttribute('data-region') ?? '';
        centers.push({ code, cx: b.x + b.width / 2, cy: b.y + b.height / 2 });
      });
      if (!Number.isFinite(minX)) return;

      const dw = maxX - minX || 1;
      const dh = maxY - minY || 1;
      const dcx = (minX + maxX) / 2;
      const dcy = (minY + maxY) / 2;
      // округ вписывается в ~82% кадра (по меньшей стороне) — это гарантирует,
      // что он не вылезет за карту; потолок 16 — для совсем маленьких округов.
      // Без нижнего порога: крупные округа (Сибирь, ДВ) остаются ~натуральными.
      const k = Math.min(16, Math.min((VB_W * 0.82) / dw, (VB_H * 0.82) / dh));
      const tx = CENTER_X - k * dcx;
      const ty = CENTER_Y - k * dcy;

      const labels: FocusLabel[] = centers.map(({ code, cx, cy }) => ({
        code,
        x: tx + k * cx,
        y: ty + k * cy,
        lines: splitName(byCode.get(code)?.name ?? ''),
      }));

      setFocus({
        district,
        codes: new Set(centers.map((c) => c.code)),
        transform: `translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${k.toFixed(3)})`,
        labels,
      });
    },
    [byCode],
  );

  const renderPath = useCallback(
    (code: string, d: string, options: { inFocus: boolean; hidden?: boolean }) => {
      const region = byCode.get(code);
      if (!region) {
        return <path key={code} d={d} className={styles.unknown} aria-hidden="true" />;
      }
      const isSelected = region.code === selectedCode;
      const stateClass = isSelected
        ? styles.active
        : region.has_data
          ? styles.hasData
          : styles.noData;
      // в фокус-слое не дублируем data-region, чтобы не ломать подсчёт регионов
      const idAttr = options.inFocus ? { 'data-focus-region': region.code } : { 'data-region': region.code };
      return (
        <path
          key={(options.inFocus ? 'f-' : '') + code}
          d={d}
          className={`${styles.region} ${stateClass}${options.hidden ? ` ${styles.hiddenRegion}` : ''}`}
          tabIndex={0}
          role="button"
          aria-label={`${region.name}${region.has_data ? '' : ' — информация уточняется'}`}
          aria-pressed={isSelected}
          data-district={region.federal_district}
          {...idAttr}
          onClick={() => onSelect(region)}
          onKeyDown={(event) => handleKeyDown(event, region)}
          onMouseMove={(event) => handleMove(event, region.name)}
          onMouseLeave={() => setTooltip(null)}
          onFocus={() => setTooltip(null)}
        />
      );
    },
    [byCode, selectedCode, onSelect, handleKeyDown, handleMove],
  );

  return (
    <div className={styles.wrap}>
      <div className={styles.zoom} role="group" aria-label="Приближение по федеральным округам">
        <button
          type="button"
          className={!focus ? `${styles.zoomBtn} ${styles.zoomActive}` : styles.zoomBtn}
          onClick={() => focusDistrict(null)}
        >
          Вся Россия
        </button>
        {FEDERAL_DISTRICTS.map((district) => (
          <button
            key={district}
            type="button"
            className={
              focus?.district === district ? `${styles.zoomBtn} ${styles.zoomActive}` : styles.zoomBtn
            }
            onClick={() => focusDistrict(district)}
          >
            {district}
          </button>
        ))}
      </div>

      <div className={styles.stage}>
        <svg
          ref={baseRef}
          viewBox={MAP_VIEWBOX}
          className={`${styles.svg} ${focus ? styles.dimmed : ''}`}
          role="group"
          aria-label="Интерактивная карта регионов России"
        >
          {ALL_PATHS.map(({ code, d }) =>
            renderPath(code, d, {
              inFocus: false,
              hidden: focus ? focus.codes.has(byCode.get(code)?.code ?? '') : false,
            }),
          )}
        </svg>

        {focus && (
          <svg viewBox={MAP_VIEWBOX} className={styles.overlay} aria-label={`Округ: ${focus.district}`}>
            <g className={styles.focusGroup} transform={focus.transform}>
              {ALL_PATHS.filter(({ code }) => focus.codes.has(byCode.get(code)?.code ?? '')).map(
                ({ code, d }) => renderPath(code, d, { inFocus: true }),
              )}
            </g>
            <g className={styles.labels} aria-hidden="true">
              {focus.labels.map((label) => (
                <text key={label.code} x={label.x} y={label.y} textAnchor="middle">
                  {label.lines.map((line, i) => (
                    <tspan
                      key={line + i}
                      x={label.x}
                      dy={i === 0 ? `${-(label.lines.length - 1) * 0.5}em` : '1em'}
                    >
                      {line}
                    </tspan>
                  ))}
                </text>
              ))}
            </g>
          </svg>
        )}
      </div>

      {tooltip && (
        <div
          className={styles.tooltip}
          style={{ left: tooltip.x + 14, top: tooltip.y + 14 }}
          aria-hidden="true"
        >
          {tooltip.name}
        </div>
      )}
      <div className={styles.legend} aria-hidden="true">
        <span className={styles.legendItem}>
          <i className={`${styles.dot} ${styles.dotData}`} /> Есть данные
        </span>
        <span className={styles.legendItem}>
          <i className={`${styles.dot} ${styles.dotEmpty}`} /> Информация уточняется
        </span>
        <span className={styles.legendItem}>
          <i className={`${styles.dot} ${styles.dotActive}`} /> Выбранный регион
        </span>
      </div>
    </div>
  );
};

export default RussiaMap;
