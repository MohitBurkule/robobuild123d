# Reference-build struggles (shared tooling log)

Recurring problems seen while finishing the `ref/<robot>` builds (PRs 108-147), and the tooling/hint fix for each.

## 1. Wheeled robots claimed the 225 g walker limit
Seen: delta_v, ice_breaker_junior, stronghold and others declared `locomotion: "wheels"` / `"walker"` while
driving on wheels, so `mass.over` judged them against 225 g and a 400 g design looked only "a bit heavy".
Fix: `robot/checks/mass.py:is_roller`: any wheel/track word, unknown word, or a walker/shuffler that has a `wheel`
part is a roller (150 g). Only a real walker/shuffler (no wheels) keeps 225 g.
