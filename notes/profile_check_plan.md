# Can a model's answer pattern say which way it will miss? (written before the first run, 30 December 2026)

Exploratory: all sets used here were opened before. It decides only whether a method built on skill profiles is worth developing.

**Question.** One line through all models leaves a typical error of K points for one model on questions from another pool. Is that error
foretold by *which* questions the model got right on the first set, for models of a developer that was not used in fitting?

**Data.** MMLU-Pro, questions from MMLU to other sources (134 open and 140 chat models); MMLU, science to humanities (both sets of models);
HellaSwag in both directions (355 models). Control: MMLU-Pro in random halves, where nothing should be gained.

**Methods, all fitted without the developer of the model that is predicted, inner choices also by developer:**
1. the line (what we have now); 2. the line plus shares right by category; 3. the line plus 2, 5 or 10 principal components of the answers;
4. the line plus ridge regression on all answers; 5. the same with other models of the same developer allowed (shows what kinship gives).

**What counts.** Mean square error with every developer counting alike, less the noise of the questions, as K.
- *Worth building on:* the best single method (chosen as one method for all sets, not per set) cuts K by a quarter or more on at least two of the three benchmarks.
- *Dead as a method without new answers:* it cuts K by less than a tenth on all of them.
- Between the two: say so, and decide with the owner.

**Second part.** The same with 10, 25, 50, 100 and 200 answered questions of the second set per model: how fast does the error fall
(a) with these answers alone, (b) line plus answers, (c) best method of the first part plus answers?
