---
type: person
name: "[Full Name]"
born: 3 SEP 1780          # GEDCOM 7 DateValue, or ISO YYYY-MM-DD; omit if unknown
died: BET 1816 AND 13 FEB 1823
# born_phrase / died_phrase: the GEDCOM 7 PHRASE escape hatch — free text for what
# the grammar cannot express. The classic case is an Old Style / New Style dual
# date: born: JULIAN 30 JAN 1649 with born_phrase: 30 January 1648/49.
life_status: living | deceased | unknown
family: "[Surname]"
evidence_tier: strong_signal | moderate_signal | speculative
profile_status: complete | partial | stub
sources:
  - "[Source 1]"
  - "[Source 2]"
created: YYYY-MM-DD
tags: [genealogy, surname, person]
---

# [Full Name]

## Vital Information

| Field | Value | Source |
|---|---|---|
| Full Name | [name] | [source] |
| Born | [date] | [source] |
| Birthplace | [place] | [source] |
| Died | [date] | [source] |
| Burial | [cemetery, city, state] | [source] |
| Father | [[Father_Name]] | [source] |
| Mother | [[Mother_Name]] | [source] |
| Spouse | [[Spouse_Name]] (m. [date], [place]) | [source] |
| Children | [[Child_1]], [[Child_2]] | [source] |

## Parent Links

[One row for each parent. Grade the step, not the person: how sure is it that this child belongs to this parent?]

| Parent | Role | Tier | Record that names the parent | What would settle it |
|---|---|---|---|---|
| [[Father_Name]] | father | [strong_signal / moderate_signal / speculative / unsourced] | [[record_note]] | [the record to look for next, or none needed] |
| [[Mother_Name]] | mother | [strong_signal / moderate_signal / speculative / unsourced] | [[record_note]] | [the record to look for next, or none needed] |

## Biography

[Narrative biography drawn from sources. Cite inline.]

## Document Sources

| Document | Type | Vault Note |
|---|---|---|
| [Document description] | [certificate / newspaper / transcription] | [[link_to_note]] |

## Data Discrepancies

| Field | Source A | Source B | Resolution |
|---|---|---|---|
| [field] | [value] ([source]) | [value] ([source]) | [which is correct and why] |
