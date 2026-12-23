# parque — repository instructions

- Product name: **parque**, lowercase. Preserve the English, dark, neutral visual identity. Reserve red/green for parking statuses; provide text labels.
- Zero additional financial expenditure until both MVP and investment. Do not add paid API, service, quota overage, billing or subscriptions. Document free-tier and licensing checks.
- Data First. Global geography; Moscow is only the initial demonstration viewport. Do not imply universal coverage.
- Real mode must contain only verified and lawfully usable source data. Do not present mapped facilities as individual spaces or free/occupied observations. Do not infer parking legality. Keep historical observation times distinct from processing times. Never represent invented availability, coverage or confidence as reality.
- Keep synthetic data in clearly labelled demo mode; synthetic results are not evidence of model performance.
- Separate discovery, availability and coverage; do not designate arbitrary circles as verified coverage. Unknown is a first-class status.
- Do not add cameras, download datasets, train models, or integrate unverified sources without separately validating actual accessibility, rights, budget and usefulness.
- Avoid premature backends and prediction, booking, payments or account systems. Preserve source/geometry/time provenance and model uncertainty.
- All application changes go through a feature branch and pull request toward `main`. Review before merge. Do not commit directly to main, force-push, merge, or publish unreviewed changes. Run `npm ci && npm test && npm run build` inside apps/web before opening a PR when possible.
- Update relevant decisions, architecture and source audit as changes are made. GitHub is the authoritative project record. Never publish secrets, personal data, or restricted datasets.
- Location is opt-in, client-only. Do not encourage interaction while driving or promise a free parking spot.
