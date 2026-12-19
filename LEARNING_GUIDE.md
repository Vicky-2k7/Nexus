# Five independent experiments

1. **Cold start.** Create a blank profile and record its first five ideas. Choose one topic. Which item moved furthest? Explain which component changed.
2. **Collaborative filtering.** Use the sample CSV. Exclude the last two positions per profile. For two items, count the profiles that chose each and the profiles that chose both. Divide the overlap by the square root of the product of the two counts. Compare with Co-likes after importing the sample.
3. **Neural representation.** Draw the input, bottleneck and output sizes. Explain why the network cannot simply copy every visible choice to minimize the loss. Compare its neighbours with the content map.
4. **Diversity.** Keep the same positive choices and change variety from zero to 60. Identify the first rank that changes. Calculate the penalty using the closest previously ranked item.
5. **Evaluation.** Write your own tiny benchmark with three profiles. Calculate all four metrics manually before running measure(). Then write a test where you shuffle only the held-out pairs. The fitted weights must remain unchanged.

Try one experiment at a time. Keep the code under test unchanged until you have written down your prediction.
