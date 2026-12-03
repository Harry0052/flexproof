# FlexProof

[**Open the public meter replay**](https://flexproof-meter-replay.harrymalhi.chatgpt.site/) · [MIT code](LICENSE) · [CC BY-SA meter extracts](docs/data-sources.md)

Reproduce a signed hourly electricity difference using measured observations and a frozen, prior-week baseline. Explore both reviewable and insufficient-evidence windows from one measured building meter.

```sh
make demo
```

Open <http://127.0.0.1:8000>. The initial build downloads and verifies the upstream Building Data Genome 2 electricity archive (175 MB). Following builds reuse the verified download. No account, API key or installed Python packages are required. Use Python 3.11 or later. Node is only used by the JavaScript syntax check.

## Review your own historical readings

Provide an hourly `timestamp,kwh` CSV with explicit ISO 8601 offsets:

```sh
PYTHONPATH=src python3 -m flexproof readings.csv --start "$WINDOW_START" --hours 3
```

UTC normalization distinguishes the repeated fall daylight-saving hour. The declared reporting window is half-open. The public release instead shows the BDG2 timestamp labels as published rather than inventing source UTC offsets.

## How it works

```mermaid
flowchart LR
  A[Pinned meter CSV] --> B[Check size and SHA-256]
  B --> C[Read one building meter]
  C --> D[Predict from earlier same-weekday hours]
  D --> E[Signed comparison and historical-error sensitivity]
  E --> F[Browser, CSV, and replayable evidence JSON]
```

The primary model is the median of the prior 12 weeks' same weekday and hour, with at least six observations. A historical mean using the same observations is the reference comparator. Earlier pseudo-event windows measure forecast error against recorded electricity use. Those placebos are not curtailment events. The sensitivity band is the range implied by observed historical errors, not a confidence or settlement interval.

`make verify` tests observed replay, duplicate/missing intervals, sign, frozen training, historical-error disclosure, and disambiguated daylight-saving input. The included CI independently builds and verifies the same archive. Optional GitHub Pages publication needs a GitHub repository with Pages enabled and `ENABLE_GITHUB_PAGES=true`.

See [data sources](docs/data-sources.md), [validation](docs/validation.md), [architecture](docs/ARCHITECTURE.md), and [foundation choices](docs/foundation.md). Next: validate against independently verified site dispatch records and preregister weather/occupancy effects. Present release does not dispatch equipment, attribute causality, claim payouts, or provide settlement estimates.
