#!/usr/bin/env python3
"""
Detex — Fine-tune XLM-RoBERTa for AI Text Detection.

Usage:
    python scripts/training/finetune_detector.py \
        --train_file data/splits/train.jsonl \
        --val_file data/splits/val.jsonl \
        --output_dir models/xlm-roberta-ai-detector \
        --epochs 5 \
        --batch_size 16 \
        --learning_rate 2e-5

Requirements:
    - GPU with 16+ GB VRAM (A100, V100, RTX 4090, RTX 3090)
    - ~2-4 hours training on single A100 with 100K samples
    - pip install torch transformers scikit-learn wandb tqdm

Output:
    models/xlm-roberta-ai-detector/best/   — Best model checkpoint
    models/xlm-roberta-ai-detector/metrics/ — Training metrics and plots
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import time
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════
# DATASET
# ═══════════════════════════════════════════════════

class DetexDetectionDataset(Dataset):
    """Dataset for AI text detection training."""

    LABEL_MAP = {'human': 0, 'ai': 1}

    def __init__(self, file_path: str, tokenizer, max_length: int = 512):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.samples = []

        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                label = data.get('label', '').lower()
                if label not in self.LABEL_MAP:
                    continue
                text = data.get('text', '').strip()
                if len(text.split()) < 10:
                    continue
                self.samples.append({
                    'text': text,
                    'label': self.LABEL_MAP[label],
                })

        logger.info('Loaded %d valid samples from %s', len(self.samples), file_path)

        # Log class distribution
        ai_count = sum(1 for s in self.samples if s['label'] == 1)
        human_count = len(self.samples) - ai_count
        logger.info('  AI: %d (%.1f%%), Human: %d (%.1f%%)',
                     ai_count, 100 * ai_count / max(len(self.samples), 1),
                     human_count, 100 * human_count / max(len(self.samples), 1))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        encoding = self.tokenizer(
            sample['text'],
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt',
        )
        return {
            'input_ids': encoding['input_ids'].squeeze(0),
            'attention_mask': encoding['attention_mask'].squeeze(0),
            'labels': torch.tensor(sample['label'], dtype=torch.long),
        }


# ═══════════════════════════════════════════════════
# METRICS
# ═══════════════════════════════════════════════════

def compute_metrics(all_labels: list[int], all_predictions: list[int], all_probs: list[float]) -> dict:
    """Compute comprehensive detection metrics."""
    from sklearn.metrics import (
        accuracy_score,
        classification_report,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
    )

    cm = confusion_matrix(all_labels, all_predictions)
    tn, fp, fn, tp = cm.ravel()

    metrics = {
        'accuracy': accuracy_score(all_labels, all_predictions),
        'f1': f1_score(all_labels, all_predictions, average='binary'),
        'precision': precision_score(all_labels, all_predictions, average='binary'),
        'recall': recall_score(all_labels, all_predictions, average='binary'),
        'specificity': tn / (tn + fp) if (tn + fp) > 0 else 0,
        'false_positive_rate': fp / (fp + tn) if (fp + tn) > 0 else 0,
        'false_negative_rate': fn / (fn + tp) if (fn + tp) > 0 else 0,
        'true_positives': int(tp),
        'true_negatives': int(tn),
        'false_positives': int(fp),
        'false_negatives': int(fn),
    }

    try:
        metrics['auc_roc'] = roc_auc_score(all_labels, all_probs)
    except ValueError:
        metrics['auc_roc'] = 0.0

    metrics['report'] = classification_report(
        all_labels, all_predictions,
        target_names=['human', 'ai'],
        output_dict=True,
    )

    return metrics


# ═══════════════════════════════════════════════════
# TRAINING
# ═══════════════════════════════════════════════════

def train_epoch(model, dataloader, optimizer, scheduler, device, epoch: int) -> tuple[float, float]:
    """Train for one epoch."""
    model.train()
    total_loss = 0
    correct = 0
    total = 0

    progress = tqdm(dataloader, desc=f'Epoch {epoch} [Train]', leave=False)
    for batch in progress:
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        labels = batch['labels'].to(device)

        outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
        loss = outputs.loss

        total_loss += loss.item()
        predictions = torch.argmax(outputs.logits, dim=-1)
        correct += (predictions == labels).sum().item()
        total += labels.size(0)

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad()

        progress.set_postfix(loss=f'{loss.item():.4f}', acc=f'{correct/total:.4f}')

    return total_loss / len(dataloader), correct / total


@torch.no_grad()
def evaluate(model, dataloader, device, split_name: str = 'Val') -> dict:
    """Evaluate model on a dataset split."""
    model.eval()
    all_predictions = []
    all_labels = []
    all_probs = []
    total_loss = 0

    progress = tqdm(dataloader, desc=f'[{split_name}]', leave=False)
    for batch in progress:
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        labels = batch['labels'].to(device)

        outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
        total_loss += outputs.loss.item()

        probs = torch.softmax(outputs.logits, dim=-1)
        predictions = torch.argmax(probs, dim=-1)

        all_predictions.extend(predictions.cpu().tolist())
        all_labels.extend(labels.cpu().tolist())
        all_probs.extend(probs[:, 1].cpu().tolist())  # AI class probability

    metrics = compute_metrics(all_labels, all_predictions, all_probs)
    metrics['loss'] = total_loss / len(dataloader)
    return metrics


# ═══════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════

def main(args):
    # ─── Device ───
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info('Device: %s', device)
    if device.type == 'cuda':
        gpu_name = torch.cuda.get_device_name(0)
        gpu_mem = torch.cuda.get_device_properties(0).total_mem / 1e9
        logger.info('GPU: %s (%.1f GB)', gpu_name, gpu_mem)

    # ─── Model ───
    logger.info('Loading model: %s', args.model_name)
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name,
        num_labels=2,
        ignore_mismatched_sizes=True,
    )
    model.config.id2label = {0: 'human', 1: 'ai'}
    model.config.label2id = {'human': 0, 'ai': 1}
    model.to(device)

    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    logger.info('Parameters: %d total, %d trainable', total_params, trainable_params)

    # ─── Data ───
    train_dataset = DetexDetectionDataset(args.train_file, tokenizer, args.max_length)
    val_dataset = DetexDetectionDataset(args.val_file, tokenizer, args.max_length)

    train_loader = DataLoader(
        train_dataset, batch_size=args.batch_size, shuffle=True,
        num_workers=4, pin_memory=True, drop_last=True,
    )
    val_loader = DataLoader(
        val_dataset, batch_size=args.batch_size * 2, shuffle=False,
        num_workers=4, pin_memory=True,
    )

    # ─── Optimizer ───
    # Differential learning rates: lower for base, higher for classifier head
    no_decay = ['bias', 'LayerNorm.weight']
    optimizer_grouped_parameters = [
        {
            'params': [p for n, p in model.named_parameters()
                       if not any(nd in n for nd in no_decay) and 'classifier' not in n],
            'lr': args.learning_rate,
            'weight_decay': 0.01,
        },
        {
            'params': [p for n, p in model.named_parameters()
                       if any(nd in n for nd in no_decay) and 'classifier' not in n],
            'lr': args.learning_rate,
            'weight_decay': 0.0,
        },
        {
            'params': [p for n, p in model.named_parameters() if 'classifier' in n],
            'lr': args.learning_rate * 5,  # 5× higher LR for classification head
            'weight_decay': 0.01,
        },
    ]

    optimizer = torch.optim.AdamW(optimizer_grouped_parameters)

    total_steps = len(train_loader) * args.epochs
    warmup_steps = int(total_steps * 0.1)
    scheduler = get_linear_schedule_with_warmup(optimizer, warmup_steps, total_steps)

    logger.info('Training: %d epochs, %d steps/epoch, %d total steps, %d warmup',
                args.epochs, len(train_loader), total_steps, warmup_steps)

    # ─── W&B (optional) ───
    wandb_run = None
    if args.wandb:
        try:
            import wandb
            wandb_run = wandb.init(
                project='detex-ai-detector',
                config=vars(args),
                name=f'xlm-r-{args.epochs}ep-{args.batch_size}bs',
            )
        except Exception as e:
            logger.warning('W&B init failed: %s', e)

    # ─── Training Loop ───
    output_dir = Path(args.output_dir)
    best_dir = output_dir / 'best'
    metrics_dir = output_dir / 'metrics'
    best_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    best_f1 = 0
    training_history = []

    for epoch in range(1, args.epochs + 1):
        epoch_start = time.monotonic()
        logger.info('═══════════════════ Epoch %d/%d ═══════════════════', epoch, args.epochs)

        train_loss, train_acc = train_epoch(model, train_loader, optimizer, scheduler, device, epoch)
        val_metrics = evaluate(model, val_loader, device)

        epoch_time = time.monotonic() - epoch_start

        logger.info('Train — Loss: %.4f, Acc: %.4f', train_loss, train_acc)
        logger.info('Val   — Loss: %.4f, Acc: %.4f, F1: %.4f, Prec: %.4f, Recall: %.4f, AUC: %.4f',
                     val_metrics['loss'], val_metrics['accuracy'], val_metrics['f1'],
                     val_metrics['precision'], val_metrics['recall'], val_metrics['auc_roc'])
        logger.info('FPR: %.4f, FNR: %.4f (%.0f sec)',
                     val_metrics['false_positive_rate'], val_metrics['false_negative_rate'], epoch_time)

        # Save history
        epoch_data = {
            'epoch': epoch,
            'train_loss': train_loss,
            'train_acc': train_acc,
            'val_loss': val_metrics['loss'],
            'val_accuracy': val_metrics['accuracy'],
            'val_f1': val_metrics['f1'],
            'val_precision': val_metrics['precision'],
            'val_recall': val_metrics['recall'],
            'val_auc_roc': val_metrics['auc_roc'],
            'val_fpr': val_metrics['false_positive_rate'],
            'val_fnr': val_metrics['false_negative_rate'],
            'epoch_time_sec': round(epoch_time, 1),
        }
        training_history.append(epoch_data)

        if wandb_run:
            wandb_run.log(epoch_data)

        # Save best model
        if val_metrics['f1'] > best_f1:
            best_f1 = val_metrics['f1']
            model.save_pretrained(best_dir)
            tokenizer.save_pretrained(best_dir)
            logger.info('>>> New best model saved (F1=%.4f) <<<', best_f1)

            # Save best metrics
            with open(metrics_dir / 'best_metrics.json', 'w') as f:
                json.dump({**val_metrics, 'report': val_metrics.get('report', {}), 'epoch': epoch}, f, indent=2)

    # ─── Final Report ───
    logger.info('═══════════════════ Training Complete ═══════════════════')
    logger.info('Best F1: %.4f', best_f1)
    logger.info('Model saved to: %s', best_dir)

    # Save full history
    with open(metrics_dir / 'training_history.json', 'w') as f:
        json.dump(training_history, f, indent=2)

    # ─── Generate integration instructions ───
    integration = f"""
# ═══════════════════════════════════════
# INTEGRATION INSTRUCTIONS
# ═══════════════════════════════════════
#
# Your fine-tuned model is saved at: {best_dir}
# Best validation F1: {best_f1:.4f}
#
# To deploy in Detex:
#
# 1. Copy the model to ML service:
#    cp -r {best_dir} ml_services/detection_service/models/weights/
#
# 2. Update environment variable:
#    CLASSIFIER_MODEL=./models/weights
#
# 3. Restart detection service:
#    docker compose restart ml-detection
#
# The model loads via AutoModelForSequenceClassification.from_pretrained()
# so the switch is seamless — no code changes needed.
"""
    logger.info(integration)

    with open(output_dir / 'DEPLOY_INSTRUCTIONS.txt', 'w') as f:
        f.write(integration)

    if wandb_run:
        wandb_run.finish()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Detex AI Detector Fine-tuning')
    parser.add_argument('--model_name', default='xlm-roberta-base', help='Base model from HuggingFace')
    parser.add_argument('--train_file', required=True, help='Path to train.jsonl')
    parser.add_argument('--val_file', required=True, help='Path to val.jsonl')
    parser.add_argument('--output_dir', default='models/xlm-roberta-ai-detector', help='Output directory')
    parser.add_argument('--epochs', type=int, default=5)
    parser.add_argument('--batch_size', type=int, default=16)
    parser.add_argument('--learning_rate', type=float, default=2e-5)
    parser.add_argument('--max_length', type=int, default=512)
    parser.add_argument('--wandb', action='store_true', help='Enable Weights & Biases logging')
    args = parser.parse_args()
    main(args)
