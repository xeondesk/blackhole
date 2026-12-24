import { useEffect, useMemo, useState } from "react";

import { api, errorMessage } from "../api/client";
import type { Variant } from "../api/types";
import { EmptyState, ErrorState, LoadingState } from "../components/StateViews";
import {
  formatBytes,
  formatDate,
  formatNumber,
  safeExternalUrl,
} from "../utils/format";

type SortKey = "id" | "entries" | "size_bytes" | "updated_at";
type SortDirection = "asc" | "desc";

function compareVariants(a: Variant, b: Variant, key: SortKey): number {
  if (key === "entries" || key === "size_bytes") {
    return a[key] - b[key];
  }
  if (key === "updated_at") {
    return (a.updated_at ?? "").localeCompare(b.updated_at ?? "");
  }
  return a.id.localeCompare(b.id);
}

export function VariantsPage() {
  const [variants, setVariants] = useState<Variant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("id");
  const [sortDirection, setSortDirection] = useState<SortDirection>("asc");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getVariants()
      .then((data) => {
        if (active) {
          setVariants(data.variants);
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

  const visibleVariants = useMemo(() => {
    const term = filter.trim().toLowerCase();
    const filtered = term
      ? variants.filter((variant) => {
          const haystack = [
            variant.id,
            variant.location,
            ...variant.extensions,
            ...variant.sources.map((source) => source.name),
          ]
            .join(" ")
            .toLowerCase();
          return haystack.includes(term);
        })
      : variants;
    const direction = sortDirection === "asc" ? 1 : -1;
    return [...filtered].sort(
      (a, b) => compareVariants(a, b, sortKey) * direction,
    );
  }, [variants, filter, sortKey, sortDirection]);

  function toggleSort(key: SortKey) {
    if (sortKey === key) {
      setSortDirection((current) => (current === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDirection(key === "id" ? "asc" : "desc");
    }
  }

  function ariaSort(key: SortKey): "ascending" | "descending" | "none" {
    if (sortKey !== key) {
      return "none";
    }
    return sortDirection === "asc" ? "ascending" : "descending";
  }

  function sortIndicator(key: SortKey) {
    if (sortKey !== key) {
      return "↕";
    }
    return sortDirection === "asc" ? "↑" : "↓";
  }

  return (
    <div className="page">
      <header className="page-header">
        <p className="eyebrow">Pre-generated artifacts</p>
        <h1>Variant Browser</h1>
        <p className="lead">
          Browse pre-generated blackhole variants committed to the repository.
          These files are not generated per request; use the generator for a
          custom build.
        </p>
      </header>

      <div className="toolbar card">
        <label className="field field-inline" htmlFor="variant-filter">
          <span>Filter variants</span>
          <input
            id="variant-filter"
            type="search"
            placeholder="Filter by id, extension, location, or source name"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          />
        </label>
        <p className="hint" aria-live="polite">
          Showing {visibleVariants.length} of {variants.length} variants
        </p>
      </div>

      {loading ? <LoadingState label="Loading variants…" /> : null}
      {error ? (
        <ErrorState
          title="Could not load variants"
          message={error}
          onRetry={() => setReload((value) => value + 1)}
        />
      ) : null}
      {!loading && !error && variants.length === 0 ? (
        <EmptyState
          title="No variants found"
          description="No pre-generated variant files are available in readmeData.json."
        />
      ) : null}
      {!loading && !error && variants.length > 0 && visibleVariants.length === 0 ? (
        <EmptyState
          title="No matching variants"
          description="Try a different filter term."
        />
      ) : null}

      {!loading && !error && visibleVariants.length > 0 ? (
        <div className="card table-card">
          <div className="table-scroll">
            <table>
              <caption>
                Pre-generated variants with counts and download links
              </caption>
              <thead>
                <tr>
                  <th scope="col" aria-sort={ariaSort("id")}>
                    <button
                      type="button"
                      className="sort-button"
                      onClick={() => toggleSort("id")}
                    >
                      Variant <span aria-hidden="true">{sortIndicator("id")}</span>
                    </button>
                  </th>
                  <th scope="col">Extensions</th>
                  <th scope="col" aria-sort={ariaSort("entries")}>
                    <button
                      type="button"
                      className="sort-button"
                      onClick={() => toggleSort("entries")}
                    >
                      Entries{" "}
                      <span aria-hidden="true">{sortIndicator("entries")}</span>
                    </button>
                  </th>
                  <th scope="col" aria-sort={ariaSort("size_bytes")}>
                    <button
                      type="button"
                      className="sort-button"
                      onClick={() => toggleSort("size_bytes")}
                    >
                      Size{" "}
                      <span aria-hidden="true">{sortIndicator("size_bytes")}</span>
                    </button>
                  </th>
                  <th scope="col" aria-sort={ariaSort("updated_at")}>
                    <button
                      type="button"
                      className="sort-button"
                      onClick={() => toggleSort("updated_at")}
                    >
                      Updated{" "}
                      <span aria-hidden="true">{sortIndicator("updated_at")}</span>
                    </button>
                  </th>
                  <th scope="col">Sources</th>
                  <th scope="col">Downloads</th>
                </tr>
              </thead>
              <tbody>
                {visibleVariants.map((variant) => (
                  <tr key={variant.id}>
                    <th scope="row">
                      <span className="cell-primary">{variant.id}</span>
                      <span className="cell-secondary">
                        {variant.location || "repository root"}
                      </span>
                      {variant.no_unified_blackhole ? (
                        <span className="badge badge-warning">
                          no unified blackhole
                        </span>
                      ) : null}
                    </th>
                    <td>
                      {variant.extensions.length > 0 ? (
                        <span className="badge-list">
                          {variant.extensions.map((extension) => (
                            <span className="badge badge-info" key={extension}>
                              {extension}
                            </span>
                          ))}
                        </span>
                      ) : (
                        "base"
                      )}
                    </td>
                    <td>{formatNumber(variant.entries)}</td>
                    <td>{formatBytes(variant.size_bytes)}</td>
                    <td>{formatDate(variant.updated_at)}</td>
                    <td>
                      {variant.sources.length === 0 ? (
                        "—"
                      ) : (
                        <details>
                          <summary>{variant.sources.length} sources</summary>
                          <ul className="source-list">
                            {variant.sources.map((source, index) => {
                              const home = safeExternalUrl(source.homeurl);
                              return (
                                <li key={`${source.name}-${index}`}>
                                  <strong>{source.name || "Unnamed source"}</strong>
                                  {source.description ? (
                                    <span className="cell-secondary">
                                      {source.description}
                                    </span>
                                  ) : null}
                                  {home ? (
                                    <a
                                      className="text-link"
                                      href={home}
                                      target="_blank"
                                      rel="noreferrer noopener"
                                    >
                                      Home page ↗
                                    </a>
                                  ) : null}
                                </li>
                              );
                            })}
                          </ul>
                        </details>
                      )}
                    </td>
                    <td>
                      <div className="download-links">
                        <a className="button button-small" href={variant.download_url}>
                          Blackhole
                        </a>
                        {variant.has_readme ? (
                          <a
                            className="button button-secondary button-small"
                            href={variant.readme_url}
                          >
                            Readme
                          </a>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
