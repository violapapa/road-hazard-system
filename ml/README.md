# Road-hazard model training

This directory implements Phase F independently from the production API. Model
artifacts, datasets, and runs are intentionally ignored by Git.

## Dataset contract

The final detector has exactly four classes, in this stable order:

1. `pothole`
2. `debris`
3. `pedestrian_at_risk`
4. `flood`

For the full research route, RDD2022 remains the approved pothole source and
must be supplemented for the other classes. For a CPU-only thesis proof of
concept, the selected single-source alternative is Roboflow Universe's
`first-project-kjfx1/segmentation-k4eoh` version 3 (CC BY 4.0). It contains
pothole, debris, person/injured-person, and flood annotations. The preparation
script merges aliases into the stable four-class contract and converts instance
polygons to detection boxes. Its small size makes local training practical, but
its limited diversity and published 36.5% mAP@0.5 must be disclosed rather than
described as production-grade model accuracy.

The canonical RDD2022 dataset DOI is
`https://doi.org/10.6084/m9.figshare.21431547.v1` (CC BY 4.0; preserve source
attribution and the additional terms attached to the US subset).

## Reproducible workflow

```powershell
cd ml
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# Place paired images/labels in datasets/staging/{images,labels}, then:
python scripts/split_dataset.py datasets/staging datasets/road_hazards --seed 42
python scripts/validate_dataset.py datasets/road_hazards
python scripts/train.py --config configs/train.yaml
python scripts/evaluate.py --weights runs/detect/road_hazards_yolov8n/weights/best.pt
```

### CPU-only compact workflow

Create a free Roboflow account and obtain access to the public dataset. Keep the
private key in the current terminal only; never add it to `.env` or Git:

```powershell
cd ml
python -m pip install -r requirements.txt
python -m pip install -r requirements-download.txt
$env:ROBOFLOW_API_KEY = "paste-your-private-key"
python scripts/download_compact_dataset.py
python scripts/prepare_compact_dataset.py datasets/roboflow_compact_raw datasets/road_hazards
python scripts/validate_dataset.py datasets/road_hazards
python scripts/train.py --config configs/train_cpu_fast.yaml
python scripts/evaluate.py --weights runs/detect/road_hazards_yolov8n_cpu/weights/best.pt
```

For an assisted run, place the key temporarily in `ml/.roboflow-key` instead.
The file is Git-ignored and `run_cpu_training.ps1` deletes it immediately after
the successful download.

Or run the complete download-to-install workflow after setting the key:

```powershell
.\run_cpu_training.ps1
```

The command installs the evaluated weights at
`backend/app/infrastructure/ai/weights/best.pt`. Subsequent runs can use
`.\run_cpu_training.ps1 -SkipDownload`.

The fast profile uses YOLOv8n transfer learning, 416 px images, a batch of 8,
30 epochs, early stopping, and CPU execution. Runtime depends on the CPU, but
this compact dataset is designed for an hours-scale run rather than the
days-scale full 100-epoch corpus. Copy the evaluated `best.pt` only after all
four test-set metrics have been recorded.

The split is deterministic at 70% training, 20% validation, and 10% testing.
Training starts from `yolov8n.pt`, runs up to 100 epochs at 640 px, and uses
early stopping. Copy an accepted final weight to the deployment location only
after held-out test evaluation.

## Measured CPU result

The compact v3 export contained 476 files representing 223 unique source
images. The preparation step excluded 253 augmentation duplicates before the
deterministic 156/44/23 train/validation/test split. YOLOv8n completed 30 epochs
on the Intel Core Ultra 7 CPU in 0.258 hours. The untouched test set measured
mAP@0.5=0.293, mAP@0.5-0.95=0.133, precision=0.573, and recall=0.295. Per-class
results and the evaluation timestamp are stored in `runs/test_metrics.json`.

This is an honest proof-of-concept result, not production-grade accuracy.
Debris and pedestrian-at-risk are the weakest test classes because they have
only 5 and 8 test instances respectively. Expanding and independently reviewing
those annotations is the highest-value future model improvement.
