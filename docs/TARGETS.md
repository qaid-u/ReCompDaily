# T-03 target rules (APPROVED by the owner, 2026-11-26)

Formula version `1`. Approval makes these the app's rules; it does not make the unsourced ones evidence-based (see the support table). These are starting estimates, not medical advice: the app shows the inputs, allows overrides (FR-003) and the owner reviews them against the weight trend. All example people are invented.

## Inputs
| Input | Allowed |
|---|---|
| Weight (kg), height (cm) | greater than 0 |
| Age (years) | 19–78 |
| Sex (used by the equation) | male, female |
| Daily activity, **not counting training** | mostly sitting 1.30, some walking 1.45, on your feet most of the day 1.60 |
| Training days per week | 0–7 |
| Session minutes, including rests | greater than 0 when training days > 0 |
| Intensity | light 3.5, moderate 5.0, vigorous 6.0 MET |
| Fat-loss rate, % of body weight per week | 0, 0.25 (default), 0.5, 0.75 |
| Body fat % (optional) | greater than 0, less than 100 |

## Calculation
1. **Resting energy (BMR)**
   - Without body fat (Mifflin-St Jeor): `10×kg + 6.25×cm − 5×age`, then `+5` (male) or `−161` (female).
   - With body fat (Cunningham 1991): `370 + 21.6×lean kg`, where `lean = kg × (1 − bodyfat/100)`.
2. `base = BMR × daily activity`
3. `exercise = (MET − 1) × kg × minutes / 60` (net, because `base` already covers that hour)
4. `deficit = kg × rate/100 × 7700 / 7` kcal per day
5. `rest = max(floor, base − deficit)` and `gym = rest + exercise`. Floor: 1500 kcal (male), 1200 kcal (female). When the floor applies, the app says so and that the chosen rate will not be met.
6. **Protein** (same both days): `1.8 × kg`, or `2.3 × lean kg` with body fat.
7. **Fat** (same both days): 25% of rest kcal, `/ 9`.
8. **Carbs:** `(kcal − 4×protein − 9×fat) / 4`. Gym days therefore add carbs only. A negative result shows no calculated target and asks for an override.

Use `Decimal`. Round half up to whole numbers: kcal (`gym` from the unrounded values), protein and fat first, then carbs from those rounded numbers. So `4P + 4C + 9F` can differ from kcal by up to 2.

Training days don't change a gym or rest target. They give the weekly average shown beside them: `(days×gym + (7−days)×rest) / 7`.

## Worked examples (the AC-004 test cases)
| | A | B | C |
|---|---|---|---|
| Sex, age | male, 30 | female, 28 | female, 45 |
| kg, cm | 70, 170 | 60, 160 | 50, 155 |
| Daily activity | 1.30 | 1.45 | 1.30 |
| Training: days × min, MET | 4 × 60, 5.0 | 3 × 45, 3.5 | 2 × 30, 6.0 |
| Rate (%/week) | 0.25 | 0.5 | 0.75 |
| Body fat | none | none | 30% |
| BMR | 1617.5 | 1299 | 1126 |
| base / exercise / deficit | 2102.75 / 280 / 192.5 | 1883.55 / 112.5 / 330 | 1463.8 / 125 / 412.5 |
| **Rest:** kcal, P/C/F g | 1910, 126/232/53 | 1554, 108/184/43 | 1200 (floor; 1051.3 before it), 81/145/33 |
| **Gym:** kcal, P/C/F g | 2190, 126/302/53 | 1666, 108/212/43 | 1325, 81/176/33 |
| Weekly average kcal | 2070 | 1602 | 1236 |

## How well each rule is supported
Sources were read through a research helper whose page reader returns extracts, so check exact wording and numbers before relying on them.

| Rule | Support |
|---|---|
| Mifflin-St Jeor | Equation from the [abstract](https://pubmed.ncbi.nlm.nih.gov/2305711/): derived from 498 adults, explains about 71% of variation. The 19–78 age range was seen only in a search summary. |
| Cunningham 1991 | Seen in a secondary [table](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8070373/fullTextXML). |
| Activity 1.30 / 1.45 / 1.60 | **Our assumption, no source.** The [FAO/WHO/UNU levels](https://www.fao.org/4/y5686e/y5686e07.htm) include activity that may be exercise, so adding exercise to them could count it twice. |
| MET values | [Compendium](https://pacompendium.com/conditioning-exercise) values. Calling them light, moderate and vigorous is our choice; they are imprecise for one person. |
| Net (MET − 1) | Logical, weakly sourced. |
| 7700 kcal per kg | Rough. It [overstates the deficit needed in leaner people](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:17848938&resultType=core&format=json) and ignores adaptation. Adjust from the weight trend. |
| Loss rates | [0.5–1% a week](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4033492/fullTextXML) is advice for contest bodybuilders. The slower default and 0.75 limit are our choice for recomposition; no source validates a recomposition rate. |
| Protein | Our choice. Without a deficit, a [meta-analysis](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5867436/fullTextXML) found about 1.62 g/kg (interval up to 2.2). For lean trained people in a deficit, [2.3–3.1 g/kg lean mass](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5470183/fullTextXML) is cited; sources disagree on lean mass versus body weight. 1.8 × body weight can overstate needs at higher body weight. |
| Fat 25%, carbs the rest | Inside the [15–30%](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4033492/fullTextXML) range. |
| Gym/rest difference | **Our product rule, no source.** |
| 1500 / 1200 floor | The low ends of [typical weight-loss prescriptions](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5819889/fullTextXML) for people with overweight or obesity. **Not proven safe minimums.** |

## Who it is not for
Show this beside the form: not for anyone under 19, pregnant or breastfeeding, or with a current or past eating disorder; ask a health professional if you have a medical condition or are underweight. The app doesn't ask about or store these. The [NIDDK planner](https://www.niddk.nih.gov/health-information/weight-management/body-weight-planner) excludes under-18s and pregnancy or breastfeeding; the other points are our caution.
