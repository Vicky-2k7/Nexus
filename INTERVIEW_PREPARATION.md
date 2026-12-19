# Interview practice

**What is the difference between content and collaborative filtering?** Content compares project descriptions represented by track and tags. Co-likes compares which training profiles selected each project. Two projects can share an audience without sharing a topic.

**Why is a hidden layer useful?** It compresses a sparse 60-entry choice vector into 16 learned values. The decoder uses that representation to score missing choices. Similarity between learned item vectors is a model property, not a ground-truth relationship.

**How was leakage checked?** The last two selections are separated before fitting. A regression test changes only those targets and verifies unchanged popularity, co-like similarities, losses and neural parameters. Metrics can still change.

**Why can a simple method beat PyTorch?** The simulator has strong topic preferences. Metadata directly exposes those relationships. The network must infer them from sparse observations. On the default data, content alone beats neural hit rate.

**Why is recall lower than hit rate?** One correct project is enough for a hit. Each profile has two targets, so retrieving only one earns half recall. Coverage instead asks how much of the catalog appears anywhere.

**How does feedback change the model?** Personal feedback changes the live input vector. Fitting a new cohort version is a separate action. Undo restores a previous local state. Saved items are excluded without being treated as likes.

**What would make the evidence stronger?** Evaluate on appropriately consented, representative interaction data with genuine chronology. Compare by profile history length. Use a separate validation split before tuning weights. Do not reuse the final benchmark as a tuning target.

**What is your own contribution?** Explain the AI assistance accurately. Before claiming independent mastery, demonstrate a similarity calculation, reproduce a metric and add a regression test without help.
