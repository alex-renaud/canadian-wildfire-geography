# Data sources

This study draws on several publicly available Canadian datasets. I used historical burned-area records to examine geographic exposure, census and road network data to establish the geographic context, and evacuation orders, traffic counts, and incident records to examine the transportation side of the study.

## Wildfire and geographic data

| Source | Use |
| --- | --- |
| Natural Resources Canada, National Burned Area Composite (NBAC), May 2026 release | Mapped burn perimeters from 1972 to 2025. The main archive used was `NBAC_1972to2025_20260513_shp.zip`. Separate annual archives were used in earlier analyses and to check the full-history results. |
| Natural Resources Canada, Canadian National Fire Database (CNFDB) | Historical fire records and annual summaries. CNFDB point records and NBAC perimeters were treated separately. |
| Statistics Canada, 2021 Census and Census Boundary Files | Population-centre and census-subdivision geography, census attributes, and geographic identifiers. |
| Natural Resources Canada, National Road Network (NRN), GeoBase Series | Road geometry and network connectivity across the 13 provinces and territories, using the English GeoPackage archives. |
| 2021 remoteness and transportation-context extract | Supplementary information on documented transport access at the census-subdivision level. |

The geographic analysis uses 2021 census geography throughout the study. Historical wildfire records are therefore compared against a consistent geographic reference rather than against the population or settlement boundaries of each respective year.

The datasets were checked for geographic coverage, duplicate records, missing values, and compatible coordinate systems. Original archive names and checksums are retained in the results folders for the relevant analyses.

## Evacuation and transportation data

| Source | Use |
| --- | --- |
| Tepley et al., *Canadian Wildfire Evacuation Data* (2021), DOI `10.5281/zenodo.5703323` | Historical evacuation records covering forested Canada from 1980 to 2019. |
| Province of British Columbia, *Historical Orders and Alerts* | Archived fire orders from 2018 to 2025, used to assess historical exposure rankings against a separate source of evidence. |
| Province of British Columbia, *Historical DriveBC Events* | Selected road advisories from 2021 and 2024, including access restrictions and service notices. |
| Government of the Northwest Territories, *Traffic Volume Data* (2022 and 2023), *Permanent Counter Data*, and *Deh Cho Bridge Toll Gantry Data* | Traffic observations in the Northwest Territories and the downstream passage comparison at the Deh Cho Bridge. |
| Alberta Transportation and Economic Corridors, highway traffic counts | Four Highway 63 station files for the 2016 Fort McMurray convoy comparison and two Highway 16 counters for the 2024 Jasper evacuation analysis. |
| City of Red Deer, Alberta Health Services, and other government and local incident records | Documented receiving locations, arrivals, and changes in evacuation conditions. |

Two additional datasets were used to test the transfer of traffic adjustments between the Glass and Silverado fires in California. These were published by Rohaert et al. (DOI `10.5281/zenodo.7483487`) and Janfeshanaraghi et al. (DOI `10.5281/zenodo.16094903`). They provide five-minute detector observations and were not used to represent Canadian road capacity.

OpenStreetMap and climate records from Environment and Climate Change Canada were considered during the initial stages of the project, but are not identified as inputs to the final exposure panel or evacuation benchmarks.

## Data attribution

I have included the relevant derived tables, selected extracts, and results in the repository. The original geometry archives, traffic workbooks, and raw evacuation microdata are not included. The full federal evacuation database is subject to a separate data agreement.

The sources remain subject to their respective licensing conditions. These include the Open Government Licence – Canada, the Statistics Canada Open Licence, the Open Government Licence – British Columbia, the Open Government Licence – Northwest Territories, and CC BY 4.0, where applicable. The detailed attribution ledger (`docs/PUBLICATION_SOURCES.md`) is not included in this repository snapshot. Preserve the original provider notices and any applicable attribution and redistribution conditions. The original source code and associated software documentation are available under the MIT licence in [LICENSE](LICENSE); the licence does not relicense third-party material or the research text.

The supporting documents contain the individual incident references, source details, and relevant data-quality issues. The source-query record for the B.C. order analysis is in [results/bc_order_validation/sources.json](results/bc_order_validation/sources.json). Additional source records are included for the [Jasper traffic comparison](results/jasper_traffic/sources.json), [Deh Cho Bridge comparison](results/deh_cho_bridge/sources.json), and [detector transfer study](results/detector_transfer/sources.json). Earlier acquisition difficulties and source checks are documented in the project's research history.

The organisations and researchers listed here are credited as sources of research material. They have not endorsed this study.
