# Evaluation Guide

This project keeps two different result surfaces:

- `prediction_log.csv`: frame-level debug log.
  Use it to inspect plotter state, MediaPipe candidate flow, FPS/latency, and inference execution state.
  It can be evaluated with `--mode frame-log`, but it is not the final candidate-section performance source.
- `*_final_event.json`: event-level final prediction result.
  This is the default evaluation source because it stores `final_candidate_sections` after MediaPipe candidates,
  VLM analysis, and candidate merge are complete.

## Default Evaluation

Final candidate-section performance should be evaluated from `final_candidate_sections` in `*_final_event.json`.
The default ground truth file is `evaluation/ground_truth_events.csv`.

```bash
python evaluation/evaluate_predictions.py \
  --events logs/runs/2026-05-08_15-30-20_normal/results
```

Default output files:

- `evaluation/final_event_evaluation.csv`
- `evaluation/final_event_evaluation_summary.json`

You can override them:

```bash
python evaluation/evaluate_predictions.py \
  --events logs/runs/2026-05-08_15-30-20_normal/results \
  --ground-truth evaluation/ground_truth_events.csv \
  --output logs/runs/2026-05-08_15-30-20_normal/final_event_evaluation.csv \
  --summary-output logs/runs/2026-05-08_15-30-20_normal/final_event_evaluation_summary.json
```

## Ground Truth

The canonical ground truth file is `ground_truth_events.csv`. It is video-level, so one row should describe one input video/final event target.

Columns:

- `video_name`: basename stored in `final_event.json`, for example `01_baseline.mp4`.
- `event_index`: optional 1-based plotter EXIT event order within the same `video_name`.
- `start_time` / `end_time`: optional event time range for fallback matching. Supports seconds or `MM:SS` / `HH:MM:SS`.
- `true_sections`: correct final section labels. Empty means no real section-changing event.
- `true_action`: optional action label such as `pickup`, `restock`, or `None`.
- `scenario`: scenario label such as `baseline`, `fast_motion`, `occlusion`, `false_positive`, or `idle`.
- `notes`: human-readable annotation notes.

Example:

```csv
video_name,true_sections,true_action,scenario,notes
01_baseline.mp4,A-2,pickup,baseline,normal single reach
03_occlusion.mp4,"A-2,A-3",pickup,occlusion,partially occluded reach
05_false_positive.mp4,,None,false_positive,no real inventory change
```

`start_time` and `end_time` can be written as seconds or timestamps:

```csv
start_time,end_time
18,24
18.5,24.0
00:18,00:24
00:01:18,00:01:24.5
```

Supported matching columns:

- `event_id`, `video_name`, or `source_video_path`: used to match a ground-truth row to a final event.
- `event_index`: when one video has multiple events, `event_index=1` matches final_event `event_index=1`.
- `true_sections`: one or more correct section labels.
- `true_action`: optional action label. Action is evaluated only when this value is present.

`true_sections` supports all of these forms:

```csv
true_sections
A-1
"A-1,A-2"
"[""A-1"", ""A-2""]"
```

Legacy interval ground truth files are still supported. If no event-level columns are present,
final-event evaluation uses `event_type=EXIT` rows as event-level labels and reads `expected_section`.
Matching priority is `event_id`, then `video_name + event_index`, then `source_video_path + event_index`,
then optional time range, then unique `video_name`/`source_video_path`, then row order only when no better key exists.
If final_event files do not contain `event_index`, the evaluator falls back to sorted event order.
Old `ground_truth_*.csv` files other than `ground_truth_events.csv` are legacy/deprecated frame-interval fixtures.

## Final Event Metrics

Per event:

- `event_id` / `video_name`
- `source_video_path`
- `gt_event_index`
- `final_event_index`
- `match_method`
- `true_sections`
- `final_candidate_sections`
- hit: whether any true section is included in `final_candidate_sections`
- candidate count
- extra candidate count
- `vlm_search_strategy`
- `vlm_occlusion_level`
- `vlm_fallback_used`
- optional action match

Summary:

- `total_events`
- `hit_count`
- `recall = hit_count / total_events`
- `average_candidate_count`
- `average_extra_candidate_count`
- `vlm_fallback_count`
- strategy-level count/hit/recall

Here, recall means "the correct section is included in the final candidate list." It is not top-1 classification accuracy.

## Frame Log Debug Evaluation

Use this only for frame-level debugging of `prediction_log.csv`.

```bash
python evaluation/evaluate_predictions.py \
  --mode frame-log \
  --pred logs/runs/2026-05-08_15-30-20_normal/prediction_log.csv \
  --ground-truth evaluation/ground_truth_normal.csv \
  --output logs/runs/2026-05-08_15-30-20_normal/frame_log_debug_evaluation.json
```

Frame-log evaluation is useful for plotter state, MediaPipe candidate progression, fallback debugging,
and FPS/inference timing checks. It should not be used as the final candidate-section score.
