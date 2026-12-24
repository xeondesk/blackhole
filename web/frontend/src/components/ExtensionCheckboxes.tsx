import type { ExtensionInfo } from "../api/types";

interface ExtensionCheckboxesProps {
  extensions: ExtensionInfo[];
  selected: string[];
  onChange: (next: string[]) => void;
  legend?: string;
  hint?: string;
}

export function ExtensionCheckboxes({
  extensions,
  selected,
  onChange,
  legend = "Extensions",
  hint,
}: ExtensionCheckboxesProps) {
  function toggle(id: string) {
    if (selected.includes(id)) {
      onChange(selected.filter((item) => item !== id));
    } else {
      onChange([...selected, id].sort());
    }
  }

  return (
    <fieldset className="fieldset">
      <legend>{legend}</legend>
      {hint ? <p className="hint">{hint}</p> : null}
      {extensions.length === 0 ? (
        <p className="hint">No extensions are available in this deployment.</p>
      ) : (
        <div className="checkbox-grid">
          {extensions.map((extension) => (
            <label className="checkbox-card" key={extension.id}>
              <input
                type="checkbox"
                checked={selected.includes(extension.id)}
                onChange={() => toggle(extension.id)}
              />
              <span>
                <strong>{extension.name}</strong>
                <span className="checkbox-card-id">{extension.id}</span>
                {extension.description ? (
                  <span className="checkbox-card-description">
                    {extension.description}
                  </span>
                ) : null}
              </span>
            </label>
          ))}
        </div>
      )}
    </fieldset>
  );
}
