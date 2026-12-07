# REFIT Data Cleaning and Washing-Machine Disaggregation

Take-home assignment (Junior Data Scientist, Flock Energy).
Pipeline that (1) cleans raw REFIT House 1 data, (2) explores washing-machine
use across several households in the official cleaned REFIT data, and
(3) trains and evaluates a model that estimates washing-machine power from the
household aggregate at 1-minute resolution.

> Status: work in progress, built in phases. See [INSTRUCTIONS.md](INSTRUCTIONS.md)
> for what each phase did and how to re-run it.

## Repository layout

```
src/                 Python scripts, one per pipeline step
notebooks/           Optional exploration notebooks
data/raw/            Downloaded REFIT archives + extracted files   (git-ignored)
data/clean/          Cleaned House 1 output                        (git-ignored)
data/processed/      Model-ready 1-min tables                      (git-ignored)
reports/figures/     Figures referenced from the docs              (committed)
DATA.md              Raw-data quality findings and cleaning decisions
RESULTS.md           Washing-machine EDA and model results
Recommendation.md    One-page utility-facing summary
INSTRUCTIONS.md      Per-phase log: what, why, commands, outputs, commits
```

## Setup and run

See the **Setup** section of [INSTRUCTIONS.md](INSTRUCTIONS.md).

## What was built

_TODO (Phase 5)_

## Assumptions

_TODO (Phase 5)_

## Preprocessing decisions

_TODO (Phase 5)_

## Validation design

_TODO (Phase 5)_

## Trade-offs

_TODO (Phase 5)_

## AI tools used

Claude Code (Anthropic) was used as a coding assistant. _Details TODO (Phase 5)._

## Possible improvements

_TODO (Phase 5)_
