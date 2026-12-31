# Real updates in the data we hold: rule and list, written before any score of a pair was looked at

30 December 2026. Exploratory: the sets were opened long ago, only this list is new.

**Rule.** Old and new model come from the same developer, belong to the same product line and size, and the new one is the next release that is in the set
(the name differs by version or date), or the maker's own named replacement for the old one. Same way of calling (with or without the calling interface).
A longer-context version, a merge, or a different training step of the same version is not an update.

**Question.** A test on one pool of questions says how much better or worse the update is. How far does that difference move on another pool, beyond what
the draw of questions explains? Is it smaller for real updates than for any two models?

**Pools.** MMLU-Pro (its own questions to the added ones), MMLU (science to humanities), HellaSwag (ActivityNet to WikiHow), function calling (written by the
makers of the leaderboard to sent in by users; only the kinds `simple` and `multiple`, which both have), coding problems (LeetCode to AtCoder).

The list is in `python/update_check.py`.
