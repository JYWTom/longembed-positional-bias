# Speaker notes: Lost in the Middle of the Embedding? Position-Controlled Evaluation of Long-Context Embedding Models

Target length: about 8–10 minutes (roughly 35–45 s per slide). Slide order, terminology and numbers follow the report draft (report/main.tex); sources: results/goldmoved/*, analysis/tables/*, analysis/p0_diagnostics.txt.

## Slide 1: Title

Hi, we are Karif, Tom and Darren. Our Track 3 project is a position-controlled evaluation of long-context embedding models. The question is simple: if we take one target sentence and move it to the start, the middle or the end of a long document, does the retriever still find that document? The dots show the idea: same document, same target, five controlled positions.

## Slide 2: One averaged score can hide a strong position effect

Embedding models now accept inputs of 4k to 32k tokens, through position interpolation with fine-tuning or training-free changes to rotary position encodings. LongEmbed measures how well they retrieve a long document from a short query. Its synthetic passkey and needle tasks hide one target sentence at a random position, and the benchmark reports accuracy averaged over positions and lengths. But an average over random positions can hide a strong position effect. So our question: does accuracy depend on where the target sits?

## Slide 3: Two hypotheses from our proposal

We test two hypotheses from our proposal, with the metrics fixed before any test run. H1: accuracy is lower when the target is in the middle, 25 to 75 percent, than at the edges, 0 and 100 percent. The primary statistic is the Middle-vs-Edge Gap, MEG; we also report Primacy and Recency separately so we can tell a real U-shape from primacy alone. H2: within a model, longer documents increase the variation of accuracy across positions, measured by Positional Variance, PV, with a noise floor.

## Slide 4: Position bias is known for LLMs and short embeddings

Three lines of work frame this. LongEmbed by Zhu and colleagues extends E5 and E5-Mistral to long inputs and is the benchmark and models we use; it reports aggregate scores over random target positions. Liu and colleagues found the lost-in-the-middle U-shape for generative language models. Lee and colleagues found that embedding models weight the beginning of the input more, on inputs of a few hundred tokens. We extend that question to 1k to 16k-token documents and measure it as retrieval accuracy rather than embedding change.

## Slide 5: Two synthetic tasks, three long-context models

We use LongEmbed's passkey and needle tasks. Passkey hides a name and a key in repeated filler sentences. Needle inserts one GPT-4-written fact into Paul Graham essays, and the query is a natural question about it. For every length there are 50 queries and a fixed pool of 100 candidate documents: 50 gold documents and 50 pure distractors. We evaluate three models with the LongEmbed configurations unchanged: two 110-million-parameter encoders extended to 4k, and the 7-billion-parameter E5-Mistral with NTK scaling up to 32k. Position conditions use 1k, 2k and 4k for all models, plus 8k and 16k for E5-Mistral.

## Slide 6: Remove the target, re-insert it at a controlled position

For each released document we remove the target, asserting no copies remain, and re-insert it once at a sentence boundary so that the number of model tokens before it is closest to p times the haystack length, for p of 0, 25, 50, 75 and 100 percent. P0 makes the target the first sentence and P100 the last. We re-tokenize the final input and check that every target token is inside the window the model keeps: all 11,000 position-controlled inputs passed, nothing was truncated, and realised positions are within 0.011 of p. On the right, the pool design. In the needle task all documents share the same essay, so rebuilding every document, all-moved, leaves distractors that differ only in the fact and makes retrieval easier than the released task. Our primary design is gold-moved: only the query's own gold document moves; the other 99 candidates keep their released text and embeddings.

## Slide 7: Our pipeline reproduces the paper within 2 points

Before any position run, we pushed the original released documents through our own pipeline at all eight lengths and required the length-averaged accuracy to be within two points of LongEmbed's Table 2. Five of six match to within 0.5 points, and E5-Mistral passkey is 1.8 points lower. One more thing this showed: the 4k models lose the target in 8k to 32k documents simply because the encoder truncates the input, only 9 to 55 of 100 targets survive, which explains most of their aggregate loss. On the right, our statistics: 10,000 paired bootstrap resamples over queries, MEG as the primary test, Holm-corrected over all 22 cells, an exact McNemar test of P0 versus P50, and a permutation noise floor for PV.

## Slide 8: A lost-in-the-middle U-shape that widens with length

Now H1. Each panel is one length for E5-Mistral on needle; the x-axis is where we put the target, the dashed line is the released random-position accuracy. Accuracy recovers at the end, 88 to 100 percent at P100, so this is a true U-shape: MEG is positive with Holm-corrected p below 0.001 at all five lengths, and both Primacy and Recency are positive. And it widens with length: MEG goes from 13.3 at 1k to 19.0, 31.3, 52.7 and 51.7 at 16k. At 16k the middle collapses: P50 and P75 fall to 24 and 6 percent while P0 and P100 stay at 82 and 88.

## Slide 9: Strong primacy, but no recency

The clearest effect overall is primacy: with the target as the first sentence, Acc@1 is 100 percent in 20 of our 22 cells, and 82 and 96 percent in the other two, E5-Mistral needle at 16k and 8k. But the two 110-million-parameter encoders do not recover at the end. On needle, P100 is 8 to 30 percent for E5-Base and 16 to 26 percent for E5-RoPE, the worst or near-worst position. So MEG supports H1 only for E5-Base at 2k and 4k, and is significantly negative for E5-RoPE at 1k and 2k. MEG alone understates the effect here: PV is 22 to 31 points, about three times its noise floor.

## Slide 10: Passkey is near ceiling; losses appear at the end

Passkey is close to ceiling for E5-RoPE and E5-Mistral at most lengths, so it shows little positional variation. E5-RoPE is at 100 percent everywhere except P100 at 4k, 88 percent; E5-Mistral only drops at the very end of 16k documents, to 80 percent. E5-Base shows the clearest effect, losing up to 44 points at P100 at 2k. The target sentence stands out from repetitive filler, so position matters less, and what is left is an end-of-document weakness rather than a middle one.

## Slide 11: Position effects grow with length for E5-Mistral

For H2 we compare lengths within one model on needle; lengths have different queries, so each is bootstrapped independently. Left: Positional Variance with its noise floor dotted; right: MEG. Within E5-Mistral, PV rises from 7.6 at 1k to 24.5 at 4k, 28.6 at 8k and 32.9 at 16k; the increase from 1k to 16k is 25.3 points, confidence interval 19.2 to 31.2, and MEG grows by 38.3 points. For the 110M models the evidence is mixed: E5-Base PV increases from 1k to 2k and 4k, by 8.6 and 8.9, but E5-RoPE shows no significant change. So H2 is supported for the largest model on the task that is not at ceiling, but not in general.

## Slide 12: Is P0 = 100% an artefact? No

A perfect score in almost every P0 cell called for checks. All embeddings have unit norm, query embeddings are bit-identical across conditions, the candidate order is identical, every rebuilt document has the same haystack and target as the released one, and recomputing the gold-moved scores from the cache reproduces the reported numbers. Most importantly, the effect is visible without any re-insertion. We grouped the untouched released documents by where the dataset generator happened to put the target. E5-Base needle accuracy is 91.7 percent when the target is in the first 10 percent of tokens, versus 44 to 48 percent after 40 percent. E5-RoPE drops from 100 to 43.5 percent in the last 10 percent, and E5-Mistral shows the same U-shape: 87.0 first, 61.5 to 71.7 in the middle, 82.1 last.

## Slide 13: Failures are near misses against a similar fact

What do the failures look like? They are near misses against a distractor with a similar fact. For E5-Mistral at 8k, the question about the volume of a cone retrieves its gold document at P0 with cosine 0.716, rank 1. At P25 the gold falls to rank 4, 0.616, behind the document about the volume of a rectangular prism. For E5-Base at 4k, the American Civil War question ranks the gold first at P0, but fifth at P100, 0.719, a thousandth behind a document about the Battle of Waterloo. Moving the target lowers the gold score only slightly, but topical distractors are so close that ranks change a lot.

## Slide 14: What these results do and do not show

Four limits. First, our claims are within-model: the three models differ in size, architecture and extension method at once, so we describe the recency difference but do not attribute it; one plausible factor is that E5-Mistral's last-token pooling sees the end of the text directly. Second, scale: 50 queries per cell, so one query is two points and intervals are often plus or minus 10 to 15 points. Third, both tasks are synthetic with one short, clearly delimited target, and MEG is coarse: it can be negative for a strongly position-dependent model, so read it with Primacy and Recency. Fourth, data terms: LongEmbed states no license, and the needle haystacks are copyrighted essays, so we release generation code and seeds, not modified documents.

## Slide 15: Conclusion

To conclude: moving one target sentence within its document changes retrieval accuracy by up to 92 points. All three LongEmbed models retrieve almost perfectly when the target comes first. The 7B E5-Mistral also favours the end and develops a lost-in-the-middle gap of about 50 points at 8k to 16k, while the 110M encoders lose most targets placed at the end. H2 holds for E5-Mistral on needle and is mixed for the smaller models. Aggregate random-position scores hide all of this, so we recommend that long-context retrieval benchmarks report position-resolved accuracy. Contributions are listed on the right; this is a draft for the team to confirm. Thank you.

## Slide 16: Fine-grained position sweep (exploratory)

After the main analysis we added six positions: 2, 5, 10, 90, 95 and 98 percent. The chart shows E5-Mistral on needle. The advantage of the start is only the very first sentence: at 8k tokens accuracy is 96 percent at P0 but drops to 2 percent at P5, lower than the middle, and then climbs back towards the end. The scores explain it: the gold document's similarity dips just below the best distractor. For the 110M models, E5-RoPE declines smoothly and E5-Base is irregular. The five positions we share with the main grid reproduce exactly, but this sweep was not pre-registered, so we treat it as descriptive. Details are in Appendix E of the report.

