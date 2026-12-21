import { useEffect, useMemo, useState } from "react";
import model from "./pricing_model.json";
import { judge, toModelInput, validate, whatIf } from "./pricing.js";
import { DEFAULT_FORM, PRESETS } from "./presets.js";

const STORAGE_KEY = "price-checker-form";
const fmtM = (v) => `${(v / 1e6).toFixed(v < 1e7 ? 2 : 1)}M`;

const VERDICTS = {
  fair: ["Fair price", (r) => `Priced like comparable apartments in ${r}.`],
  high: ["Priced high", (r) => `Asking more than about 9 in 10 comparable listings in ${r}.`],
  low: ["Bargain?", (r) => `Cheaper than about 9 in 10 comparable listings in ${r}. A real deal, or something the listing doesn't say (condition, floor, location).`],
  check: ["Check this price", (r) => `Far from anything comparable in ${r}. Often a typo, a down payment entered as the price, or a house or condominium listed as an apartment. Ask the seller to confirm.`],
};

function loadForm() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    return saved ? { ...DEFAULT_FORM, ...saved } : DEFAULT_FORM;
  } catch {
    return DEFAULT_FORM;
  }
}

function Segmented({ name, value, options, onChange }) {
  return (
    <div className="seg">
      {options.map(([v, label]) => (
        <label key={v}>
          <input type="radio" name={name} value={v} checked={value === v} onChange={() => onChange(v)} />
          <span>{label}</span>
        </label>
      ))}
    </div>
  );
}

function Gauge({ result }) {
  const { fair_band_z: fz, check_z: cz } = model.flags;
  const L = 3.6;
  const pos = (z) => ((Math.max(-L, Math.min(L, z)) + L) / (2 * L)) * 100;
  const zones = [
    ["zc", pos(-cz)], ["zl", pos(-fz) - pos(-cz)], ["zf", pos(fz) - pos(-fz)],
    ["zh", pos(cz) - pos(fz)], ["zc", 100 - pos(cz)],
  ];
  const ticks = [
    [-cz, result.checkLow], [-fz, result.fairLow], [0, result.predicted],
    [fz, result.fairHigh], [cz, result.checkHigh],
  ];
  return (
    <div className="gauge">
      <div className="zlab"><span>Check</span><span>Priced low</span><span>Fair</span><span>Priced high</span><span>Check</span></div>
      <div className="track">
        {zones.map(([cls, w], i) => <i key={i} className={cls} style={{ width: `${w}%` }} />)}
        <div className="mid" style={{ left: "50%" }} />
        <div className="pin" style={{ left: `${pos(result.z)}%` }} />
      </div>
      <div className="ticks">
        {ticks.map(([z, p], i) => <span key={i} style={{ left: `${pos(z)}%` }}>{(p / 1e6).toFixed(1)}</span>)}
      </div>
      <p className="small">The black pin is the asking price; the thin line is the typical price. Prices in million ETB.</p>
    </div>
  );
}

function WhatIfBars({ rows }) {
  const max = Math.max(15, ...rows.map((r) => Math.abs(r.pct)));
  return (
    <div className="bars">
      {rows.map(({ label, pct }) => {
        const width = (Math.abs(pct) / max) * 50;
        return (
          <div className="bar" key={label}>
            <span>{label}</span>
            <div className="lane">
              <i style={{ left: `${pct >= 0 ? 50 : 50 - width}%`, width: `${width}%`, background: pct >= 0 ? "var(--hot)" : "var(--cool)" }} />
            </div>
            <b>{pct > 0 ? "+" : ""}{pct.toFixed(1)}%</b>
          </div>
        );
      })}
    </div>
  );
}

export default function App() {
  const [form, setForm] = useState(loadForm);
  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }));
  const onField = (key) => (e) => set(key)(e.target.type === "checkbox" ? e.target.checked : e.target.value);

  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(form)); } catch { /* storage unavailable */ }
  }, [form]);

  const input = useMemo(() => toModelInput(form), [form]);
  const price = Number(form.price);
  const problems = useMemo(() => {
    const p = validate(model, input);
    if (!(price >= 100000)) p.push("enter an asking price in ETB");
    return p;
  }, [input, price]);
  const result = problems.length ? null : judge(model, form.region, input, price);
  const rows = problems.length ? [] : whatIf(model, form.region, input);
  const nListings = model.regions.Bole.n_listings + model.regions.Yeka.n_listings;
  const range = (n) => Array.from({ length: n }, (_, i) => i + 1);

  return (
    <>
      <header className="band head">
        <div className="wrap">
          <h1>Is this apartment fairly priced?</h1>
          <p className="lede">
            Enter an apartment for sale in Bole or Yeka with its asking price. A regression model trained on{" "}
            {nListings.toLocaleString("en-US")} Jiji listings ({model.data_snapshot.split(", ")[1]}) compares it with similar apartments.
          </p>
        </div>
      </header>

      <main className="band">
        <div className="wrap grid">
          <section aria-label="Apartment details">
            <form onSubmit={(e) => e.preventDefault()} autoComplete="off">
              <fieldset>
                <legend>Sub-city</legend>
                <Segmented name="region" value={form.region} options={[["Bole", "Bole"], ["Yeka", "Yeka"]]} onChange={set("region")} />
              </fieldset>
              <div className="row">
                <div>
                  <label htmlFor="area">Floor area (m²)</label>
                  <input id="area" type="number" min={model.valid_ranges.area_sqm[0]} max={model.valid_ranges.area_sqm[1]} value={form.area_sqm} onChange={onField("area_sqm")} />
                </div>
                <div>
                  <label htmlFor="bed">Bedrooms</label>
                  <select id="bed" value={form.bedrooms} onChange={onField("bedrooms")}>
                    {range(model.valid_ranges.bedrooms[1]).map((n) => <option key={n}>{n}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="bath">Bathrooms</label>
                  <select id="bath" value={form.bathrooms} onChange={onField("bathrooms")}>
                    {range(model.valid_ranges.bathrooms[1]).map((n) => <option key={n}>{n}</option>)}
                  </select>
                </div>
              </div>
              <fieldset>
                <legend>Furnishing</legend>
                <Segmented name="furnishing" value={form.furnishing} onChange={set("furnishing")}
                  options={[["Unfurnished", "Unfurnished"], ["Semi-Furnished", "Semi-furnished"], ["Furnished", "Furnished"]]} />
              </fieldset>
              <div className="row">
                <div>
                  <label htmlFor="photos">Photos on the listing</label>
                  <input id="photos" type="number" min={model.valid_ranges.photo_count[0]} max={model.valid_ranges.photo_count[1]}
                    value={form.photo_count} onChange={onField("photo_count")} />
                </div>
                <div>
                  <label htmlFor="lister">Listed by</label>
                  <select id="lister" value={form.lister_type} onChange={onField("lister_type")}>
                    <option>Agent</option><option>Developer</option><option>Owner</option>
                    <option value="Unknown">Not stated</option>
                  </select>
                </div>
              </div>
              <fieldset>
                <legend>The description mentions…</legend>
                <div className="checks">
                  {[["offplan", "Off-plan / payment plan"], ["penthouse", "Penthouse or duplex"],
                    ["title_deed", "Title deed (ካርታ)"], ["amenity", "Generator or lift"]].map(([key, label]) => (
                    <label key={key}><input type="checkbox" checked={!!form[key]} onChange={onField(key)} /> {label}</label>
                  ))}
                </div>
              </fieldset>
              <div className="price">
                <label htmlFor="price">Asking price (ETB)</label>
                <input id="price" type="number" min="100000" step="100000" value={form.price} onChange={onField("price")} />
                <div className="hint">{price > 0 ? `${fmtM(price)} ETB` : ""}</div>
              </div>
            </form>
            <div className="presets" aria-label="Real listings to try">
              {PRESETS.map((p) => (
                <button key={p.label} type="button" onClick={() => setForm({ ...p })}>{p.label}</button>
              ))}
            </div>
            <p className="small">Examples are real Jiji listings from the data set.</p>
          </section>

          <section aria-live="polite">
            {result ? (
              <>
                <div className={`verdict ${result.flag}`}>
                  <div className="big vword">{VERDICTS[result.flag][0]}</div>
                  <p className="vline">{VERDICTS[result.flag][1](form.region)}</p>
                  <div className="figs">
                    <div><b>{fmtM(result.predicted)}</b><span>Typical price for this apartment</span></div>
                    <div><b>{fmtM(result.fairLow).replace("M", "")}–{fmtM(result.fairHigh)}</b><span>Fair range (8 in 10 similar listings)</span></div>
                    <div><b>{price > result.predicted ? "+" : ""}{((price / result.predicted - 1) * 100).toFixed(0)}%</b><span>Asking vs typical</span></div>
                  </div>
                </div>
                <Gauge result={result} />
              </>
            ) : (
              <div className="verdict invalid">
                <div className="big vword">Outside the model</div>
                <p className="vline">The model was trained on a limited range: {problems.join("; ")}.</p>
              </div>
            )}
          </section>
        </div>
      </main>

      {rows.length > 0 && (
        <section className="band alt">
          <div className="wrap">
            <h2>What moves the typical price of this apartment</h2>
            <WhatIfBars rows={rows} />
            <p className="small">Each bar changes one detail and keeps the rest. These describe how comparable listings are priced, not what a renovation would earn.</p>
          </div>
        </section>
      )}

      <section className="band">
        <div className="wrap cols">
          <div>
            <div className="stat">{model.regions.Bole.r2_cross_validated.toFixed(2)}</div>
            <h3>Bole accuracy (R²)</h3>
            <p>Share of price variation the model explains on listings it never saw (5-fold cross-validation).</p>
          </div>
          <div>
            <div className="stat">{model.regions.Yeka.r2_cross_validated.toFixed(2)}</div>
            <h3>Yeka accuracy (R²)</h3>
            <p>Same check for Yeka. A typical prediction is off by about 13–16% of the asking price.</p>
          </div>
          <div>
            <h3>How the verdict is made</h3>
            <p>The model predicts log(price) from the details above, with one equation per sub-city. The gap between the asking price and that prediction is divided by the typical gap in the region. Within ±{model.flags.fair_band_z.toFixed(2)} is <b>fair</b> (the middle 80%), beyond that <b>priced high</b> or <b>priced low</b>, and beyond ±{model.flags.check_z} <b>check</b>.</p>
          </div>
          <div>
            <h3>What it can't see</h3>
            <p>Exact location, floor, view, building age and condition are not in the listings, so about a quarter of price variation is unexplained. A low verdict can be a real bargain or a missing detail. Asking prices, not sale prices; apartments, penthouses and duplexes only.</p>
          </div>
        </div>
      </section>
      <footer className="band small">
        <div className="wrap">Bole vs. Yeka apartment pricing study · KDDM course project · model from notebook 04 (<code>results/pricing_model.json</code>, created {model.created}).</div>
      </footer>
    </>
  );
}
