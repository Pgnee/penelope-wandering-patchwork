# Reading passage audit

_Generated: `2026-04-22T06:55:16.357692+00:00`_

## Summary

- Passages scanned: **60**
- Featured stories scanned: **6**
- Flagged for optional regen (`regen: true`, non-featured): **16**

## Featured stories (manual QA)

Hand-authored `featured_stories.json` entries were reviewed against the same metrics. None are auto-marked for regen; adjust copy in place if metrics drift after edits.

- **K** — 'Elenor and the Sun': FK≈-1.23, words=49, issues=—
- **1** — 'Floyd Finds the Quilt': FK≈1.62, words=72, issues=—
- **2** — 'A Quiet Morning': FK≈4.29, words=101, issues=—
- **3** — 'The Reading Chair': FK≈6.88, words=122, issues=['fk_grade_high_vs_target']
- **4** — 'Snow Day for Two Cats': FK≈7.9, words=157, issues=['fk_grade_high_vs_target']
- **5** — 'The Garden in Late Summer': FK≈10.69, words=187, issues=['fk_grade_high_vs_target']

## Flagged generated passages

- `p_K_02` (grade K): fk_grade_high_vs_target — FK 4.0, 66 words
- `p_K_05` (grade K): fk_grade_high_vs_target — FK 3.07, 34 words
- `p_K_07` (grade K): fk_grade_high_vs_target — FK 2.65, 32 words
- `p_3_featured` (grade 3): fk_grade_high_vs_target — FK 6.88, 122 words
- `p_3_04` (grade 3): fk_grade_low_vs_target — FK 0.26, 29 words
- `p_3_08` (grade 3): fk_grade_low_vs_target — FK 1.4, 88 words
- `p_3_09` (grade 3): fk_grade_low_vs_target — FK 0.32, 30 words
- `p_4_featured` (grade 4): fk_grade_high_vs_target — FK 7.9, 157 words
- `p_4_01` (grade 4): fk_grade_low_vs_target — FK 1.26, 82 words
- `p_4_02` (grade 4): fk_grade_low_vs_target — FK 1.92, 98 words
- `p_4_04` (grade 4): fk_grade_low_vs_target — FK 2.28, 81 words
- `p_4_08` (grade 4): fk_grade_low_vs_target — FK 1.89, 85 words
- `p_4_09` (grade 4): fk_grade_low_vs_target — FK 0.32, 30 words
- `p_5_featured` (grade 5): fk_grade_high_vs_target — FK 10.69, 187 words
- `p_5_01` (grade 5): fk_grade_low_vs_target — FK 1.96, 103 words
- `p_5_02` (grade 5): fk_grade_low_vs_target — FK 1.83, 104 words
- `p_5_05` (grade 5): fk_grade_low_vs_target — FK 3.32, 102 words
- `p_5_06` (grade 5): fk_grade_low_vs_target — FK 3.36, 114 words
- `p_5_08` (grade 5): fk_grade_low_vs_target — FK 3.15, 122 words
