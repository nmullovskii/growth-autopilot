"use client";
import {
  ComposedChart, Area, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from "recharts";

interface DataPoint {
  date: string;
  installs: number;
  spend: number;
}

interface SpendChartProps {
  data: DataPoint[];
  height?: number;
}

function CustomTooltip({ active, payload, label }: { active?: boolean; payload?: Array<{ name: string; value: number; color: string }>; label?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-md border border-border-subtle bg-bg-surface px-3 py-2 text-sm shadow-soft">
      <p className="mb-1 font-medium text-text-secondary">{label}</p>
      {payload.map((p) => (
        <p key={p.name} style={{ color: p.color }}>
          {p.name}: {p.name === "spend" ? `€${p.value.toFixed(2)}` : p.value}
        </p>
      ))}
    </div>
  );
}

export function SpendChart({ data, height = 240 }: SpendChartProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <defs>
          <linearGradient id="installsGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#5C7CFF" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#5C7CFF" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" vertical={false} />
        <XAxis dataKey="date" tick={{ fill: "#6C6C85", fontSize: 11 }} axisLine={false} tickLine={false} />
        <YAxis yAxisId="l" tick={{ fill: "#6C6C85", fontSize: 11 }} axisLine={false} tickLine={false} />
        <YAxis yAxisId="r" orientation="right" tick={{ fill: "#6C6C85", fontSize: 11 }} axisLine={false} tickLine={false} />
        <Tooltip content={<CustomTooltip />} />
        <Area yAxisId="l" type="monotone" dataKey="installs" stroke="#5C7CFF" strokeWidth={2} fill="url(#installsGrad)" name="installs" />
        <Line yAxisId="r" type="monotone" dataKey="spend" stroke="#FFB74D" strokeWidth={2} dot={false} name="spend" />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
