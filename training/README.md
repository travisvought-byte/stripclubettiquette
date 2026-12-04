# New dancer training: how it's built

One training, a version for each state. `_build/training.py` builds them every time the site builds.

- `template.md` is what every state shares: the seven modules, scenarios, quiz, checklists and help lines. Slots look like `{{name}}`.
- `states/<state>.md` holds one state's law module and every line that depends on its law.
- The build writes `guides/dancer-training-<state>.md`, the state picker `guides/dancer-training.md`, and the generated state sections of `guides/laws-by-state.md`. Don't edit those by hand; edit the template or the state file.

## A state file

It starts with `key: value` lines, then sections that each start with a line `@@ slot`. Links are written as if the file sat in `guides/`. See `states/ohio.md` for a full example.

| Key or slot | What it holds | Required |
|---|---|---|
| `name`, `code` | State name and postal code | Yes |
| `checked` | The date the sources were actually read, like `December 4, 2026` | Yes |
| `code_label` | What the law module was checked against, like `Texas's official statutes` | Yes |
| `liquor` | The state's word for a liquor license, like `liquor permit` | No (default `liquor license`) |
| `@@ work` | Module 1: contractor or employee, and what that means | No (default: contractor) |
| `@@ taxes` | Module 2: the first tax bullet, with the state's own income tax and any city tax | Yes |
| `@@ money` | Module 2: a state rule on fees, tips or wages, if there is one | No |
| `@@ law` | Module 5, the state's law in plain words, starting with what it was checked against | Yes |
| `@@ law_check` | Module 5's three check questions | Yes |
| `@@ scenario1` | Answer to the "a little extra" scenario | No (default) |
| `@@ scenario3` | Answer to "the grab" scenario | No (default) |
| `@@ quiz1`, `@@ quiz2`, `@@ quiz6` | Law questions in the quiz, with the answer in bold | Yes |
| `@@ quiz9` | A quiz question on who gets charged | No (default) |
| `@@ checklist` | Extra "before your first shift" items, like a city permit | No |
| `@@ ask` | Extra "ask your club" items | No |
| `@@ help` | State hotline lines, as `<li>` items | No |
| `@@ sources` | The official sources, one link per line | Yes |
| `@@ summary`, `@@ summary_sources` | Bullets and a sources line for the state's section of Laws by state | No |

## Rules for the law module

- Cite official sources only: the state's code or rules, its liquor or labor agency, its attorney general, a court, or a city's own code. News and blogs are leads, not sources.
- A page that won't load, asks for a bot check or refuses the request is not a source. Skip it.
- `checked` is the day the sources were read.
- Say plainly when the state has no statewide rule, and name the big-city rules a dancer is likely to work under.
- Plain words, short sentences. No legal advice, and no personal names.

## Pocket booklets

`print/pamphlet.py` makes a printable pocket booklet for every state file here (see `print/README.md`). The `print.yml` workflow runs it whenever `training/` changes on main, so a new state gets its booklet without anyone running the script. Each state's training page links its booklet ("Print the pocket version") on the first build after the booklet exists.
