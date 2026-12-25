# Zippto Night Owl — Late-Night Delivery Business & Unit Economics Analysis

## Executive Summary
Zippto launched **Night Owl** (`00:00–04:00 IST`) on **September 28, 2026**, across **16 night-enabled dark stores** (4 each in Bengaluru, Mumbai, Gurugram, and Hyderabad). Across the first 8 post-launch weeks (`Sep 28 – Nov 22, 2026`), late-night orders demonstrated strong product-market fit—capturing **16.89%** of total order volume with an **85.72%** customer repeat rate and **80.31%** on-time delivery (outperforming daytime SLAs by +13.73 percentage points).

However, unit economics are currently underwater at **INR -21.52 contribution margin per night order** (compared to **INR +97.17** during daytime). This deficit is driven by a **~INR 100 lower average order value** (`INR 475.08` vs `INR 575.30`) combined with a **INR 2,300 fixed store-night operating cost** spread across under-utilized stores in Hyderabad (`22.59` orders/store-night vs `46.32` breakeven) and Gurugram (`23.39` vs `48.23` breakeven). Furthermore, while the **Free Delivery experiment** lifted order frequency by **+14.85%**, subsidizing delivery fees reduced variable margin per user from `INR 40.30` to `INR 27.82`.

---

## Data Cleaning & Pipeline Audit
All raw logs (`340,249` rows across `orders.csv`) were audited and cleaned via reproducible Python scripts (`clean_data.py`):
1. **Timezone Standardization (`Q11`):** Identified **`102,224` raw rows** from `legacy_pos` stamped in UTC (`Z` suffix) and converted them (`+05:30`) to IST to align with `app` timestamps.
2. **City Normalization & Deduplication (`Q10`):** Standardized inconsistent city labels (`Bombay`/`mumbai` → `Mumbai`, `BLR`/`Bangalore` → `Bengaluru`, `Gurgaon` → `Gurugram`, `Hyd` → `Hyderabad`) before deduplicating on `order_id`, removing **`3,702` cross-system duplicate rows**.
3. **Filtering Non-Delivered & Refund Records (`Q1`):** Excluded `900` test orders (`is_test == True`), `8,661` cancelled orders, and separated `10,005` refund entries (`-R` suffix, 100% matched to delivered parent orders), yielding **`316,981` clean delivered orders** across all 16 weeks (`173,726` post-launch).

---

## Complete Answers to All 12 Business Questions

| Q# | Business Question | Result | Key Takeaway |
| :--- | :--- | :--- | :--- |
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **`316,981`** | Excludes 3,702 duplicates, 900 test, 8,661 cancelled & 10,005 refund rows |
| **Q2** | Net GMV (`GMV - Refunds`) by city since launch (Ranked) | **#1 Bengaluru:** `INR 32,123,771.74`<br>**#2 Mumbai:** `INR 29,164,027.49`<br>**#3 Gurugram:** `INR 17,017,372.66`<br>**#4 Hyderabad:** `INR 16,815,852.52` | Bengaluru & Mumbai generate **64.4%** of total post-launch Net GMV |
| **Q3** | Share of orders since launch that are night orders | **`16.89%`** (`29,343 / 173,726`) | Nearly 1 in 6 orders occurs between `00:00` and `04:00 IST` |
| **Q4** | Average Order Value (GMV) since launch | **Night:** `INR 475.08`<br>**Day:** `INR 575.30` | Night baskets are **INR 100.22 smaller** (snack/impulse-driven) |
| **Q5** | On-time delivery % (`delivered <= promised`) | **Night:** `80.31%`<br>**Day:** `66.58%` | Lower late-night traffic drives **+13.73 pp** better SLA compliance |
| **Q6** | Contribution margin per order since launch | **Night:** `INR -21.52`<br>**Day:** `INR +97.17` | Night variable margin is `INR +48.71`, offset by `INR 70.23/order` fixed store cost (`16 stores × 56 nights × INR 2,300`) |
| **Q7** | City with most negative night CM per order | **Hyderabad (`INR -52.14`)** | Followed by Gurugram (`-50.65`), Mumbai (`-9.41`), Bengaluru (`-1.77`) |
| **Q8** | Night repeat rate (`>=2` orders among night buyers) | **`85.72%`** (`7,687 / 8,968`) | Extremely high retention among late-night customers |
| **Q9** | Refund rate (`Refunded GMV / Gross GMV`) | **Night:** `2.72%`<br>**Day:** `1.81%` | Night refund rate is **1.5x** daytime levels |
| **Q10** | Duplicate order rows removed | **`3,702`** | Cross-system duplicates between `app` and `legacy_pos` |
| **Q11** | Raw rows stamped in UTC | **`102,224`** | All `legacy_pos` records required `+5h 30m` IST alignment |
| **Q12** | Experiment lift (`free_delivery` vs `control`) | **`+14.85%` lift** (`0.7467` vs `0.6501` orders/user) | Higher order frequency, but lower variable profit per user (`INR 27.82` vs `INR 40.30`) |

---

## Visual Insights

### 1. Post-Launch Net GMV & Unit Economics
![Net GMV by City](charts/1_net_gmv_by_city.png)
![Night vs Day Metrics](charts/2_night_vs_day_metrics.png)

### 2. City-Level Night Margin & Free Delivery Experiment
![Night CM by City](charts/3_night_cm_by_city.png)
![Experiment Lift](charts/4_experiment_lift.png)

---

## Strategic Recommendations for Leadership

1. **Consolidate Night Dark Stores in Hyderabad & Gurugram (Immediate Cost Savings):**
   * Each night-enabled store requires **~46–48 orders/night** to cover its `INR 2,300` fixed night operating cost. While Bengaluru (`44.96`) and Mumbai (`40.06`) are near breakeven, Hyderabad (`22.59`) and Gurugram (`23.39`) operate at **<50% utilization**.
   * **Action:** Consolidate night operations in Hyderabad and Gurugram from 4 stores down to **2 high-density hub stores** per city (leveraging faster night road speeds to serve a wider radius). Cutting 4 under-utilized night stores saves **INR 2.58 Lakhs per 4-week cycle** and immediately shifts both cities toward positive contribution margin.
2. **Replace Blanket Free Delivery with a Minimum Order Threshold (`INR 549+`):**
   * Unconditional free delivery boosted night orders by **+14.85%**, but eroded average variable margin per order from `INR 61.99` to `INR 37.26` (reducing net variable contribution per assigned user by **31%**).
   * **Action:** Introduce **Free Delivery only on night orders above INR 549** (or curated late-night combo bundles). This preserves the conversion lift while lifting Night AOV closer to daytime levels (`INR 575`) and protecting delivery fee recovery on small impulse baskets.
3. **Audit Night Fulfillment Quality to Cut the 2.72% Refund Rate:**
   * Night orders suffer a **50% higher refund rate** (`2.72%` vs `1.81%`) despite faster delivery times (`80.31%` on-time), indicating picking accuracy or cold-chain/packaging issues during late-night shifts.
   * **Action:** Enforce barcode scan verification before rider dispatch during `00:00–04:00` shifts to bring night refunds in line with daytime benchmarks (`~1.8%`), recovering `~INR 1.25 Lakhs` in lost GMV per 8 weeks.

---

## Repository Structure
* `clean_data.py` — Timezone conversion (`UTC → IST`), city standardization, deduplication, and dataset splitting.
* `inspect_metrics.py` — Validation of post-launch date windows, store-night counts, refund links, and experiment groups.
* `analyze_all.py` — End-to-end computation of all 12 business metrics (`Q1–Q12`).
* `generate_charts.py` — Breakeven & experiment profitability deep-dive + generation of `charts/*.png`.
* `charts/` — Visual figures embedded in this report.
---

## How to Reproduce This Analysis
1. Place the raw dataset files (`orders.csv`, `refunds.csv`, `stores.csv`, `riders.csv`, `customers.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`, `cost_sheet.json`) in the project root directory.
2. Run `python clean_data.py` to convert UTC timestamps to IST, normalize city names, deduplicate records, and export `cleaned_delivered_orders.csv` and `cleaned_refunds.csv`.
3. Run `python inspect_metrics.py` to validate post-launch date windows, store-nights, and experiment cohorts.
4. Run `python analyze_all.py` to compute all 12 business metrics (`Q1–Q12`).
5. Run `python generate_charts.py` to run breakeven/experiment deep-dives and regenerate all charts in `charts/`.