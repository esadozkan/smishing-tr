"""BERTurk modelini bizim verimizle eğitir (Türkçe için önceden eğitilmiş büyük bir dil modelidir).

Ekran kartı (GPU) önerilir; Colab'ın ücretsiz GPU'su yeter. Normal işlemcide de çalışır ama yavaştır.
"""
from __future__ import annotations

import numpy as np

from . import config as C
from .evaluate import _report
from .model import LABELS, load_split

MODEL_NAME = "dbmdz/bert-base-turkish-cased"
OUT_DIR = C.MODELS / "berturk"


def train_and_evaluate(epochs: int = 3, batch_size: int = 16, lr: float = 3e-5, max_len: int = 128) -> dict:
    import json

    import torch
    from datasets import Dataset
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer, Trainer,
                              TrainingArguments, set_seed)

    set_seed(C.SEED)
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME, num_labels=2, id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)})

    def ds(split):
        X, y, rows = load_split(split)
        d = Dataset.from_dict({"text": X, "label": y.tolist()})
        return d.map(lambda b: tok(b["text"], truncation=True, max_length=max_len), batched=True), y, rows

    train_ds, _, _ = ds("train")
    val_ds, _, _ = ds("val")
    test_ds, y_test, rows = ds("test")

    args = TrainingArguments(
        output_dir=str(OUT_DIR / "ckpt"), num_train_epochs=epochs, per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=64, learning_rate=lr, weight_decay=0.01, eval_strategy="epoch",
        save_strategy="epoch", load_best_model_at_end=True, metric_for_best_model="eval_loss",
        save_total_limit=1, seed=C.SEED, report_to=[], fp16=torch.cuda.is_available(),
    )
    trainer = Trainer(model=model, args=args, train_dataset=train_ds, eval_dataset=val_ds, processing_class=tok)
    trainer.train()
    trainer.save_model(str(OUT_DIR))
    tok.save_pretrained(str(OUT_DIR))

    logits = trainer.predict(test_ds).predictions
    pred = logits.argmax(-1)
    out = {"model": "berturk", "split": "test", "all": _report(y_test, pred)}
    real = np.array([r["source"] != "sentetik" for r in rows])
    if real.any() and len(set(y_test[real])) > 1:
        out["real_only"] = _report(y_test[real], pred[real])
    C.REPORTS.mkdir(parents=True, exist_ok=True)
    (C.REPORTS / "metrics_berturk.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out
