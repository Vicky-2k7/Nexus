# NEXUS · A personal project recommendation engine

## Product brief

Build a complete offline desktop application for a student deciding what to build next. Provide genuinely useful project briefs across the existing LevelUp curriculum. Make the ranking process visible, reproducible and open to experimentation. The student should be able to change a preference, see a different shortlist, inspect why a particular project moved and test whether a complex model beats simple alternatives.

Use Python with Tkinter and Canvas, NumPy, SQLite, pytest and the neural-network mathematics covered by the roadmap. Prefer CPU PyTorch if it can be installed and verified. Otherwise implement the same small feedforward network with explicit NumPy gradients and numerical gradient tests. Keep all dependencies mapped to a specific skill. No hosted model, external account, GPU, API key or telemetry. Document AI assistance without adding automated co-author credits.

## User experience

- Start with an instantly usable ranked feed. A cold profile should receive popular, varied ideas. Offer explicit topic interests, skill level filtering, and a diversity control. Explain what happens when the profile is empty.
- Curate at least 50 distinct practical project briefs. Include difficulty, track, related tags, a deliverable, an acceptance check and a realistic edge case. Provide searchable catalog access regardless of ranking. Use readable typography and both light and dark themes. Avoid empty controls and fake numbers.
- Allow local profiles, likes, dismissals, saving for later and marking projects completed. Persist actions immediately. Make it possible to undo a wrong choice and rediscover dismissed projects. Never recommend hidden or completed items. Avoid cross-profile state leakage.
- Show the reason for each recommendation in plain language. Break down the popularity, content, collaborative and neural signals. Let the user remove a signal temporarily and compare rankings. Clearly distinguish a ranking score from a probability of success.
- Display a clickable similarity network. Distinguish items that share tags from items associated in interaction history. Show cold-item behaviour. Provide an accessible table equivalent and navigation back to the original item.
- Keep a personal shelf and activity record. Include safe export, verified backups with a safety copy on restore, and session recovery after restart. Support keyboard navigation and window resizing.

## Ranking and evaluation

Use a seeded synthetic cohort with multiple latent interests, noisy selections, popularity effects and chronological interaction order. Label it on screen and in exports. Permit optional local CSV import of pseudonymous interaction sequences for known project IDs. Validate schema, ordering, length, IDs and duplicates. Do not imply that synthetic metrics prove real-world performance.

Implement a popularity baseline, metadata vector similarity, item-item collaborative filtering, a small trained neural model with a learned bottleneck, and a weighted hybrid. Use only training interactions for all fitted signals. Use deterministic tie-breaking. Handle zero norms, unseen items, no history, little history and exhausted candidate pools. Make the diversity trade-off inspectable. Use an explicit training loop with a loss history and local CPU execution. Keep Tk responsive during fitting. Support cancellation without changing the active model.

Hold out the last choices from each simulated sequence. Prevent these targets from entering model training, preprocessing and the observed profile. Exclude already observed training items when ranking in the benchmark. Measure hit rate, recall, reciprocal rank and catalog coverage at the same K for each method. Include denominators and a worked example. Freeze benchmark settings separately from personal exploration. State when the hybrid loses to a single method. Export the measured results and saved recommendations with dataset identity and configuration.

## Verification and release

Test numeric gradients or PyTorch updates, monotonic interaction ordering, split isolation under changed targets, deterministic fitting, candidate exclusion, cold profiles, invalid imports, profile switching, undo, cancellation, database recovery and output integrity. Independently calculate ranking metrics on a small fixture. Exercise desktop workflows with real controls at two sizes, including keyboard and mouse. Repeat after fixes. Check a fresh installation, a second offline launch and a clean extracted release. Distinguish simulated dialogs, skipped tests and real checks in the test report.

Deliver the working source ZIP, this prompt, Windows launcher, Linux instructions, dependency pins, automated tests, architecture, dataset contract, model card, roadmap mapping, guided exercise and interview material. Keep runtime databases, private files and deployment links out of Git. Publish only to an authorized dedicated NEXUS repository after verification.
