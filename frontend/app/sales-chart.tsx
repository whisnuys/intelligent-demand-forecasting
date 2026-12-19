"use client";

import { useEffect, useRef } from "react";
import { dateLabel, type Point } from "./forecast";

export function SalesChart({ history, forecast }: { history: Point[]; forecast: Point[] }) {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext("2d");
    if (!element || !context || !history.length || !forecast.length) return;

    const chart = element;
    const pen = context;
    const points = [...history, ...forecast];
    const cutoff = history.length - 1;
    const maximum = Math.max(1, ...points.map((point) => point.units));
    const magnitude = 10 ** Math.floor(Math.log10(maximum / 4));
    const step = Math.max(1, Math.ceil(maximum / (4 * magnitude)) * magnitude);

    function draw() {
      const { width, height } = chart.getBoundingClientRect();
      if (!width || !height) return;
      const ratio = window.devicePixelRatio || 1;
      chart.width = Math.round(width * ratio);
      chart.height = Math.round(height * ratio);
      pen.setTransform(ratio, 0, 0, ratio, 0, 0);

      const left = 38;
      const right = width - 20;
      const top = 25;
      const bottom = height - 35;
      const x = (index: number) => left + (index / (points.length - 1)) * (right - left);
      const y = (units: number) => bottom - (units / (step * 4)) * (bottom - top);
      const theme = getComputedStyle(chart);
      const ink = theme.getPropertyValue("--ink");
      const teal = theme.getPropertyValue("--forecast");
      pen.font = "11px system-ui";
      pen.fillStyle = theme.getPropertyValue("--subtle");
      pen.textBaseline = "middle";
      pen.textAlign = "right";

      pen.fillStyle = theme.getPropertyValue("--wash");
      pen.fillRect(x(cutoff), top, right - x(cutoff), bottom - top);
      pen.fillStyle = theme.getPropertyValue("--subtle");
      for (let index = 0; index <= 4; index += 1) {
        const units = step * index;
        const level = y(units);
        pen.strokeStyle = theme.getPropertyValue("--line");
        pen.setLineDash([]);
        pen.lineWidth = 1;
        pen.beginPath();
        pen.moveTo(left, level);
        pen.lineTo(right, level);
        pen.stroke();
        pen.fillText(String(units), left - 8, level);
      }

      pen.strokeStyle = teal;
      pen.setLineDash([3, 5]);
      pen.beginPath();
      pen.moveTo(x(cutoff), top);
      pen.lineTo(x(cutoff), bottom);
      pen.stroke();

      function line(values: Point[], start: number, color: string, dash: number[]) {
        pen.beginPath();
        pen.setLineDash(dash);
        pen.lineWidth = 2;
        pen.lineJoin = "round";
        pen.strokeStyle = color;
        values.forEach((point, index) => {
          const left = x(start + index);
          const top = y(point.units);
          if (index === 0) pen.moveTo(left, top);
          else pen.lineTo(left, top);
        });
        pen.stroke();
      }
      line(history, 0, ink, []);
      line([history[cutoff], ...forecast], cutoff, teal, [5, 4]);

      const last = points.length - 1;
      const ticks = width < 450 ? [0] : [0, Math.floor(cutoff / 2)];
      if (x(last) - x(cutoff) >= 54) ticks.push(cutoff);
      ticks.push(last);
      pen.fillStyle = theme.getPropertyValue("--subtle");
      ticks.forEach((index) => {
        pen.textAlign = index === 0 ? "left" : index === points.length - 1 ? "right" : "center";
        pen.fillText(dateLabel(points[index].date), x(index), bottom + 18);
      });
    }

    const observer = new ResizeObserver(draw);
    observer.observe(chart);
    draw();
    return () => observer.disconnect();
  }, [history, forecast]);

  return (
    <canvas
      ref={canvas}
      role="img"
      aria-label="Line chart of recorded sales and predicted daily units, with dates and forecast values in the table below."
    />
  );
}
