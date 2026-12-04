#!/usr/bin/env python3
"""
Detex — Deploy Fine-tuned Model to Production.

Copies the best model checkpoint to ML service directory,
validates it loads correctly, and optionally restarts services.

Usage:
    # Validate and deploy
    python scripts/training/deploy_model.py \
        --model_path models/xlm-roberta-ai-detector/best \
        --target detection

    # Deploy with service restart
    python scripts/training/deploy_model.py \
        --model_path models/xlm-roberta-ai-detector/best \
        --target detection \
        --restart
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

DEPLOY_TARGETS = {
    'detection': {
        'dest': 'ml_services/detection_service/models/weights',
        'env_var': 'CLASSIFIER_MODEL',
        'env_value': './models/weights',
        'service': 'ml-detection',
    },
    'deepfake': {
        'dest': 'ml_services/media_service/models/deepfake_weights',
        'env_var': 'DEEPFAKE_MODEL',
        'env_value': './models/deepfake_weights',
        'service': 'ml-media',
    },
    'ai_image': {
        'dest': 'ml_services/media_service/models/ai_image_weights',
        'env_var': 'AI_IMAGE_MODEL',
        'env_value': './models/ai_image_weights',
        'service': 'ml-media',
    },
    'voice_clone': {
        'dest': 'ml_services/media_service/models/voice_clone_weights',
        'env_var': 'VOICE_CLONE_MODEL',
        'env_value': './models/voice_clone_weights',
        'service': 'ml-media',
    },
}


def validate_model(model_path: Path) -> bool:
    """Validate that the model loads correctly."""
    logger.info('Validating model at: %s', model_path)

    required_files = ['config.json']
    for f in required_files:
        if not (model_path / f).exists():
            logger.error('Missing required file: %s', f)
            return False

    # Check for model weights
    has_weights = any(
        (model_path / f).exists()
        for f in ['model.safetensors', 'pytorch_model.bin', 'model.safetensors.index.json']
    )
    if not has_weights:
        logger.error('No model weights found (model.safetensors or pytorch_model.bin)')
        return False

    # Try loading
    try:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        logger.info('Loading tokenizer...')
        tokenizer = AutoTokenizer.from_pretrained(str(model_path))

        logger.info('Loading model...')
        model = AutoModelForSequenceClassification.from_pretrained(str(model_path))

        # Quick inference test
        inputs = tokenizer('This is a test sentence.', return_tensors='pt', truncation=True, max_length=512)
        outputs = model(**inputs)
        import torch
        probs = torch.softmax(outputs.logits, dim=-1)
        logger.info('Test inference: human=%.4f, ai=%.4f', probs[0][0].item(), probs[0][1].item())

        # Check model config
        config = model.config
        if config.num_labels != 2:
            logger.error('Model has %d labels, expected 2', config.num_labels)
            return False

        logger.info('Model validation PASSED')
        return True

    except Exception as e:
        logger.error('Model validation FAILED: %s', e)
        return False


def deploy_model(model_path: Path, target: str, restart: bool):
    """Deploy model to ML service directory."""
    if target not in DEPLOY_TARGETS:
        logger.error('Unknown target: %s. Available: %s', target, list(DEPLOY_TARGETS.keys()))
        sys.exit(1)

    config = DEPLOY_TARGETS[target]
    dest_path = Path(config['dest'])

    # Validate
    if not validate_model(model_path):
        logger.error('Model validation failed. Aborting deployment.')
        sys.exit(1)

    # Backup existing model
    if dest_path.exists():
        backup_path = dest_path.parent / f'{dest_path.name}_backup_{os.getpid()}'
        logger.info('Backing up existing model to: %s', backup_path)
        shutil.copytree(dest_path, backup_path)

    # Deploy
    logger.info('Deploying model to: %s', dest_path)
    dest_path.mkdir(parents=True, exist_ok=True)

    for item in model_path.iterdir():
        dest_item = dest_path / item.name
        if item.is_file():
            shutil.copy2(item, dest_item)
        elif item.is_dir():
            shutil.copytree(item, dest_item, dirs_exist_ok=True)

    # Save deployment metadata
    metadata = {
        'source_path': str(model_path),
        'target': target,
        'deployed_at': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
    }

    # Load benchmark metrics if available
    benchmark_file = model_path.parent / 'benchmark' / 'benchmark_results.json'
    if benchmark_file.exists():
        with open(benchmark_file) as f:
            metadata['benchmark'] = json.load(f).get('overall', {})

    with open(dest_path / 'deployment_metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)

    logger.info('Model deployed successfully')
    logger.info('Set environment variable: %s=%s', config['env_var'], config['env_value'])

    # Restart service
    if restart:
        service = config['service']
        logger.info('Restarting service: %s', service)
        try:
            subprocess.run(
                ['docker', 'compose', 'restart', service],
                check=True,
                timeout=120,
            )
            logger.info('Service %s restarted successfully', service)
        except subprocess.CalledProcessError as e:
            logger.error('Failed to restart service: %s', e)
        except FileNotFoundError:
            logger.warning('docker compose not found. Restart the service manually.')
    else:
        logger.info('Run: docker compose restart %s', config['service'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Detex Model Deployment')
    parser.add_argument('--model_path', required=True, help='Path to fine-tuned model')
    parser.add_argument('--target', required=True, choices=list(DEPLOY_TARGETS.keys()))
    parser.add_argument('--restart', action='store_true', help='Restart the ML service after deploy')
    args = parser.parse_args()

    deploy_model(Path(args.model_path), args.target, args.restart)
