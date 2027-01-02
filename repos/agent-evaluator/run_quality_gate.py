#!/usr/bin/env python3
"""Evaluate a release gate from JSON metrics without making API calls.

Example:
  python3 run_quality_gate.py --metrics metrics.json --requirements gate.json
"""
import argparse
import json
from studio.methodology import evaluate_quality_gate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--metrics', required=True)
    parser.add_argument('--requirements', required=True)
    args = parser.parse_args()
    metrics = json.load(open(args.metrics, encoding='utf-8'))
    requirements = json.load(open(args.requirements, encoding='utf-8'))
    result = evaluate_quality_gate(metrics, requirements)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
