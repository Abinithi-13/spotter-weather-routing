import { useEffect, useId, useRef, useState } from "react";
import { api } from "../lib/api";

export default function PlaceInput({ label, value, onChange, placeholder }) {
  const id = useId();
  const [text, setText] = useState(value?.description || "");
  const [options, setOptions] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [busy, setBusy] = useState(false);
  const ctrl = useRef(null);

  useEffect(() => { if (!value) return; setText(value.description); }, [value]);

  useEffect(() => {
    if (!open || text.trim().length < 2 || value?.description === text) { setOptions([]); return; }
    const t = setTimeout(async () => {
      ctrl.current?.abort();
      ctrl.current = new AbortController();
      setBusy(true);
      try { setOptions((await api.autocomplete(text.trim(), ctrl.current.signal)).results); setActive(-1); }
      catch (e) { if (e.name !== "AbortError") setOptions([]); }
      finally { setBusy(false); }
    }, 250);
    return () => clearTimeout(t);
  }, [text, open, value]);

  const pick = (o) => { onChange(o); setText(o.description); setOpen(false); setOptions([]); };
  const onKey = (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, options.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    else if (e.key === "Enter" && open && active >= 0) { e.preventDefault(); pick(options[active]); }
    else if (e.key === "Escape") setOpen(false);
  };

  return (
    <div className="relative">
      <label htmlFor={id} className="label">{label}</label>
      <input
        id={id} className="input" value={text} placeholder={placeholder} autoComplete="off" role="combobox"
        aria-expanded={open && options.length > 0} aria-controls={`${id}-list`} aria-autocomplete="list"
        aria-activedescendant={active >= 0 ? `${id}-opt-${active}` : undefined}
        onChange={(e) => { setText(e.target.value); setOpen(true); if (value) onChange(null); }}
        onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 120)} onKeyDown={onKey}
      />
      {busy && <span className="absolute right-3 top-8 h-3 w-3 animate-spin rounded-full border-2 border-slate-300 border-t-brand-600" aria-hidden="true" />}
      {open && options.length > 0 && (
        <ul id={`${id}-list`} role="listbox" className="absolute z-20 mt-1 max-h-56 w-full overflow-auto rounded-lg border border-slate-200 bg-white py-1 shadow-lg">
          {options.map((o, i) => (
            <li key={o.place_id} id={`${id}-opt-${i}`} role="option" aria-selected={i === active}
                className={`cursor-pointer px-3 py-2 text-sm ${i === active ? "bg-brand-50" : "hover:bg-slate-50"}`}
                onMouseDown={(e) => { e.preventDefault(); pick(o); }}>
              {o.description}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
