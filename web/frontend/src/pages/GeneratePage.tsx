import { FormEvent, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { api, errorMessage } from "../api/client";
import type { ExtensionInfo, GenerateResponse } from "../api/types";
import { ExtensionCheckboxes } from "../components/ExtensionCheckboxes";
import { ErrorState } from "../components/StateViews";
import { formatBytes, formatNumber } from "../utils/format";
import {
  buildGenerateParams,
  parseGenerateParams,
  toGenerateRequest,
  type GenerateFormState,
} from "../utils/query";

export function GeneratePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [form, setForm] = useState<GenerateFormState>(() =>
    parseGenerateParams(searchParams),
  );
  const [extensions, setExtensions] = useState<ExtensionInfo[]>([]);
  const [extensionsLoading, setExtensionsLoading] = useState(true);
  const [extensionsError, setExtensionsError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);
  const [sourcesReload, setSourcesReload] = useState(0);

  useEffect(() => {
    let active = true;
    setExtensionsLoading(true);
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
      })
      .finally(() => {
        if (active) {
          setExtensionsLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [sourcesReload]);

  useEffect(() => {
    setSearchParams(buildGenerateParams(form), { replace: true });
  }, [form, setSearchParams]);

  const payload = useMemo(() => toGenerateRequest(form), [form]);

  function update<K extends keyof GenerateFormState>(
    key: K,
    value: GenerateFormState[K],
  ) {
    setForm((current) => ({ ...current, [key]: value }));
    setError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setCopied(false);
    setCopyError(null);
    if (!form.targetIp.trim()) {
      setError("Enter a target IP address.");
      return;
    }
    if (form.compress && form.minimise) {
      setError("Compress and minimise cannot both be enabled.");
      return;
    }
    setSubmitting(true);
    try {
      const response = await api.generate(payload);
      setResult(response);
    } catch (err) {
      setResult(null);
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCopy() {
    if (!result) {
      return;
    }
    setCopyError(null);
    if (!navigator.clipboard?.writeText) {
      setCopyError("Clipboard access is not available in this browser.");
      return;
    }
    try {
      await navigator.clipboard.writeText(result.preview);
      setCopied(true);
    } catch {
      setCopyError("Could not copy the preview to the clipboard.");
    }
  }

  const selectedSummary =
    form.extensions.length > 0 ? form.extensions.join(", ") : "base only";
  const activeFlags = [
    form.skipStaticBlackhole ? "skip static blackhole" : null,
    form.compress ? "compress" : null,
    form.minimise ? "minimise" : null,
    form.nounifiedblackhole ? "no unified blackhole" : null,
    !form.keepDomainComments ? "strip domain comments" : null,
  ].filter(Boolean);

  return (
    <div className="page">
      <header className="page-header">
        <p className="eyebrow">Fresh generation</p>
        <h1>Blackhole Generator</h1>
        <p className="lead">
          Build a custom blackhole file with the same Python generator used by
          the CLI. Each request runs in an isolated temporary workspace and
          never modifies repository data or readme metadata.
        </p>
      </header>

      <div className="split-layout">
        <form className="card form-card" onSubmit={handleSubmit} noValidate>
          <h2>Generator options</h2>

          <label className="field" htmlFor="target-ip">
            <span>Target IP address</span>
            <input
              id="target-ip"
              name="target_ip"
              type="text"
              inputMode="text"
              autoComplete="off"
              spellCheck={false}
              value={form.targetIp}
              onChange={(event) => update("targetIp", event.target.value)}
              aria-describedby="target-ip-hint"
              required
            />
            <span id="target-ip-hint" className="hint">
              IPv4 or IPv6 address used as the redirect target, for example
              0.0.0.0 or 127.0.0.1.
            </span>
          </label>

          <div aria-live="polite">
            {extensionsLoading ? (
              <p className="hint">Loading extensions…</p>
            ) : null}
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
          </div>

          <ExtensionCheckboxes
            extensions={extensions}
            selected={form.extensions}
            onChange={(next) => update("extensions", next)}
            legend="Extensions"
            hint="Leave all unchecked to generate from the base unified blackhole only."
          />

          <fieldset className="fieldset">
            <legend>Output options</legend>
            <div className="checkbox-list">
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.skipStaticBlackhole}
                  onChange={(event) =>
                    update("skipStaticBlackhole", event.target.checked)
                  }
                />
                <span>
                  <strong>Skip static blackhole entries</strong>
                  <span className="checkbox-card-description">
                    Omit localhost and standard static host entries.
                  </span>
                </span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.compress}
                  onChange={(event) => {
                    const checked = event.target.checked;
                    setForm((current) => ({
                      ...current,
                      compress: checked,
                      minimise: checked ? false : current.minimise,
                    }));
                  }}
                />
                <span>
                  <strong>Compress output</strong>
                  <span className="checkbox-card-description">
                    Remove comments and pack multiple domains per line.
                  </span>
                </span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.minimise}
                  onChange={(event) => {
                    const checked = event.target.checked;
                    setForm((current) => ({
                      ...current,
                      minimise: checked,
                      compress: checked ? false : current.compress,
                    }));
                  }}
                />
                <span>
                  <strong>Minimise output</strong>
                  <span className="checkbox-card-description">
                    Remove comments and blank lines while keeping one rule per
                    line.
                  </span>
                </span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.nounifiedblackhole}
                  onChange={(event) =>
                    update("nounifiedblackhole", event.target.checked)
                  }
                />
                <span>
                  <strong>Do not use the unified blackhole</strong>
                  <span className="checkbox-card-description">
                    Generate from extensions and the custom blacklist only.
                  </span>
                </span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={form.keepDomainComments}
                  onChange={(event) =>
                    update("keepDomainComments", event.target.checked)
                  }
                />
                <span>
                  <strong>Keep domain comments</strong>
                  <span className="checkbox-card-description">
                    Preserve inline source comments on generated rules.
                  </span>
                </span>
              </label>
            </div>
          </fieldset>

          {error ? (
            <ErrorState title="Generation failed" message={error} />
          ) : null}

          <div className="button-row">
            <button className="button" type="submit" disabled={submitting}>
              {submitting ? "Generating…" : "Generate preview"}
            </button>
          </div>
        </form>

        <aside className="stack" aria-label="Generator summary and results">
          <section className="card">
            <h2>Request summary</h2>
            <dl className="summary-list">
              <div>
                <dt>Target IP</dt>
                <dd>{form.targetIp.trim() || "Not set"}</dd>
              </div>
              <div>
                <dt>Extensions</dt>
                <dd>{selectedSummary}</dd>
              </div>
              <div>
                <dt>Active options</dt>
                <dd>
                  {activeFlags.length > 0 ? activeFlags.join(", ") : "Defaults"}
                </dd>
              </div>
            </dl>
            <p className="hint">
              Generation options are reflected in the page URL so the setup can
              be shared.
            </p>
          </section>

          {result ? (
            <section className="card result-card" aria-live="polite">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">Freshly generated</p>
                  <h2>Generated preview</h2>
                </div>
                <span className="badge badge-success">Ready</span>
              </div>
              <p className="hint">
                This preview was generated on demand and is not pre-generated
                variant data.
              </p>
              <dl className="summary-list summary-list-compact">
                <div>
                  <dt>Unique rules</dt>
                  <dd>{formatNumber(result.rule_count)}</dd>
                </div>
                <div>
                  <dt>File size</dt>
                  <dd>{formatBytes(result.size_bytes)}</dd>
                </div>
                <div>
                  <dt>Extensions</dt>
                  <dd>
                    {result.extensions.length > 0
                      ? result.extensions.join(", ")
                      : "base only"}
                  </dd>
                </div>
                <div>
                  <dt>Download link expires</dt>
                  <dd>
                    {result.expires_in_seconds > 0
                      ? `in ${result.expires_in_seconds}s`
                      : "expired"}
                  </dd>
                </div>
              </dl>

              {result.warnings.length > 0 ? (
                <div className="alert alert-warning" role="status">
                  <div>
                    <strong>Warnings</strong>
                    <ul>
                      {result.warnings.map((warning) => (
                        <li key={warning}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              ) : null}

              {result.preview_truncated ? (
                <p className="hint">
                  Preview truncated for display. Download the file for the full
                  contents.
                </p>
              ) : null}

              <pre
                className="preview-block"
                aria-label="Generated blackhole preview"
                tabIndex={0}
              >
                {result.preview}
              </pre>

              <div className="button-row">
                <a
                  className="button"
                  href={result.download_url}
                  download={result.filename}
                >
                  Download {result.filename}
                </a>
                <button
                  type="button"
                  className="button button-secondary"
                  onClick={handleCopy}
                >
                  Copy preview
                </button>
              </div>
              <div aria-live="polite">
                {copied ? (
                  <p className="hint success-text">Preview copied.</p>
                ) : null}
                {copyError ? <p className="hint error-text">{copyError}</p> : null}
              </div>
            </section>
          ) : (
            <section className="card">
              <h2>Preview</h2>
              <p className="hint">
                Submit the form to generate a file, inspect its rule count, and
                receive a short-lived download link.
              </p>
            </section>
          )}
        </aside>
      </div>
    </div>
  );
}
