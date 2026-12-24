import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { api, errorMessage } from "../api/client";
import type { StatsResponse } from "../api/types";
import { EmptyState, ErrorState, LoadingState } from "../components/StateViews";
import {
  formatBytes,
  formatDate,
  formatNumber,
  formatShortDate,
} from "../utils/format";

export function StatsPage() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getStats()
      .then((data) => {
        if (active) {
          setStats(data);
        }
      })
      .catch((err) => {
        if (active) {
          setError(errorMessage(err));
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [reload]);

  const maxHistory = useMemo(() => {
    if (!stats || stats.history.length === 0) {
      return 0;
    }
    return Math.max(...stats.history.map((point) => point.entries));
  }, [stats]);

  return (
    <div className="page">
      <header className="page-header">
        <p className="eyebrow">Counts and history</p>
        <h1>Stats Dashboard</h1>
        <p className="lead">
          Current counts are derived from readmeData.json and available
          pre-generated variants. Historical points come from
          tools/stats/stats.out when present.
        </p>
      </header>

      {loading ? <LoadingState label="Loading statistics…" /> : null}
      {error ? (
        <ErrorState
          title="Could not load statistics"
          message={error}
          onRetry={() => setReload((value) => value + 1)}
        />
      ) : null}

      {stats ? (
        <>
          <section aria-labelledby="summary-heading" className="section">
            <div className="section-heading">
              <h2 id="summary-heading">Summary</h2>
              <span className="hint">
                Snapshot generated {formatDate(stats.summary.generated_at)}
              </span>
            </div>
            <div className="metric-grid">
              <article className="metric-card">
                <span className="metric-label">Variants</span>
                <strong className="metric-value">
                  {formatNumber(stats.summary.variants)}
                </strong>
              </article>
              <article className="metric-card">
                <span className="metric-label">Base entries</span>
                <strong className="metric-value">
                  {formatNumber(stats.summary.base_entries)}
                </strong>
              </article>
              <article className="metric-card">
                <span className="metric-label">Largest variant</span>
                <strong className="metric-value">
                  {formatNumber(stats.summary.largest_variant_entries)}
                </strong>
                <span className="metric-detail">
                  {stats.summary.largest_variant_id ?? "None"}
                </span>
              </article>
              <article className="metric-card">
                <span className="metric-label">Extension categories</span>
                <strong className="metric-value">
                  {formatNumber(stats.summary.extensions)}
                </strong>
              </article>
              <article className="metric-card">
                <span className="metric-label">Base sources</span>
                <strong className="metric-value">
                  {formatNumber(stats.summary.base_sources)}
                </strong>
              </article>
              <article className="metric-card">
                <span className="metric-label">Extension sources</span>
                <strong className="metric-value">
                  {formatNumber(stats.summary.extension_sources)}
                </strong>
              </article>
            </div>
          </section>

          <section aria-labelledby="variant-stats-heading" className="section">
            <div className="section-heading">
              <h2 id="variant-stats-heading">Variants</h2>
              <Link className="text-link" to="/variants">
                Open variant browser
              </Link>
            </div>
            {stats.variants.length === 0 ? (
              <EmptyState title="No variant data" />
            ) : (
              <div className="card table-card">
                <div className="table-scroll">
                  <table>
                    <caption>Pre-generated variant counts and sizes</caption>
                    <thead>
                      <tr>
                        <th scope="col">Variant</th>
                        <th scope="col">Extensions</th>
                        <th scope="col">Entries</th>
                        <th scope="col">Size</th>
                        <th scope="col">Updated</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.variants.map((variant) => (
                        <tr key={variant.id}>
                          <th scope="row">{variant.id}</th>
                          <td>
                            {variant.extensions.length > 0
                              ? variant.extensions.join(", ")
                              : "base"}
                          </td>
                          <td>{formatNumber(variant.entries)}</td>
                          <td>{formatBytes(variant.size_bytes)}</td>
                          <td>{formatDate(variant.updated_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>

          <section aria-labelledby="history-heading" className="section">
            <h2 id="history-heading">Entry history</h2>
            {stats.history.length === 0 ? (
              <EmptyState
                title="No historical statistics available"
                description="tools/stats/stats.out did not contain valid date/count rows."
              />
            ) : (
              <div className="card history-card">
                <ol className="history-list">
                  {stats.history.map((point) => {
                    const width =
                      maxHistory > 0
                        ? Math.max(2, (point.entries / maxHistory) * 100)
                        : 0;
                    return (
                      <li key={point.date} className="history-row">
                        <span className="history-date">
                          {formatShortDate(point.date)}
                        </span>
                        <span
                          className="history-bar-track"
                          aria-hidden="true"
                        >
                          <span
                            className="history-bar-fill"
                            style={{ width: `${width}%` }}
                          />
                        </span>
                        <span className="history-value">
                          {formatNumber(point.entries)}
                        </span>
                      </li>
                    );
                  })}
                </ol>
              </div>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
