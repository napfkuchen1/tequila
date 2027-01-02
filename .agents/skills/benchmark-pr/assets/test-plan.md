# Test plan: PR {{NUMBER}}, {{TITLE}}

| | |
|---|---|
| Head commit | {{COMMIT}} |
| Branch | {{BRANCH}} |
| Measured against | {{main, with its commit}} |
| Engine | {{Native}} |
| Plan made on | {{DATE}} |
| Mode | {{analysis or complete}} |

## What it changes

{{Three to six sentences: what is different, when it acts, which switch it has, how the log shows it.}}

**Description and code differ in:** {{each point, or "nothing found"}}

## Risks of building it

{{Each with its file, or "none found in N files".}}

## What the author claims

| Claim | Card | Size and settings | Scene | Runs | Result |
|---|---|---|---|---|---|
| {{claim}} | {{card}} | {{settings}} | {{scene}} | {{number, or not stated}} | {{result}} |

**Measured by others:** {{who, on which card, with which result, and the link; or "nobody"}}

## Hypotheses

| | Prediction | Because | Wrong if |
|---|---|---|---|
| H1 | {{prediction}} | {{reason from the code}} | {{what would refute it}} |
| H0 | Nothing that can be measured changes | {{reason}} | the chosen measure differs by more than chance |

## Scenarios

| Scenario | Command | Measure that decides | Answers | Minutes |
|---|---|---|---|---|
| Main | `{{command}}` | {{measure}} | {{H1}} | {{minutes: from --plan, or 2 for each run of series.py}} |

Runs of each side: {{number}}. Left out, and why: {{scenarios}}

## Before the runs

- [ ] A person read the risks and agreed to this commit
- [ ] A person agreed to the time on the PC
- [ ] Nothing else uses the PC

Agreed by: {{who, and when; or "not yet"}}
