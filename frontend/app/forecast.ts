export type Horizon = 7 | 14 | 28;

export type Point = { date: string; units: number };

type Model = { name: string; version: string; origin: string; generated_at: string };

export type Catalogue = {
  model: Model;
  stores: { store_id: string; item_ids: string[] }[];
  metrics: { model: string; horizon: Horizon; wape: number | null }[];
};

export type Forecast = {
  horizon: Horizon;
  store_id: string;
  model: Model;
  series: { item_id: string; history: Point[]; forecast: Point[] }[];
};

export function dateLabel(value: string, year = false) {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: year ? "numeric" : undefined,
    timeZone: "UTC",
  }).format(new Date(value));
}

export function modelLabel(value: string) {
  const names: Record<string, string> = {
    naive: "Last observed",
    seasonal_naive: "Weekly seasonal",
    moving_average: "Moving average",
    lightgbm: "LightGBM",
  };
  return names[value] ?? value.replaceAll("_", " ");
}

export async function readForecastApi<T>(path: string, init: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, cache: "no-store" });
  if (!response.ok) {
    if (response.status === 503) throw new Error("No forecast bundle is loaded.");
    if (response.status === 404) throw new Error("This product is unavailable at the selected store.");
    throw new Error("The forecast service is unavailable.");
  }
  return (await response.json()) as T;
}
