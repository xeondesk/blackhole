import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api, errorMessage } from "../api/client";
import type { StatsResponse } from "../api/types";
import { ErrorState, LoadingState } from "../components/StateViews";
import { formatNumber } from "../utils/format";

const tools = [
  {
    to: "/generate",
    title: "Blackhole Generator",
    description:
      "Choose a target IP, extensions, and CLI-compatible options, preview the output, and download a freshly generated file.",
    action: "Open generator",
  },
  {
    to: "/check",
    title: "Domain Checker",
    description:
      "Check normalized domains against the base blackhole and selected extensions, with matching sources.",
    action: "Check domains",
  },
  {
    to: "/variants",
    title: "Variant Browser",
    description:
      "Browse pre-generated variants, rule counts, source metadata, and download links.",
    action: "Browse variants",
  },
  {
    to: "/sources",
    title: "Source Catalog",
    description:
      "Explore base sources and extension categories with licenses, home pages, and update metadata.",
    action: "View sources",
  },
  {
    to: "/stats",
    title: "Stats Dashboard",
    description:
      "Review current entry counts, variant sizes, source totals, and historical statistics.",
    action: "View stats",
  },
  {
    to: "/docs",
    title: "JSON API",
    description:
      "Public read-only endpoints for sources, variants, stats, generation, and domain checking. Interactive schema docs are served at /docs.",
    action: "API documentation",
    external: true,
  },
];

export function HomePage() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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
  }, []);

  return (
    <div className="page">
      <section className="hero">
        <div>
          <p className="eyebrow">Unified blocklist explorer</p>
          <h1>Generate, inspect, and check the blackhole blocklist</h1>
          <p className="lead">
            A read-only web toolkit layered over the existing Python generator.
            Build custom blocklist files on demand, check domains against source
            rules, and explore committed variants and metadata.
          </p>
          <div className="button-row">
            <Link className="button" to="/generate">
              Generate a blackhole file
            </Link>
            <Link className="button button-secondary" to="/check">
              Check a domain
            </Link>
          </div>
        </div>
      </section>

      <section aria-labelledby="overview-stats-heading" className="section">
        <div className="section-heading">
          <h2 id="overview-stats-heading">Current repository snapshot</h2>
          <Link className="text-link" to="/stats">
            Full stats dashboard
          </Link>
        </div>
        {loading ? <LoadingState label="Loading repository stats…" /> : null}
        {error ? (
          <ErrorState title="Could not load stats" message={error} />
        ) : null}
        {stats ? (
          <div className="metric-grid">
            <article className="metric-card">
              <span className="metric-label">Pre-generated variants</span>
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
              <span className="metric-label">Sources</span>
              <strong className="metric-value">
                {formatNumber(
                  stats.summary.base_sources + stats.summary.extension_sources,
                )}
              </strong>
              <span className="metric-detail">
                {formatNumber(stats.summary.base_sources)} base ·{" "}
                {formatNumber(stats.summary.extension_sources)} extension ·{" "}
                {formatNumber(stats.summary.extensions)} categories
              </span>
            </article>
          </div>
        ) : null}
      </section>

      <section aria-labelledby="tools-heading" className="section">
        <h2 id="tools-heading">Web applications</h2>
        <div className="tool-grid">
          {tools.map((tool) => (
            <article className="tool-card" key={tool.to}>
              <h3>{tool.title}</h3>
              <p>{tool.description}</p>
              {tool.external ? (
                <a className="text-link" href={tool.to}>
                  {tool.action} →
                </a>
              ) : (
                <Link className="text-link" to={tool.to}>
                  {tool.action} →
                </Link>
              )}
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
