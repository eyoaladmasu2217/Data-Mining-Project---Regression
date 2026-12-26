import { useState } from "react";
import model from "./pricing_model.json";
import { judge, validate, whatIf } from "./pricing.js";
import { DEFAULT_FORM, PRESETS } from "./presets.js";

const fmtM = v => (v / 1e6).toFixed(2) + "M";
const VERDICTS = {
  within: "Inside the band", high: "Above the band", low: "Below the band",
  check: "Large difference", outside: "Outside study prices",
};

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

function Gauge({ result, price }) {
  const { low, high, predicted } = result;
  const max = Math.max(high, price) * 1.08;
  const pos = v => (100 * v / max) + "%";
  return (
    <div className="gauge">
      <div className="zlab"><span>0 ETB</span><span>{fmtM(max)} ETB</span></div>
      <div className="track" aria-hidden="true">
        <i className="range" style={{ left:pos(low), width:pos(high-low) }} />
        <div className="mid" style={{ left:pos(predicted) }} />
        <div className="pin" style={{ left:pos(price) }} />
      </div>
      <p className="small">The shaded band shows the estimated range. The thin line marks the regression estimate and the thick pin marks the asking price.</p>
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
  const [form, setForm] = useState(DEFAULT_FORM);
  const set = (key) => (value) => setForm(f => {
    return { ...f, [key]: value };
  });
  const onField = (key) => (e) => set(key)(e.target.type === "checkbox" ? e.target.checked : e.target.value);

  const price = Number(form.price);
  const problems = validate(model, form);
  if (!Number.isFinite(price) || price <= 0) problems.push("Enter a positive asking price in ETB");
  const result = judge(model, form);
  const rows = result ? whatIf(model, form) : [];
  const region = model.regions[form.region];
  const nListings = model.regions.Bole.n + model.regions.Yeka.n;
  const range = (n) => Array.from({ length: n }, (_, i) => i + 1);

  return (
    <>
      <header className="band head">
        <div className="wrap">
          <div className="eyebrow">BOLE / YEKA · {model.period} · REGRESSION DEMO</div>
          <h1>How does this asking price compare?</h1>
          <p className="lede">Explore a regression fitted to {nListings.toLocaleString("en-US")} Jiji apartment listings. It describes advertised prices in one month. It cannot establish sale prices or market value. Studios and government condominiums are excluded.</p>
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
                  <input id="area" step="any" type="number" min={region.ranges.area_sqm[0]} max={region.ranges.area_sqm[1]} value={form.area_sqm} onChange={onField("area_sqm")} />
                </div>
                <div>
                  <label htmlFor="bed">Bedrooms</label>
                  <select id="bed" value={form.bedrooms} onChange={onField("bedrooms")}>
                    {range(region.ranges.bedrooms[1]).map((n) => <option key={n}>{n}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="bath">Bathrooms</label>
                  <select id="bath" value={form.bathrooms} onChange={onField("bathrooms")}>
                    {range(Math.max(region.ranges.bathrooms[1], +form.bathrooms)).map((n) => <option key={n}>{n}</option>)}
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
                  <input id="photos" type="number" min={region.ranges.photo_count[0]} max={region.ranges.photo_count[1]}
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
                  {[["offplan", "Construction in progress"], ["payment", "Payment plan"], ["penthouse", "Penthouse or duplex"],
                    ["title_deed", "Title deed (ካርታ)"], ["amenity", "Generator or lift"]].map(([key, label]) => (
                    <label key={key}><input type="checkbox" checked={!!form[key]} onChange={onField(key)} /> {label}</label>
                  ))}
                </div>
              </fieldset>
              <div className="price">
                <label htmlFor="price">Asking price (ETB)</label>
                <input id="price" type="number" min="1" step="any" value={form.price} onChange={onField("price")} />
                <div className="hint">{price > 0 ? `${fmtM(price)} ETB` : ""}</div>
              </div>
            </form>
            <div className="presets" aria-label="Illustrative examples">
              {PRESETS.map((p) => (
                <button key={p.label} type="button" onClick={() => setForm({ ...p })}>{p.label}</button>
              ))}
            </div>
            <p className="small">Try an example from the December sample.</p>
          </section>

          <section aria-live="polite">
            {result ? (
              <>
                <div className={`verdict ${result.flag}`}>
                  <div className="big vword">{VERDICTS[result.flag]}</div>
                  <p className="vline">{result.flag === "outside" ? "The price or price per m² falls outside the cleaning limits. No comparison label applies." : result.flag === "check" ? "The gap exceeds three regional error standard deviations. The model cannot explain why." : "Compared with the December regression for " + form.region + "."}</p>
                  <div className="figs">
                    <div><b>{fmtM(result.predicted)}</b><span>Fitted asking price (ETB)</span></div>
                    <div><b>{fmtM(result.low).replace("M", "")}–{fmtM(result.high)}</b><span>Empirical band (ETB)</span></div>
                    <div><b>{price > result.predicted ? "+" : ""}{((price / result.predicted - 1) * 100).toFixed(0)}%</b><span>Asking vs fitted</span></div>
                  </div>
                </div>
                {result.flag !== "outside" && <Gauge result={result} price={price} />}
                <p className="support"><b>{result.support < 10 ? "Sparse sample · " : ""}{result.support} listings</b> in {form.region} share this bedroom count, unit category and 50 m² area bin. This count describes sample support only.</p>
                <p className="small">The band covered {(region.coverage * 100).toFixed(1)}% of held-out {form.region} listings overall. Coverage varies by subgroup. Exact neighbourhood, floor and condition are unavailable.</p>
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
            <h2>How the fitted estimate changes</h2>
            <WhatIfBars rows={rows} />
            <p className="small">Each bar changes one detail and keeps the rest. These associations cannot predict the return from a renovation or uploading more photos.</p>
          </div>
        </section>
      )}

      <section className="band">
        <div className="wrap cols">
          {Object.entries(model.regions).map(([name,r]) => (
            <div key={name}>
              <div className="stat">{r.r2.toFixed(3)}</div>
              <h3>{name} · log-price R²</h3>
              <p>{r.n} listings. Median absolute percentage error averaged {r.mape.toFixed(1)}% across five grouped folds.</p>
            </div>
          ))}
          <div><h3>Reading the estimate</h3><p>One equation shares slopes across both sub-cities and adjusts for region. Exponentiating fitted log price gives a geometric estimate. R² describes variation in log asking prices.</p></div>
          <div><h3>Reading the band</h3><p>The width uses the 80th percentile of absolute log errors for the region and predicted price tier. Similar descriptions stay together during validation.</p></div>
        </div>
      </section>
      <footer className="band small"><div className="wrap">KDDM · {model.period} snapshot · Notebook 04 · Model v{model.version}</div></footer>
    </>
  );
}
