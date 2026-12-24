import { useEffect, useMemo, useState } from "react";

import { api, errorMessage } from "../api/client";
import type { ExtensionInfo, SourceMetadata } from "../api/types";
import { EmptyState, ErrorState, LoadingState } from "../components/StateViews";
import { formatDate, safeExternalUrl } from "../utils/format";

function SourceCard({ source }: { source: SourceMetadata }) {
  const homeurl = safeExternalUrl(source.homeurl);
  const rawUrl = safeExternalUrl(source.url);
  const issues = safeExternalUrl(source.issues);

  return (
    <article className="source-card">
      <div className="source-card-heading">
        <div>
          <h3>{source.name}</h3>
          <code>{source.id}</code>
        </div>
        {source.paused ? (
          <span className="badge badge-warning">paused</span>
        ) : null}
      </div>
      <p>{source.description || "No description provided."}</p>
      <dl className="source-meta">
        {source.extension ? (
          <div>
            <dt>Extension</dt>
            <dd>{source.extension}</dd>
          </div>
        ) : null}
        <div>
          <dt>Update frequency</dt>
          <dd>{source.frequency || "Unknown"}</dd>
        </div>
        <div>
          <dt>License</dt>
          <dd>{source.license || "Unspecified"}</dd>
        </div>
        <div>
          <dt>Last updated</dt>
          <dd>{formatDate(source.last_updated)}</dd>
        </div>
      </dl>
      <div className="source-links">
        {homeurl ? (
          <a
            className="text-link"
            href={homeurl}
            target="_blank"
            rel="noreferrer noopener"
          >
            Home page ↗
          </a>
        ) : null}
        {rawUrl ? (
          <a
            className="text-link"
            href={rawUrl}
            target="_blank"
            rel="noreferrer noopener"
          >
            Source list ↗
          </a>
        ) : null}
        {issues ? (
          <a
            className="text-link"
            href={issues}
            target="_blank"
            rel="noreferrer noopener"
          >
            Issues ↗
          </a>
        ) : null}
      </div>
    </article>
  );
}

export function SourcesPage() {
  const [sources, setSources] = useState<SourceMetadata[]>([]);
  const [extensions, setExtensions] = useState<ExtensionInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getSources()
      .then((data) => {
        if (active) {
          setSources(data.sources);
          setExtensions(data.extensions);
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

  const { baseSources, extensionGroups, totalVisible } = useMemo(() => {
    const term = filter.trim().toLowerCase();
    const matches = (source: SourceMetadata) => {
      if (!term) {
        return true;
      }
      return [
        source.id,
        source.name,
        source.description,
        source.extension ?? "",
        source.license,
      ]
        .join(" ")
        .toLowerCase()
        .includes(term);
    };
    const byId = new Map(sources.map((source) => [source.id, source]));
    const base = sources
      .filter((source) => source.kind === "base")
      .filter(matches)
      .sort((a, b) => a.name.localeCompare(b.name));
    const groups = extensions
      .map((extension) => ({
        extension,
        sources: extension.source_ids
          .map((id) => byId.get(id))
          .filter((source): source is SourceMetadata => Boolean(source))
          .filter(matches)
          .sort((a, b) => a.name.localeCompare(b.name)),
      }))
      .filter((group) => group.sources.length > 0)
      .sort((a, b) => a.extension.name.localeCompare(b.extension.name));
    return {
      baseSources: base,
      extensionGroups: groups,
      totalVisible:
        base.length +
        groups.reduce((count, group) => count + group.sources.length, 0),
    };
  }, [sources, extensions, filter]);

  return (
    <div className="page">
      <header className="page-header">
        <p className="eyebrow">Repository metadata</p>
        <h1>Source Catalog</h1>
        <p className="lead">
          Explore base sources and extension categories with their descriptions,
          update metadata, licenses, and source links.
        </p>
      </header>

      <div className="toolbar card">
        <label className="field field-inline" htmlFor="source-filter">
          <span>Filter sources</span>
          <input
            id="source-filter"
            type="search"
            placeholder="Filter by name, id, extension, description, or license"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          />
        </label>
        <p className="hint" aria-live="polite">
          Showing {totalVisible} of {sources.length} sources
        </p>
      </div>

      {loading ? <LoadingState label="Loading source catalog…" /> : null}
      {error ? (
        <ErrorState
          title="Could not load sources"
          message={error}
          onRetry={() => setReload((value) => value + 1)}
        />
      ) : null}
      {!loading && !error && sources.length === 0 ? (
        <EmptyState
          title="No sources found"
          description="No update.json metadata or blackhole files were discovered."
        />
      ) : null}
      {!loading && !error && sources.length > 0 && totalVisible === 0 ? (
        <EmptyState
          title="No matching sources"
          description="Try a different filter term."
        />
      ) : null}

      {!loading && !error && baseSources.length > 0 ? (
        <section className="section" aria-labelledby="base-sources-heading">
          <div className="section-heading">
            <h2 id="base-sources-heading">Base sources</h2>
            <span className="badge badge-muted">{baseSources.length} shown</span>
          </div>
          <div className="source-grid">
            {baseSources.map((source) => (
              <SourceCard key={source.id} source={source} />
            ))}
          </div>
        </section>
      ) : null}

      {!loading && !error
        ? extensionGroups.map(({ extension, sources: groupSources }) => (
            <section
              className="section"
              key={extension.id}
              aria-labelledby={`extension-${extension.id}`}
            >
              <div className="section-heading">
                <div>
                  <h2 id={`extension-${extension.id}`}>
                    {extension.name}{" "}
                    <span className="badge badge-info">{extension.id}</span>
                  </h2>
                  {extension.description ? (
                    <p className="hint">{extension.description}</p>
                  ) : null}
                </div>
                <span className="badge badge-muted">
                  {groupSources.length} source
                  {groupSources.length === 1 ? "" : "s"}
                </span>
              </div>
              <div className="source-grid">
                {groupSources.map((source) => (
                  <SourceCard key={source.id} source={source} />
                ))}
              </div>
            </section>
          ))
        : null}
    </div>
  );
}
