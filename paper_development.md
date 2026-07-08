# Paper Development History

## Working Title

*Can Public Itinerary Traces Reconstruct Representational Tourist Mobility Structures? A Validation-Oriented Markov Network Study of Cebu, Philippines*

## 1. Initial Research Problem: Public Data as a Practical Substitute

The earliest version of the study began from a practical methodological gap. Tourist-mobility research often depends on GPS traces, mobile-phone data, platform records, or proprietary mobility datasets. These data are difficult to access, especially for destinations and researchers working in resource-constrained or Global South contexts.

The initial question was straightforward:

Can publicly available digital traces approximate tourist movement between attractions?

At this stage, the paper was primarily a feasibility exercise. It proposed using public sources such as Google Maps or Tripadvisor review traces, OpenStreetMap attraction data, Wikivoyage itineraries, and tourism websites to infer attraction-to-attraction transitions. The proposed method was computationally plausible, but the conceptual foundation was still underdeveloped.

The main weakness of this first stage was that "approximation" was not yet defined. The study risked implying that public traces could stand in for actual tourist movement without specifying what kind of similarity, validity, or inferential standard would make that claim defensible.

## 2. Case Focusing: Cebu as the Empirical Setting

The project then narrowed from Philippine tourism in general to Cebu. This was a significant conceptual move because Cebu provides multiple tourism mobility regimes within one provincial system:

- Metro Cebu heritage and gateway mobility
- Mactan airport, shrine, and resort mobility
- South Cebu marine, waterfall, and adventure corridors
- North Cebu and island extensions
- Upland and heritage-town routes

This case selection made the study more than a generic demonstration of Markov chains. Cebu allowed the paper to ask whether public traces reproduce recognizable tourism corridors, gateway dependencies, and spatial concentration patterns.

The Cebu focus also made the spatial justice argument more concrete. Instead of discussing tourism mobility abstractly, the paper could examine whether represented routes concentrate attention in already visible areas or distribute mobility across less-visible municipalities.

## 3. Data Strategy: From Harvesting Public Traces to Building a Reproducible Dataset

The next stage translated the idea into a reproducible data workflow. The dataset was organized around:

- attraction and gateway nodes
- public source records
- ordered itinerary sequences
- directed transition edges
- Markov transition probabilities
- node-role and spatial concentration diagnostics

This was an important methodological advance because the study moved from "public data might be useful" to "public data can be converted into auditable analytical objects."

The unit of analysis also became clearer. The paper no longer treated attractions, routes, tourists, and itinerary documents interchangeably. The primary unit became the ordered attraction-to-attraction transition, while itinerary sequences became the source structure from which transitions were derived.

## 4. First Conceptual Reframing: From Approximation to Representational Fidelity

The first major conceptual breakthrough was the shift from "approximation" to "representational fidelity."

The early framing asked whether public traces approximate tourist movement. The stronger framing asks whether public traces reconstruct a structurally coherent representation of tourist mobility.

This distinction matters because public itineraries are not direct behavioral records. They are curated, selective, platform-mediated, and visibility-conditioned. A travel guide or itinerary does not prove that a tourist moved from one attraction to another. It shows that public tourism information represents that movement as plausible, recommendable, or conventional.

Representational fidelity therefore became the paper's core epistemic construct. It allowed the study to avoid the hidden assumption:

publicly documented movement equals actual aggregate tourist movement.

Instead, the manuscript now asks:

Under what conditions can public traces reconstruct statistically non-random, geographically coherent, and partially stable representations of tourism mobility?

## 5. Theoretical Reconstruction: Markov Chains as Measurement, Not Theory

A second major conceptual advance was separating the analytical tool from the theoretical explanation.

Earlier drafts risked treating Markov chains as if they were the theory of tourist movement. The revised framework positions Markov chains as a measurement device. The theory now comes from four linked bodies of thought:

- tourism mobility systems theory
- spatial interaction theory
- network centrality logic
- digital visibility mediation

This reframing improved the manuscript substantially. It clarified that transition probabilities do not explain themselves. They must be interpreted through mechanisms such as distance friction, route bundling, attraction complementarity, gateway dependence, transport accessibility, and digital visibility.

The conceptual model therefore evolved into a layered framework:

1. Spatial structure shapes feasible movement.
2. Attraction function shapes route bundling.
3. Digital visibility mediates what becomes publicly represented.
4. Public traces generate an observed transition network.
5. Representational fidelity evaluates whether that network is coherent, stable, and interpretable.

## 6. Hypothesis Compression: Matching Inference to Pilot Scale

The manuscript initially developed a broad set of research questions and six hypotheses. These included distance decay, gateway centrality, visibility amplification, corridor concentration, sparse-source instability, and inflated apparent centrality.

The final audit recognized that this was too ambitious for the pilot dataset. The empirical base contains a small corpus of itineraries, a limited number of edges, and sparse node coverage. The paper therefore compressed its formal inferential ambition.

The revised version keeps four formal expectations:

- H1: transition frequency decreases as inter-attraction distance increases.
- H2: within-corridor transitions occur more frequently than cross-corridor transitions.
- H3: digitally prominent attractions generate disproportionately higher observed transition frequency.
- H4: transitions derived from low-diversity sources exhibit lower stability under resampling.

Gateway roles and inflated apparent centrality remain in the interpretation, but they are no longer overpresented as formal hypotheses. This improved inferential discipline and aligned the paper's claims with the dataset's actual scale.

## 7. Validation Architecture: From Description to Audit Logic

The strongest methodological development was the construction of an explicit validation architecture.

The paper moved beyond reporting transition matrices and centrality measures. It now evaluates public-trace reconstruction through five representational fidelity benchmarks:

- spatial coherence
- network concentration
- source diversity
- bootstrap stability
- external validation availability

This transformed the manuscript from a descriptive network analysis into a validation-oriented computational tourism study.

The success condition is now explicit:

A public-trace mobility reconstruction is considered successful when it reproduces statistically non-random, geographically coherent, and bootstrap-stable transition structures consistent with independently recognizable tourism corridors, even in the absence of direct behavioral tracking data.

This definition appears in the Introduction, Conceptual Framework, and Conclusion. It gives the manuscript a clear evaluative standard.

## 8. Analytical Reconstruction: Separating Structure From Visibility

A later audit identified a serious issue in the original regression model. The model used transition count as the outcome and source diversity as a predictor. This created potential circularity because source diversity is partly built into the observation process. In effect, the model risked predicting repeated transitions using repeated visibility.

The revised manuscript separates the analysis into two models:

Model A is a structural mobility model. It predicts represented transition frequency using distance, same-zone membership, gateway-origin status, and attraction-category similarity. It excludes source diversity.

Model B is a visibility mediation model. It predicts source diversity as an observation-process outcome using spatial and attraction-position indicators.

This revision better matches the theory. Visibility does not simply replace spatial structure. It mediates what becomes observable in the public-trace network.

## 9. Spatial Justice Operationalization

Spatial justice initially functioned mainly as an interpretive frame. The paper discussed concentration, peripheralization, visibility, and unequal route attention, but it did not yet operationalize justice directly.

The final revision added municipality-level visibility indicators:

$$
V_m = \frac{T_m}{\sum_{k=1}^{n} T_k}
$$

where $T_m$ is the municipality's total incoming plus outgoing transition activity.

The paper now reports:

- municipality visibility ratio
- municipality visibility Gini
- municipality omission rate
- bottom-half visibility share

This does not turn concentration into justice by itself, but it makes the spatial justice argument empirically accountable. The paper can now show how public route representation is distributed across municipalities rather than only asserting that concentration matters.

## 10. Stationarity Downgrade

The stationary distribution section was also revised conceptually. Earlier versions risked implying long-run stochastic equilibrium, which is dangerous because the pilot network is sparse, terminal-heavy, representational, and not necessarily ergodic.

The revised manuscript downgrades stationarity to an artificial retention sensitivity diagnostic. The self-retaining terminal-node assumption is now framed as a closure device, not a behavioral assumption.

This prevents the paper from overclaiming long-run destination dominance. Stationarity now serves only to identify where probability mass accumulates under an artificial terminal-closure scenario.

## 11. Results Reorganization: From Diagnostics to Cumulative Argument

The Results section originally read as a sequence of diagnostics:

- transition table
- map overlay
- zone concentration
- node roles
- entropy
- regression
- visibility
- robustness
- null models

The final structure was reframed around a cumulative analytical argument:

1. The network is structured.
2. The network is concentrated.
3. Visibility mediates representation.
4. The network is partially stable but incomplete.

This makes the Results section more publication-ready. The diagnostics now support an argument rather than appearing as separate computational outputs.

## 12. Central Contribution

The paper previously had too many possible contributions:

- public-trace reconstruction
- Markov modeling
- visibility mediation
- reproducibility
- spatial justice
- Cebu tourism analysis
- validation benchmarks

The final version centers one contribution:

validation-oriented representational mobility reconstruction under data scarcity.

Everything else now supports that contribution. Markov chains provide the transition measurement. Network analysis provides the structural vocabulary. Spatial justice provides the distributional interpretation. Visibility mediation explains why the public-trace network may be biased.

## 13. Current Intellectual Position

The manuscript is now best understood as an upper-tier pilot study rather than a definitive empirical account of tourist movement in Cebu.

Its strongest claims are:

- Public itinerary traces can be transformed into a reproducible transition network.
- The Cebu public-trace network is non-random and geographically coherent.
- Represented mobility is concentrated in a limited set of corridors and municipalities.
- Digital visibility mediates what appears as mobility structure.
- The reconstruction is useful for exploratory mobility auditing but not yet sufficient for behavioral generalization.

Its remaining limitations are:

- small pilot corpus
- sparse edge structure
- no external behavioral benchmark
- source and platform visibility bias
- limited ability to infer actual tourist movement frequencies

## 14. Development Summary

The paper evolved through four major conceptual shifts:

1. From public-data feasibility to representational mobility reconstruction.
2. From Markov chains as the main idea to Markov chains as a measurement device.
3. From descriptive network analysis to validation-oriented fidelity assessment.
4. From broad theoretical ambition to a focused contribution under data scarcity.

The mature version of the paper no longer asks whether public traces simply approximate tourist movement. It asks when public traces can reconstruct a coherent, auditable, and explicitly bounded representation of tourism mobility.
