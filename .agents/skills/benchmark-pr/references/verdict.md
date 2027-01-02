# The verdict

## For the pull request

| Verdict | When |
|---|---|
| **Better** or **worse** | `report.py` says so for the measure that was chosen in the plan, the runs count, the change acted, and the picture is the same |
| **No clear difference** | the difference is inside `+/-`. Always with the smallest difference this test could have seen |
| **Inconclusive** | the change did not act, too few runs count, the control differed, or the sides differed in more than one thing |
| **Cannot be measured** | outside of what the benchmark plays |

- **Only the chosen measure decides.** The tables have more than 20 lines, and with 95 % certainty about one in 20 looks like a difference by chance. The other lines are hints, and are called so.
- **Speed and hardware are two answers.** Give both, also if the chosen measure shows no clear difference, and also if nothing changed in one of them.
- **Better with a worse picture is not better.** Say both.
- **Faster, but more memory** is both: report the two next to each other and leave the choice to the maintainers.
- **Results that contradict each other** between scenarios are reported for each scenario, without a mean of them.
- **Always "on this PC".** One card says nothing certain about another.

## For each hypothesis

| Answer | When |
|---|---|
| confirmed | the prediction came true, and the log shows the reason |
| refuted | what was named as "wrong if" happened |
| open | neither. Say which test would decide it |

Numbers show *that* something changed, seldom *why*. Only the switch scenario shows that it was this change, and only the log or the code can show the mechanism. Everything else is an assumption.

## If the author measured something else

It is a difference between two tests, not a mistake of the author. In this order:

1. What differs: card, size, settings, scene, base commit, number of runs, limits that were on?
2. Could that explain it? Which of them can be tested here?
3. Ask for what is missing: number of runs, spread, settings, driver, log lines. Ask, do not accuse.
4. Offer one test that both can run, best the switch in one build.
