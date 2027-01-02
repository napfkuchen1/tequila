{{Hi @AUTHOR, thank you for this pull request. One or two sentences: what was done, and the result of the main scenario with its +/-.}}

**Verdict on this PC: {{better, worse, no clear difference, inconclusive}}.** {{One sentence: for whom, and under which condition.}}

{{The lines Speed and Hardware of report.py for the main scenario, unchanged.}}

| | |
|---|---|
| Pull request | {{NUMBER}}, branch `{{BRANCH}}`, commit `{{COMMIT}}` |
| Measured against | `main` at `{{COMMIT}}`, {{nearest release}} |
| Engine | Native |
| Date | {{DATE}} |

## Main scenario

{{Output of report.py for the main scenario, unchanged, with --pc.}}

## Other scenarios

{{Output of report.py for each, in <details>. Or "none", and why.}}

## What the code and the log say

- **It acts when:** {{condition}}
- **It acted here:** {{yes or no, and how the log shows it}}
- **Picture:** {{same or different, how it was compared and by whom}}
- **Crashes:** {{none, or which version and where}}

## Hypotheses

| | Prediction | Answer | Why |
|---|---|---|---|
| H1 | {{prediction}} | {{confirmed, refuted or open}} | {{measured, read in the code, or assumed}} |

## Compared with the numbers in the description

{{A table of what differs: card, size, settings, scene, base, runs. Or "the description has no numbers".}}

## Not tested

{{Other cards, sizes, settings, long play, scenarios that were planned and left out.}}

## Questions

{{What the author could add, as questions. Or remove this section.}}

<details><summary>How to repeat this</summary>

```powershell
{{the commands, exactly as they were run, without paths of this PC}}
```

How the benchmark works: [docs/benchmark.md]({{link}})

</details>
