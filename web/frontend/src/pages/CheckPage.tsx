import { FormEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { api, errorMessage } from "../api/client";
import type {
  CheckResponse,
  CheckResult,
  ExtensionInfo,
} from "../api/types";
import { ExtensionCheckboxes } from "../components/ExtensionCheckboxes";
import { EmptyState, ErrorState } from "../components/StateViews";
import { formatNumber, splitDomains } from "../utils/format";
import {
  buildCheckParams,
  parseCheckParams,
  type CheckFormState,
} from "../utils/query";

function statusFor(result: CheckResult): {
  label: string;
  className: string;
} {
  if (!result.valid) {
    return { label: "Invalid", className: "badge badge-muted" };
  }
  if (result.blocked) {
    return { label: "Blocked", className: "badge badge-danger" };
  }
  return { label: "Not blocked", className: "badge badge-success" };
}

export function CheckPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [form, setForm] = useState<CheckFormState>(() =>
    parseCheckParams(searchParams),
  );
  const [extensions, setExtensions] = useState<ExtensionInfo[]>([]);
  const [extensionsError, setExtensionsError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<CheckResponse | null>(null);
  const [sourcesReload, setSourcesReload] = useState(0);

  useEffect(() => {
    let active = true;
    setExtensionsError(null);
    api
      .getSources()
      .then((data) => {
        if (active) {
          setExtensions(data.extensions);
        }
      })
      .catch((err) => {
        if (active) {
          setExtensionsError(errorMessage(err));
        }
      });
    return () => {
      active = false;
    };
  }, [sourcesReload]);

  useEffect(() => {
    setSearchParams(buildCheckParams(form), { replace: true });
  }, [form, setSearchParams]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const domains = splitDomains(form.domainsText);
    if (domains.length === 0) {
      setError("Enter at least one domain to check.");
      return;
    }
    setSubmitting(true);
    try {
      const result = await api.check({
        domains,
        extensions: [...form.extensions].sort(),
      });
      setResponse(result);
    } catch (err) {
      setResponse(null);
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <p className="eyebrow">Source rule lookup</p>
        <h1>Domain Checker</h1>
        <p className="lead">
          Check domains against indexed rules from the base sources and any
          selected extensions. Results also report the variant name the chosen
          extension set corresponds to.
        </p>
      </header>

      <div className="split-layout">
        <form className="card form-card" onSubmit={handleSubmit} noValidate>
          <h2>Check domains</h2>
          <label className="field" htmlFor="domains-input">
            <span>Domains, URLs, or hostnames</span>
            <textarea
              id="domains-input"
              name="domains"
              rows={8}
              placeholder={"ads.example.com\nhttps://tracker.example.org/path"}
              value={form.domainsText}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  domainsText: event.target.value,
                }))
              }
              aria-describedby="domains-hint"
            />
            <span id="domains-hint" className="hint">
              Separate entries with new lines, commas, or spaces. Protocols,
              paths, ports, trailing dots, and IDN names are normalized.
            </span>
          </label>

          {extensionsError ? (
            <div className="alert alert-error" role="alert">
              <div>
                <strong>Could not load extensions</strong>
                <p>{extensionsError}</p>
              </div>
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setSourcesReload((value) => value + 1)}
              >
                Retry
              </button>
            </div>
          ) : null}

          <ExtensionCheckboxes
            extensions={extensions}
            selected={form.extensions}
            onChange={(next) =>
              setForm((current) => ({ ...current, extensions: next }))
            }
            legend="Extensions to include"
            hint="Base sources are always checked; selected extensions add their own source rules."
          />

          {error ? (
            <ErrorState title="Check failed" message={error} />
          ) : null}

          <div className="button-row">
            <button className="button" type="submit" disabled={submitting}>
              {submitting ? "Checking…" : "Check domains"}
            </button>
          </div>
        </form>

        <section className="stack" aria-label="Domain check results">
          {response ? (
            <>
              <div className="card">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">Check summary</p>
                    <h2>Results</h2>
                  </div>
                  <span className="badge badge-info">
                    variant: {response.variant}
                  </span>
                </div>
                <div className="metric-grid metric-grid-compact">
                  <article className="metric-card">
                    <span className="metric-label">Checked</span>
                    <strong className="metric-value">
                      {formatNumber(response.total_checked)}
                    </strong>
                  </article>
                  <article className="metric-card">
                    <span className="metric-label">Blocked</span>
                    <strong className="metric-value">
                      {formatNumber(response.total_blocked)}
                    </strong>
                  </article>
                  <article className="metric-card">
                    <span className="metric-label">Extensions</span>
                    <strong className="metric-value metric-value-small">
                      {response.selected_extensions.length > 0
                        ? response.selected_extensions.join(", ")
                        : "None"}
                    </strong>
                  </article>
                </div>
              </div>

              {response.results.length === 0 ? (
                <EmptyState title="No results returned" />
              ) : (
                <div className="card table-card">
                  <div className="table-scroll">
                    <table>
                      <caption>Per-domain blackhole check results</caption>
                      <thead>
                        <tr>
                          <th scope="col">Query</th>
                          <th scope="col">Status</th>
                          <th scope="col">Blocked by</th>
                          <th scope="col">Matches</th>
                        </tr>
                      </thead>
                      <tbody>
                        {response.results.map((result, index) => {
                          const status = statusFor(result);
                          return (
                            <tr key={`${result.query}-${index}`}>
                              <th scope="row">
                                <span className="cell-primary">
                                  {result.domain || result.query || "(empty)"}
                                </span>
                                {result.domain &&
                                result.domain !== result.query ? (
                                  <span className="cell-secondary">
                                    Query: {result.query}
                                  </span>
                                ) : null}
                              </th>
                              <td>
                                <span className={status.className}>
                                  {status.label}
                                </span>
                                {result.error ? (
                                  <span className="cell-secondary">
                                    {result.error}
                                  </span>
                                ) : null}
                              </td>
                              <td>
                                {result.blocked_by.length > 0
                                  ? result.blocked_by.join(", ")
                                  : "—"}
                              </td>
                              <td>
                                {result.matches.length === 0 ? (
                                  "—"
                                ) : (
                                  <ul className="match-list">
                                    {result.matches.map((match) => (
                                      <li key={match.source_id}>
                                        <strong>{match.name}</strong>
                                        <span className="cell-secondary">
                                          {match.source_id}
                                          {match.extension
                                            ? ` · ${match.extension}`
                                            : " · base"}
                                        </span>
                                      </li>
                                    ))}
                                  </ul>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="card">
              <h2>Results</h2>
              <p className="hint">
                Enter one or more domains and submit to see whether they are
                blocked and which sources matched. Results are based on the
                repository source blackhole files, not a freshly generated file.
              </p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
