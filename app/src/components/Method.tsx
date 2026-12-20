import type { Dataset } from '../lib/types'
import { count, date, pct } from '../lib/format'

export function Method({ data }: { data: Dataset }) {
  const m = data.summary.match_eval
  return (
    <section className="panel prose" aria-labelledby="method-title">
      <h2 id="method-title">How this works</h2>
      <p>
        Every day the pipeline reads construction notices (CPV 45) from Find a Tender and Contracts Finder, rolls each procurement up to one project,
        and matches the companies that win work to the Companies House register. It is written in PySpark and SQL (dbt on DuckDB), with data tests on
        every model.
      </p>
      <h3>Matching companies</h3>
      <p>
        Most suppliers in tender notices have no company number, only a name. Names are normalised (case, punctuation, legal suffixes, “&amp;” vs
        “and”), compared with token-set and Jaro-Winkler similarity, and weighed with the postcode. A match of 0.90 or more is linked automatically;
        0.70 to 0.90 needs a person to check. Tested on the {count(m.suppliers)} suppliers that do publish a number (hidden during the test), automatic
        links were right {pct(m.auto_correct / m.auto_links, 1)} of the time.
      </p>
      <h3>Scoring</h3>
      <p>
        score = potential × p(win) × product fit. Potential is the contract value times an assumed materials share for its CPV group (framework
        ceilings count at a quarter). p(win) comes from the synthetic CRM's win history for the account's relationship tier. Product fit uses the most
        specific CPV code and keywords in the notice text. Every number is listed with its reason in the repository's decision pack.
      </p>
      <h3>Known gaps in the public data, handled in the open</h3>
      <ul>
        <li>Many suppliers have no identifier: matched with a published accuracy, weak matches flagged.</li>
        <li>Award notices go missing or arrive late: each buyer gets a data-health score.</li>
        <li>CPV codes are often generic: the notice text is read too, and mismatches flagged.</li>
        <li>Values are missing, shared across framework suppliers, or implausible: estimates are labelled and £100m+ values flagged to confirm.</li>
      </ul>
      <h3>Real and synthetic</h3>
      <p>{data.summary.synthetic_note} The supplier, its reps and its contacts are invented; contact details use example.invalid addresses.
        {data.summary.coverage.crm_as_of &&
          ` The CRM was generated once, from companies that had won work by ${date(data.summary.coverage.crm_as_of)}, and is kept fixed so the daily runs are comparable. Companies that win work after that date always show as missing from it, so the coverage figure drifts down over time.`}
      </p>
      <h3>Sources</h3>
      <p>
        Contains public sector information licensed under the Open Government Licence v3.0 (Find a Tender, Contracts Finder, ONS National Statistics
        Postcode Lookup and ITL1 boundaries). Contains OS data © Crown copyright and database right. Contains Royal Mail data © Royal Mail copyright
        and database right. Company data from the Companies House Free Company Data Product.
      </p>
    </section>
  )
}
