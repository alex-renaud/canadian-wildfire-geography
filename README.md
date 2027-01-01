# Canadian Wildfire Geography
Historical wildfire exposure, population centres, and evacuation networks in Canada, 1972-2025

## Overview
This study examines spatial relationships between mapped burned areas, settlements, and transportation infrastructure across Canada. The central question is where fire has repeatedly reached the vicinity of population centres and what limitations and constraints must be considered when evaluating evacuation options.

54 years of mapped burned-area records have been combined with census geography, road network data, archived evacuation orders, traffic observations, and documented historical incidents. Geospatial analysis and network-based evacuation scenarios are used to investigate both the distribution of exposure and the practical distinction between being near a fire, having a connected road network and reaching an available destination.

## Research goals
- Describe the geographic and temporal distribution of mapped burned area overlap around population centres.
- Test how exposure assessments change with the observation period, buffer distance, and minimum overlap area.
- Examine the connectivity of selected road corridors and the effects of hypothetical disruptions, restrictions, demand, and throughput on modeled evacuation outcomes.
- Compare intervention choices under different budgets and assumptions.
- Use documented incidents and traffic to assess where model assumptions are supported, where they fail, and what additional field data is needed.

## Design & methodology
| Component | Approach |
| --- | --- |
| Historical exposure | Intersect mapped burn perimeters with 10 km buffers around representative points for 1,030 fixed 2021 Census population-centre parts. Union overlapping burn geometries before measuring area. |
| Sensitivity analysis | Compare exposure thresholds, selected-year buffer radii and a full-history rerun excluding records explicitly flagged as prescribed burns. |
| Retrospective screening | Rank centre parts using only earlier mapped seasons; hold rankings fixed over subsequent evaluation blocks and compare expected capture at equal review budgets. |
| External outcome comparison | Test historical data against independently collected B.C. archived fire-order geometry, with held-out 2022–2025 seasons. |
| Transportation analysis | Screen road network connectivity across all provinces and territories where data permit and model three selected road corridors: Jasper–Hinton, Lillooet–Kamloops and Fort Smith–Hay River. |
| Evacuation scenarios | Use assumed vehicle demand, departure windows, travel speeds, throughput and road disruptions to compare modeled arrival shares and hypothetical intervention portfolios. |
| Observational benchmarks | Compare assumptions with published incident records, directional traffic counts, downstream checkpoint passage and available receiving site observations. |

The national exposure panel contains 55,620 centre-part/year records. A positive record means that at least one mapped perimeter overlaps a buffer in that year. These units are geographic screening units, not people, distinct towns, settlement boundaries, or evacuation catchments.

## Key findings

### 1. Historical exposure varies with the definition used

| Exposure measure, 1972–2025 | Result |
| --- | ---: |
| Centre parts with any mapped overlap within 10 km in at least one year | 523 of 1,030 |
| Centre parts with overlap in at least five years | 161 |
| Positive centre-part/year records | 2,309 |
| Centre parts with at least 1 km² of mapped overlap within the buffer in at least one year | 174 |

Under the definition of any-overlap, 2024 had the highest annual count, with 167 centre parts. At a minimum overlap of 1 km², 2023 becomes the highest count, with 31 parts. Excluding records marked as prescribed burns leaves the 523 and 161 headline counts unchanged, but reduces positive part-years from 2,309 to 2,287.

### 2. Historical exposure is useful for screening, but has blind spots

At a fixed budget of 206 reviews (20% of the national panel), ranking centre parts by their preceding ten years of burn frequency captures roughly 56.0% of positive centre-part/year records from 2016–2025, compared with 20.0% under uniform review. When the outcome requires at least 1 km² of overlap, historical mean burned area captures 84.9% under the same budget.

However, 158 centre parts experienced overlap from 2016–2025 despite having no recorded overlap through 2015. The recent frequency rule allocates no review slots to those parts. Reserving some review capacity for places without qualifying mapped history improves their expected coverage but also reduces capture of recurring overlap.

### 3. Mapped connectivity and evacuation feasibility are different questions

Historical incident evidence demonstrates why a connected network alone is insufficient:

- During the 2023 evacuations in the Northwest Territories, Hay River became subject to its own evacuation order after receiving people directed there from Fort Smith.
- During the 2024 Jasper evacuation, public guidance directed people west, while access east was conditional in archived notices; the eastbound Jasper–Hinton pilot is therefore a stress test, not a reconstruction of that public evacuation.
- During the 2021 Lytton fire, records document a ferry outage associated with high water. A mapped ferry connection does not establish operating status, actual trips or available capacity.

Observed detector data also provide narrower tests of passage. At the Deh Cho Bridge in the Northwest Territories, 3,643 southbound vehicle passages were recorded on August 17, 2023. A simple one-to-one upstream excess-traffic benchmark predicted 3,860, approximately 6% high, but its predicted peak was three hours late. Accuracy in volume therefore did not guarantee accurate timing. This study also examines directional counts at Jasper, Hay River traffic comparisons, Fort McMurray convoy records and the transfer of traffic adjustments between two California fires.

### 4. Planning priorities depend on assumptions and goals

In the three modeled road pilots, hypothetical road closures, direction assumptions, throughput, and demand affect the simulated fraction of vehicle demand reaching a destination.

The budget experiments compare continuity and throughput actions against no intervention using exact enumeration and allocation. Preferred actions change with the decision objective and the weight assigned to different cases. The sensitivity analysis also explores dependence between road closures rather than assuming all closures are independent.

The results support comparisons of planning assumptions; they do not rank real infrastructure investments, estimate monetary returns or demonstrate the effectiveness of any proposed intervention.

## Data sources

This study uses documented public sources, including:

- Natural Resources Canada's National Burned Area Composite (NBAC), merged 1972–2025 release.
- Statistics Canada's 2021 Census population-centre and census-subdivision boundary files.
- Natural Resources Canada's National Road Network.
- Canadian Wildfire Evacuation Data and archived provincial evacuation orders, alerts and road notices.
- Published traffic counts, incident reviews and reception records, including Alberta and the Northwest Territories, and published California traffic-detector datasets for the cross-fire benchmark.

## Research limitations

The intended research scope is complete, but the model has not been fully validated against real evacuation procedures and conditions.

- Geographic scope: 2021 census geography is a consistent reference framework, not a reconstruction of past population distributions or all Canadian communities. Historical source coverage and mapping practices vary.
- Exposure and orders: Buffer intersections and nearby archived orders do not identify exposed people, actual evacuation participation or individual risk; neighbouring areas may share the same mapped fire or order.
- Network assumptions: Graph connectivity, permitted direction, ferry operation and real-world accessibility are not interchangeable. The three pilots are not a national operational routing model.
- Evacuation calibration: Traffic counts measure detector passage, not necessarily evacuees or sustained capacity. The study still needs matched queue, lane/control and detector observations to validate sustained discharge, and cohort-linked physical arrival counts at a named receiving site to validate destination-arrival timing.
- Research status: The results are retrospective or hypothetical, not causal estimates, operational recommendations, guarantees of safety or evidence of agency endorsement. The study is independent and is not presented as peer-reviewed research.

## Licence and data attribution

The original source code and associated software documentation are available under the [MIT licence](LICENSE), to the extent that the rights are held by the contributor. Third-party datasets, extracts, research materials and derived data that remain subject to provider terms are not relicensed under the MIT licence. See [data-sources.md](data-sources.md) for the available source information and attribution.
