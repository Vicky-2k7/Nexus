# NEXUS model card

## Five ranking methods

1. Popular ranks by the number of training profiles that selected each item, divided by the maximum count.
2. Content uses a track feature of weight 1.6 and two unit-weight tags. Normalize each vector and take pairwise dot products. Sum similarities to positive choices and scale by the row maximum.
3. Co-likes uses cosine similarity between columns of the binary training matrix. It removes the diagonal before pooling earlier choices. This is an item-based collaborative filter.
4. Neural uses a 60 → 16 → 60 feedforward network with a tanh bottleneck. During training, mask about 35% of the positive entries. Reconstruct choices using binary cross-entropy with logits only on entries that are not already visible. Use Adam at learning rate 0.035 for 65 full-batch CPU epochs with Torch seed 123. Inference uses the full observed profile. Similarity-map embeddings are columns of the first learned weight matrix.
5. Hybrid weights popularity at 8%, metadata at 32%, co-likes at 30% and neural scores at 30%. These fixed weights are a design choice. The scores are not calibrated probabilities.

## Personal ranking

With no positive choices, missing signals start from popularity. Topic selections replace the content score for an empty profile. Once there are positives, explicit topic membership receives 58% of the content component and item similarity gets the remainder. For unseen items or profiles containing only unseen items, collaborative and neural components fall back to metadata. Unseen items have no learned neighbours. Zero-norm vectors are handled safely.

Like and Finish are positive inputs. Save and Hide exclude an item without making it a positive. Only one state is stored per project. A repeated action clears it. Every marked item leaves the feed but remains available from the catalog or shelf. A chosen level restricts the candidate set.

At each selection subtract the variety coefficient times the highest metadata similarity to an earlier pick. Select the best remaining candidate with item ID as the tie-breaker. Removing a single signal in the preview renormalizes the other weights, then reruns selection. The original feed remains unchanged.

## Benchmark

For each profile, score every project using its observed choices. Exclude those choices and take five results for each method. The benchmark does not use local profile preferences, filters or diversity penalties. No held-out item contributes to that user's training vector. Other users may have selected it. This is a within-profile evaluation, not a global time split or test of new users.

| Method | Hit@5 | Recall@5 | MRR@5 | Coverage@5 |
|---|---:|---:|---:|---:|
| Popular | 45.47% | 26.33% | 0.261 | 23.33% |
| Content | 61.25% | 37.42% | 0.355 | 100% |
| Co-likes | 58.75% | 36.25% | 0.374 | 68.33% |
| Neural | 54.69% | 32.50% | 0.345 | 70% |
| Hybrid | 67.34% | 42.27% | 0.440 | 100% |

These results are from the built-in synthetic cohort. Hit rate counts profiles with at least one match. Recall averages the share of the two withheld items retrieved. MRR averages the reciprocal rank of the first match, with zero for no match. Coverage counts distinct recommended items divided by 60.

If a profile's two withheld projects appear at ranks two and four, its hit is 1, recall is 1 and reciprocal rank is 0.5. If only the second-ranked project matches, recall is 0.5 and reciprocal rank remains 0.5.

The generator rewards topic similarity by design. Unobserved interactions are treated as negatives in the neural objective even though they may reflect lack of exposure. The training loss curve is not a test metric. No claim about project completion, motivation or real learning outcomes follows from this experiment.
