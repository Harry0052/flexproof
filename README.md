# FlexProof

[![CI](https://github.com/Harry0052/flexproof/actions/workflows/verify.yml/badge.svg)](https://github.com/Harry0052/flexproof/actions/workflows/verify.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-informational)](LICENSE)

**Live demo:** <https://harry0052.github.io/flexproof/>

**Mirror:** <https://flexproof-meter-replay.harrymalhi.chatgpt.site/>

Language: **Python 3.11+** (standard library only). The public demo is a static site written by that Python program. The browser page loads no third-party scripts.

On 15 February 2017, 14:00–17:00, the BDG2 office meter `Panther_office_Catherine` used **154.3098 kWh** against a same-hour median baseline of **175.8739 kWh** (**+21.5641 kWh**). **9 of 16** earlier Wednesday windows, fit the same way from earlier readings only, were at least that far off. The sensitivity range **−21.84420 to +75.85465 kWh** crosses zero, so the sign is not robust. Interval RMSE on those 16 windows is **9.1578 kWh** for the median and **9.3695 kWh** for the mean (normalized RMSE **15.2442%**, signed bias **+2.2366%**). Source: Miller et al., Scientific Data (2020), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), 14,155 measured hours. Details and the pin are in [validation](docs/validation.md) and [data sources](docs/data-sources.md).

![FlexProof demo. The first screen states that 9 of 16 earlier Wednesday afternoons were at least as far from the baseline as the 15 February 2017 window of +21.5641 kWh.](docs/demo.png)

GitHub Pages is published by [`.github/workflows/pages.yml`](.github/workflows/pages.yml) with `actions/configure-pages`, `actions/upload-pages-artifact`, and `actions/deploy-pages`. The site is built for base path `/flexproof/`. An admin still has to set Pages → Build and deployment → Source to **GitHub Actions** (`build_type=workflow`) and set the repository website to `https://harry0052.github.io/flexproof/`. The token used for this change received HTTP 403 on both API calls, so those two settings are unchanged. Until that save, the mirror above is the working public URL.

```sh
make demo
```

Open <http://127.0.0.1:8000>. The first build downloads and verifies the upstream Building Data Genome 2 electricity archive (174,977,911 bytes). Later builds reuse that file. No account, API key, or installed Python package is required. Node is used only by the JavaScript syntax check.

## Review your own historical readings

Provide an hourly `timestamp,kwh` CSV with explicit ISO 8601 offsets:

```sh
PYTHONPATH=src python3 -m flexproof readings.csv --start "$WINDOW_START" --hours 3
```

UTC normalization distinguishes the repeated fall daylight-saving hour. The declared reporting window is half-open. The public release shows the BDG2 timestamp labels as published rather than inventing source UTC offsets.

## How it works

```mermaid
flowchart LR
  A[Pinned meter CSV] --> B[Check size and SHA-256]
  B --> C[Read one building meter]
  C --> D[Predict from earlier same-weekday hours]
  D --> E[Signed comparison and historical-error sensitivity]
  E --> F[Browser, CSV, and replayable evidence JSON]
```

The primary model is the median of the prior 12 weeks' same weekday and hour, with at least six observations. A historical mean using the same observations is the reference comparator. Earlier pseudo-event windows measure forecast error against recorded electricity use. Those placebos are not curtailment events. The sensitivity band is the range implied by observed historical errors, not a confidence interval or a settlement interval.

`make verify` tests observed replay, duplicate and missing intervals, sign, frozen training, the 9-of-16 historical-error count, and disambiguated daylight-saving input. Continuous integration builds the same archive and also builds the `/flexproof/` Pages path.

See [data sources](docs/data-sources.md), [validation](docs/validation.md), [architecture](docs/ARCHITECTURE.md), and [foundation choices](docs/foundation.md). A useful next check is an independently verified site dispatch record, with weather and occupancy preregistered. This release does not dispatch equipment, attribute causality, claim payouts, or provide settlement estimates.
