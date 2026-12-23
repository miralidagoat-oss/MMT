#!/bin/bash
# Rerun every result the indicator, the website and rounds 10-15 use, in place, as the README's Reproduce blocks do,
# then rebuild the indicator and the website's files and check them. Afterwards `git status` / `git diff` shows any
# result that changed (Dec 8 2026: none, except 38 per-start run files that gained 8 month-18 columns; README
# "Everything rerun"). scale_sizes.py reuses its saved runs on unchanged data and drive_sweep.py skips settings whose
# files exist: to recompute them, run them into empty folders as that README section shows.
#
# usage: bash rerun_all.sh FD LD VXN_CSV [LOG_DIR]
#   FD       NQFUT.npz, NQFUT_V.npz, SPXUSD.npz and NQ_futures_5m.parquet (README, "Your original MNQ file" -> Reproduce)
#   LD       the last 53 sessions (MNQ_5m_60d.npz) with NQFUT.npz and SPXUSD.npz beside them
#   VXN_CSV  Cboe's VXN_History.csv (rounds 11, 13 and 14)
#   LOG_DIR  one log per step and summary.txt (default: a new folder under /tmp)
# Five lanes run side by side (about 25 minutes on 4 cores), then the steps that read their results, in order, then
# round 15 and its independent check (about 20 minutes: it runs its own 4 processes).
set -u
FD=$1; LD=$2; VX=$3; L=${4:-$(mktemp -d)}
cd "$(dirname "$0")"
O=results_mnq_dec2
S=$L/summary.txt
mkdir -p "$L"
run() {  # name, then the command; its log is $L/name.log, and summary.txt gets its exit code and seconds
  local n=$1; shift
  local t0=$SECONDS
  echo "START $n $(date +%T)" >> "$S"
  "$@" > "$L/$n.log" 2>&1
  echo "END $n rc=$? $((SECONDS - t0))s" >> "$S"
}
K="env ONR_OD_K=0.05"
lane1() {   # the account simulations (each reads the one before)
  run live50k $K ONR_EVAL_FEE_50K=88.20 python3 -O live50k.py "$FD" $O/results_live_fee8820_k05
  run live50k_addon $K ONR_EVAL_FEE_50K=88.20 ONR_ADDON_FEE_50K=10 python3 -O live50k.py "$FD" $O/results_live_fee8820_addon10_k05
  run scale_sizes $K python3 -O scale_sizes.py "$FD" - $O/results_scale_sizes_k05
  run topstep_sim $K python3 -O topstep_sim.py "$FD" - $O/results_topstep_k05
  run topstep25k $K python3 -O topstep25k.py "$FD" - $O/results_topstep25k_k05
  run r7_v27 $K python3 -I -O r7_v27.py "$FD" $O/results_r7_k05
  run r7_accounts $K python3 -I -O r7_accounts.py "$FD" $O/results_r7_k05
  run r7_table $K python3 -I -O r7_accounts.py table $O/results_r7_k05
  run r7_skip $K python3 -I -O r7_skip.py "$FD" $O/results_r7_k05
  run options $K python3 -O options50k.py --mnq "$FD" $O/results_options_mnq_k05
  run ind_k05 $K python3 -I ind_k05.py "$FD" $O/results_ind_k05
}
lane2() {   # the 50K reports and the live-chart check
  run rep_5y_addon $K ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py "$FD" $O/results_v23_nqfut_5y_addon_k05 2021-11-15
  run rep_5y $K ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py "$FD" $O/results_v23_nqfut_5y_k05 2021-11-15
  run rep_all $K ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py "$FD" $O/results_v23_nqfut_k05 2019-12-20
  run rep_all_addon $K ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py "$FD" $O/results_v23_nqfut_addon_k05 2019-12-20
  for C in 0.4 0.5; do for M in 4 5; do run mnq_real50k_${C}_$M $K ONR_EVAL_CONS=$C ONR_MAX_PAY=$M python3 mnq_real50k.py "$LD"; done; done
}
lane3() {   # the plan
  run ladder8 $K python3 -I friend_ladder8.py "$FD" $O/results_friend_ladder8_k05
  for T in 0 0.75 1; do run plan_orb_$T $K python3 -I plan_orb.py "$FD" $O/results_plan_orb $T; done
  run plan_orb_check python3 -I plan_orb_check.py $O/results_plan_orb 0 0.75 1
  for T in 0.75 1; do run plan_orb_parity_$T $K python3 -I plan_orb_parity.py "$FD" "$L/plan_orb_parity" $T $O/results_plan_orb/runs_slip$T.csv; done
  run plan_orb_trace $K python3 -I plan_orb_trace.py "$FD"
}
lane4() {   # pauses, the forecasts and every drive setting
  for P in book payouts recent robust; do run pauses_$P $K python3 -I pauses.py $P "$FD" $O/results_pauses_k05; done
  run forecast bash -c "ONR_OD_K=0.05 python3 -I forecast_never_late.py . '$FD' $O/results_forecast_k05 > $O/results_forecast_k05/forecast2.log"
  run forecast_nopause bash -c "ONR_OD_K=0.05 python3 -I forecast_never_late.py . '$FD' $O/results_forecast_k05_nopause --no-pause > $O/results_forecast_k05_nopause/forecast2.log"
  run drive_sweep python3 -I drive_sweep.py all "$FD" $O/results_drive_sweep --ladder
  run drive_noise python3 -I drive_sweep.py noise $O/results_drive_sweep
  run drive_check bash -c "python3 -I drive_check.py '$FD' $O/results_drive_sweep \$(python3 -c \"print(' '.join(f'{0.01*i:.2f}' for i in range(31)))\") 0.35 0.40 0.50 > $O/results_drive_sweep/drive_check.txt"
  run overnight_check bash -c "python3 -I overnight_check.py '$FD' $O/results_drive_sweep/book_k0.050.json > $O/overnight_check.txt"
}
lane5() {   # rounds 11 to 14 (round 10 reads the plan, so it runs after)
  run env_r11 $K python3 -I env_test.py "$FD" "$VX" $O/results_env_r11
  run mae_r12 $K python3 -I mae_test.py "$FD" $O/results_mae_r12
  run corr_r13 $K python3 -I corr_scan.py "$FD" "$VX" $O/results_corr_r13
  run all_r14 $K python3 -I everything_scan.py "$FD" "$VX" $O/results_all_r14
}
echo "BEGIN $(date +%T)" > "$S"
lane1 & lane2 & lane3 & lane4 & lane5 &
wait
echo "PHASE1 DONE $(date +%T)" >> "$S"
run topstep_report $K python3 -O topstep_report.py "$FD" $O/results_v23_nqfut_5y_addon_k05 $O/results_topstep_report_k05
run export_charts $K ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_MAX_PAY=4 ONR_ADDON_FEE_50K=10 python3 export_charts.py "$LD" $O/results_v23_charts_k05 "$FD" $O/results_v23_nqfut_5y_addon_k05 $O/results_v23_nqfut_addon_k05
run make_kpis $K python3 make_kpis.py $O/results_v23_nqfut_5y_addon_k05 $O/results_v23_charts_k05/kpis.csv 'Nov 15 2021 - Nov 20 2026' '2022-2025' $O/results_v23_charts_k05
run topstep_charts $K ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05 python3 topstep_charts.py "$LD" "$FD" $O/results_v23_charts_k05 $O/results_topstep_report_k05 $O/results_topstep_site_k05
run site_v23 $K ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05 ONR_MAX_PAY=4 python3 site_v23.py "$FD" - "$LD" $O/results_v23_site_k05
run site_v23_fut $K ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05 ONR_MAX_PAY=4 python3 site_v23.py --fut-tables "$FD" $O/results_v23_site_k05
rm -rf $O/results_v23_site_k05/_fut_tmp
run stress_pairs $K ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -I stress_pairs.py "$FD" $O/results_topstep_report_k05 $O/results_v23_nqfut_5y_addon_k05 $O/results_stress_pairs_k05
run monthly $K python3 -I monthly_report.py "$FD" $O/results_monthly_k05
run be_r10 $K python3 -I be_test.py "$FD" $O/results_be_r10
for X in evals150 eval_speed plan_extra; do run be_r10_$X $K python3 -I be_test.py "$FD" $O/results_be_r10 $X; done
run month18 bash -c "python3 -I month18_mnq.py $O > $O/month18.txt"
# the retired indicator v2.7.6 from the committed v2.7.5 files (commit d55e5f4), in a folder of its own: must give the two files in indicators/legacy exactly
OLD=$(mktemp -d); mkdir -p "$OLD/indicators" "$OLD/backtest"; ln -s "$PWD" "$OLD/backtest/onr"
for F in onr_book onr_book_addon50; do git show "d55e5f4:indicators/$F.pine" > "$OLD/indicators/$F.pine"; done
run make_v276 $K python3 -I make_v276.py "$OLD" "$FD"
for F in onr_book onr_book_addon50; do run "indicator_diff_$F" cmp "$OLD/indicators/$F.pine" "../../indicators/legacy/${F}_v2.7.6.pine"; done
# the website: v39's 39 files (with the checks of the indicator's quoted figures), then v40's Research page
run site_v39 python3 -I site_v39.py $O/results_site_v39
run site_v40 python3 -I site_v40.py $O/results_site_v40 site_v40
# round 15 (Dec 8 2026): its four tests, then the net-a-year figures recomputed with separately written cash code
run r15 $K python3 -I r15_tests.py "$FD" $O/results_r15
run r15_check $K python3 -I r15_check.py "$FD" $O/results_r15
echo "ALL DONE $(date +%T)" >> "$S"
grep END "$S" | grep -v "rc=0" || echo "every step exited 0"
