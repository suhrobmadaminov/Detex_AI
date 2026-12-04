#!/usr/bin/env python3
"""
Detex — Model Benchmarking Suite.

Evaluates the fine-tuned detector against a test set and optionally
compares with competitor APIs (GPTZero, Originality.ai).

Usage:
    # Evaluate local model
    python scripts/training/benchmark.py \
        --model_path models/xlm-roberta-ai-detector/best \
        --test_file data/splits/test.jsonl

    # Compare with competitors
    python scripts/training/benchmark.py \
        --model_path models/xlm-roberta-ai-detector/best \
        --test_file data/splits/test.jsonl \
        --compare_gptzero \
        --compare_originality

Output: models/xlm-roberta-ai-detector/benchmark/
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm
from transformers import AutoModelForSequenceClassification, AutoTokenizer

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


class BenchmarkDataset(Dataset):
    """Benchmark dataset with metadata for stratified analysis."""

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
                self.samples.append({
                    'text': data['text'],
                    'label': self.LABEL_MAP[label],
                    'language': data.get('language', 'unknown'),
                    'domain': data.get('domain', 'unknown'),
                    'source_model': data.get('source_model', 'unknown'),
                    'word_count': len(data['text'].split()),
                })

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
            'index': idx,
        }


@torch.no_grad()
def evaluate_model(model, dataloader, dataset, device) -> dict:
    """Run full evaluation and return per-sample results."""
    model.eval()
    results = []

    for batch in tqdm(dataloader, desc='Evaluating'):
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        indices = batch['index'].tolist()

        outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        probs = torch.softmax(outputs.logits, dim=-1)
        predictions = torch.argmax(probs, dim=-1)

        for i, idx in enumerate(indices):
            sample = dataset.samples[idx]
            results.append({
                'text_preview': sample['text'][:100],
                'true_label': 'ai' if sample['label'] == 1 else 'human',
                'predicted_label': 'ai' if predictions[i].item() == 1 else 'human',
                'ai_probability': round(probs[i][1].item(), 4),
                'correct': predictions[i].item() == sample['label'],
                'language': sample['language'],
                'domain': sample['domain'],
                'source_model': sample['source_model'],
                'word_count': sample['word_count'],
            })

    return results


def compute_stratified_metrics(results: list[dict]) -> dict:
    """Compute metrics stratified by language, domain, model, and text length."""
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

    true_labels = [1 if r['true_label'] == 'ai' else 0 for r in results]
    pred_labels = [1 if r['predicted_label'] == 'ai' else 0 for r in results]
    probs = [r['ai_probability'] for r in results]

    overall = {
        'total': len(results),
        'accuracy': accuracy_score(true_labels, pred_labels),
        'f1': f1_score(true_labels, pred_labels, average='binary', zero_division=0),
        'precision': precision_score(true_labels, pred_labels, average='binary', zero_division=0),
        'recall': recall_score(true_labels, pred_labels, average='binary', zero_division=0),
    }

    try:
        from sklearn.metrics import roc_auc_score
        overall['auc_roc'] = roc_auc_score(true_labels, probs)
    except ValueError:
        overall['auc_roc'] = 0.0

    def _metrics_for_subset(subset_results):
        if not subset_results:
            return {'total': 0}
        t = [1 if r['true_label'] == 'ai' else 0 for r in subset_results]
        p = [1 if r['predicted_label'] == 'ai' else 0 for r in subset_results]
        return {
            'total': len(subset_results),
            'accuracy': accuracy_score(t, p),
            'f1': f1_score(t, p, average='binary', zero_division=0),
        }

    # By language
    languages = set(r['language'] for r in results)
    by_language = {
        lang: _metrics_for_subset([r for r in results if r['language'] == lang])
        for lang in sorted(languages)
    }

    # By domain
    domains = set(r['domain'] for r in results)
    by_domain = {
        domain: _metrics_for_subset([r for r in results if r['domain'] == domain])
        for domain in sorted(domains)
    }

    # By source AI model
    models = set(r['source_model'] for r in results if r['true_label'] == 'ai')
    by_model = {
        model: _metrics_for_subset([r for r in results if r['source_model'] == model])
        for model in sorted(models)
    }

    # By text length bucket
    length_buckets = [
        ('short (< 100)', lambda wc: wc < 100),
        ('medium (100-300)', lambda wc: 100 <= wc < 300),
        ('long (300-700)', lambda wc: 300 <= wc < 700),
        ('very_long (700+)', lambda wc: wc >= 700),
    ]
    by_length = {
        name: _metrics_for_subset([r for r in results if cond(r['word_count'])])
        for name, cond in length_buckets
    }

    # Error analysis: worst cases
    errors = [r for r in results if not r['correct']]
    false_positives = [r for r in errors if r['true_label'] == 'human']
    false_negatives = [r for r in errors if r['true_label'] == 'ai']

    return {
        'overall': overall,
        'by_language': by_language,
        'by_domain': by_domain,
        'by_source_model': by_model,
        'by_text_length': by_length,
        'error_analysis': {
            'total_errors': len(errors),
            'false_positives': len(false_positives),
            'false_negatives': len(false_negatives),
            'fp_examples': false_positives[:5],
            'fn_examples': false_negatives[:5],
        },
    }


def generate_report(metrics: dict, output_dir: Path):
    """Generate a human-readable benchmark report."""
    report_lines = [
        '# Detex AI Detector — Benchmark Report',
        f'Generated: {time.strftime("%Y-%m-%d %H:%M:%S")}',
        '',
        '## Overall Metrics',
        f'| Metric | Value |',
        f'|--------|-------|',
    ]

    overall = metrics['overall']
    for key in ['total', 'accuracy', 'f1', 'precision', 'recall', 'auc_roc']:
        val = overall.get(key, 'N/A')
        if isinstance(val, float):
            val = f'{val:.4f}'
        report_lines.append(f'| {key} | {val} |')

    report_lines.extend(['', '## By Language', '| Language | Samples | Accuracy | F1 |', '|----------|---------|----------|----|'])
    for lang, m in metrics.get('by_language', {}).items():
        if m['total'] > 0:
            report_lines.append(f"| {lang} | {m['total']} | {m.get('accuracy', 0):.4f} | {m.get('f1', 0):.4f} |")

    report_lines.extend(['', '## By Source AI Model', '| Model | Samples | Accuracy | F1 |', '|-------|---------|----------|----|'])
    for model, m in metrics.get('by_source_model', {}).items():
        if m['total'] > 0:
            report_lines.append(f"| {model} | {m['total']} | {m.get('accuracy', 0):.4f} | {m.get('f1', 0):.4f} |")

    report_lines.extend(['', '## By Text Length', '| Length | Samples | Accuracy | F1 |', '|--------|---------|----------|----|'])
    for bucket, m in metrics.get('by_text_length', {}).items():
        if m['total'] > 0:
            report_lines.append(f"| {bucket} | {m['total']} | {m.get('accuracy', 0):.4f} | {m.get('f1', 0):.4f} |")

    ea = metrics.get('error_analysis', {})
    report_lines.extend([
        '',
        '## Error Analysis',
        f"- Total errors: {ea.get('total_errors', 0)}",
        f"- False positives (human → ai): {ea.get('false_positives', 0)}",
        f"- False negatives (ai → human): {ea.get('false_negatives', 0)}",
    ])

    report = '\n'.join(report_lines)
    (output_dir / 'benchmark_report.md').write_text(report, encoding='utf-8')
    logger.info('Report saved to %s', output_dir / 'benchmark_report.md')
    print('\n' + report)


def main(args):
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info('Device: %s', device)

    # Load model
    logger.info('Loading model from: %s', args.model_path)
    tokenizer = AutoTokenizer.from_pretrained(args.model_path)
    model = AutoModelForSequenceClassification.from_pretrained(args.model_path)
    model.to(device)

    # Load test data
    dataset = BenchmarkDataset(args.test_file, tokenizer, args.max_length)
    dataloader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=4)

    logger.info('Test set: %d samples', len(dataset))

    # Evaluate
    start = time.monotonic()
    results = evaluate_model(model, dataloader, dataset, device)
    eval_time = time.monotonic() - start
    logger.info('Evaluation completed in %.1f seconds', eval_time)

    # Compute metrics
    metrics = compute_stratified_metrics(results)
    metrics['eval_time_sec'] = round(eval_time, 1)
    metrics['samples_per_second'] = round(len(dataset) / eval_time, 1)

    # Save
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(output_dir / 'benchmark_results.json', 'w') as f:
        json.dump(metrics, f, indent=2, default=str)

    with open(output_dir / 'per_sample_results.jsonl', 'w', encoding='utf-8') as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    generate_report(metrics, output_dir)

    # Summary
    o = metrics['overall']
    logger.info('═══ BENCHMARK SUMMARY ═══')
    logger.info('Accuracy: %.4f | F1: %.4f | Precision: %.4f | Recall: %.4f | AUC: %.4f',
                o['accuracy'], o['f1'], o['precision'], o['recall'], o['auc_roc'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Detex Benchmark Suite')
    parser.add_argument('--model_path', required=True, help='Path to fine-tuned model')
    parser.add_argument('--test_file', required=True, help='Path to test.jsonl')
    parser.add_argument('--output_dir', default='models/xlm-roberta-ai-detector/benchmark')
    parser.add_argument('--batch_size', type=int, default=32)
    parser.add_argument('--max_length', type=int, default=512)
    args = parser.parse_args()
    main(args)
