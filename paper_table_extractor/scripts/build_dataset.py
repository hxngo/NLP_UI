import os
import json
import argparse
from pathlib import Path

from src.pipeline import PaperTableExtractionPipeline


def build_dataset(raw_dir: str, output_jsonl: str, max_samples_per_paper: int, include_context: bool):
    config = {
        'output_dir': 'output',
        'pdf_parser': {},
        'table_extraction': {},
        'llm': {}
    }
    pipeline = PaperTableExtractionPipeline(config)

    raw_path = Path(raw_dir)
    files = sorted([p for p in raw_path.glob('**/*.pdf')])
    os.makedirs(os.path.dirname(output_jsonl), exist_ok=True)

    with open(output_jsonl, 'w', encoding='utf-8') as fout:
        for pdf_path in files:
            try:
                result = pipeline.process_pdf(str(pdf_path), use_llm=False)
                paper_id = Path(pdf_path).stem
                total = 0
                for t in result.get('tables', []):
                    if total >= max_samples_per_paper:
                        break
                    sample = {
                        'paper_id': paper_id,
                        'page_number': t.get('page_number'),
                        'table_id': t.get('table_id'),
                        'table_text': t.get('text') or '',
                        'table_cells': t.get('cells') or [],
                        'context': t.get('context') if include_context else None,
                        'target_json': {
                            'paper_info': result.get('paper_info', {}),
                            'tables': [t],
                            'experiments': result.get('experiments', [])
                        },
                        'source': os.path.basename(str(pdf_path))
                    }
                    fout.write(json.dumps(sample, ensure_ascii=False) + '\n')
                    total += 1
                print(f"✔ {pdf_path.name}: {total} samples")
            except Exception as e:
                print(f"✖ {pdf_path.name}: {e}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw_dir', default='datasets/raw')
    parser.add_argument('--output_jsonl', default='datasets/processed/train.jsonl')
    parser.add_argument('--max_samples_per_paper', type=int, default=50)
    parser.add_argument('--include_context', action='store_true')
    args = parser.parse_args()

    build_dataset(
        raw_dir=args.raw_dir,
        output_jsonl=args.output_jsonl,
        max_samples_per_paper=args.max_samples_per_paper,
        include_context=args.include_context,
    )


if __name__ == '__main__':
    main()
