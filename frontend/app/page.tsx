"use client";

import { useEffect, useState } from "react";
import {
  dateLabel,
  modelLabel,
  readForecastApi,
  type Catalogue,
  type Forecast,
  type Horizon,
} from "./forecast";
import { SalesChart } from "./sales-chart";

const horizons = [7, 14, 28] as const;
const formatUnits = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });
const formatPercentage = new Intl.NumberFormat("en", {
  style: "percent",
  maximumFractionDigits: 1,
});

export default function Dashboard() {
  const [catalogue, setCatalogue] = useState<Catalogue>();
  const [store, setStore] = useState("");
  const [item, setItem] = useState("");
  const [horizon, setHorizon] = useState<Horizon>(14);
  const [forecast, setForecast] = useState<Forecast>();
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    readForecastApi<Catalogue>("/api/model", { signal: controller.signal })
      .then((data) => {
        setCatalogue(data);
        setStore(data.stores[0]?.store_id ?? "");
        setItem(data.stores[0]?.item_ids[0] ?? "");
      })
      .catch((problem: unknown) => {
        if (!controller.signal.aborted) {
          setError(problem instanceof Error ? problem.message : "Unable to load model details.");
        }
      });
    return () => controller.abort();
  }, [attempt]);

  useEffect(() => {
    if (!store || !item) return;
    const controller = new AbortController();
    readForecastApi<Forecast>("/api/forecast", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ store_id: store, item_ids: [item], horizon }),
      signal: controller.signal,
    })
      .then((data) => {
        setForecast(data);
        setError("");
      })
      .catch((problem: unknown) => {
        if (!controller.signal.aborted) {
          setError(problem instanceof Error ? problem.message : "Unable to load the forecast.");
        }
      });
    return () => controller.abort();
  }, [store, item, horizon, attempt]);

  const items = catalogue?.stores.find((entry) => entry.store_id === store)?.item_ids ?? [];
  const series = forecast?.store_id === store && forecast.horizon === horizon
    ? forecast.series.find((entry) => entry.item_id === item)
    : undefined;
  const scores = catalogue?.metrics.filter((score) => score.horizon === horizon)
    .sort((first, second) => (first.wape ?? Infinity) - (second.wape ?? Infinity)) ?? [];

  function clearForecast() {
    setForecast(undefined);
    setError("");
  }

  return (
    <main>
      <header className="masthead flex flex-wrap items-end justify-between gap-5">
        <div>
          <span className="source">M5 retail sales</span>
          <h1>Demand forecast</h1>
        </div>
        {catalogue && (
          <div className="snapshot">
            <span>Historical forecast origin</span>
            <strong>{dateLabel(catalogue.model.origin, true)}</strong>
          </div>
        )}
      </header>

      <section className="controls" aria-label="Forecast selection">
        <label>
          Store
          <select value={store} disabled={!catalogue?.stores.length} onChange={(event) => {
            const selection = catalogue?.stores.find((entry) => entry.store_id === event.target.value);
            if (!selection) return;
            clearForecast();
            setStore(selection.store_id);
            setItem(selection.item_ids[0] ?? "");
          }}>
            <option value="" disabled>Select a store</option>
            {catalogue?.stores.map((entry) => <option key={entry.store_id}>{entry.store_id}</option>)}
          </select>
        </label>

        <label>
          Product
          <select value={item} disabled={!items.length} onChange={(event) => {
            clearForecast();
            setItem(event.target.value);
          }}>
            <option value="" disabled>Select a product</option>
            {items.map((entry) => <option key={entry}>{entry}</option>)}
          </select>
        </label>

        <fieldset>
          <legend>Forecast horizon</legend>
          <div className="horizons">
            {horizons.map((value) => (
              <button
                key={value}
                type="button"
                aria-pressed={horizon === value}
                disabled={!items.length}
                onClick={() => {
                  if (value === horizon) return;
                  clearForecast();
                  setHorizon(value);
                }}
              >
                {value} days
              </button>
            ))}
          </div>
        </fieldset>
      </section>

      {error ? (
        <div className="message" role="alert">
          <p>{error}</p>
          <button type="button" onClick={() => {
            clearForecast();
            setAttempt((current) => current + 1);
          }}>Retry</button>
        </div>
      ) : series && forecast ? (
        <div className="dashboard">
          <section className="chart-panel" aria-labelledby="series-heading">
            <div className="chart-title">
              <div>
                <h2 id="series-heading">Daily sales</h2>
                <p className="mono">{forecast.store_id} / {series.item_id}</p>
              </div>
              <div className="forecast-total">
                <strong>{formatUnits.format(series.forecast.reduce((sum, day) => sum + day.units, 0))}</strong>
                <span>predicted units over {horizon} days</span>
              </div>
            </div>
            <div className="legend"><span>Recorded sales</span><span>Forecast</span></div>
            <SalesChart history={series.history} forecast={series.forecast} />
            <p className="note">Recorded sales can be lower than demand when products are out of stock.</p>
          </section>

          <section className="benchmark" aria-labelledby="benchmark-heading">
            <h2 id="benchmark-heading">Model comparison</h2>
            <p>{horizon}-day validation · weighted absolute percentage error</p>
            {scores.length ? (
              <table>
                <thead><tr><th scope="col">Model</th><th scope="col">WAPE ↓</th></tr></thead>
                <tbody>
                  {scores.map((score) => (
                    <tr key={score.model}>
                      <th scope="row">{modelLabel(score.model)}</th>
                      <td>{score.wape === null ? "Unavailable" : formatPercentage.format(score.wape)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : <p>No validation scores for this horizon.</p>}
            <div className="active-model">
              <span>Active model</span>
              <strong>{modelLabel(forecast.model.name)}</strong>
              <span className="mono">{forecast.model.version}</span>
            </div>
          </section>

          <details className="daily-values">
            <summary>View daily forecast values</summary>
            <table>
              <thead><tr><th scope="col">Date</th><th scope="col">Predicted units</th></tr></thead>
              <tbody>
                {series.forecast.map((point) => (
                  <tr key={point.date}>
                    <th scope="row">{dateLabel(point.date, true)}</th>
                    <td>{formatUnits.format(point.units)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </div>
      ) : (
        <p className="message" role="status">
          {catalogue && !catalogue.stores.length ? "No supported products are available." : "Loading forecast…"}
        </p>
      )}
    </main>
  );
}
