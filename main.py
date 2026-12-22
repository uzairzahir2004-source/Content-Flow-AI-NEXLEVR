import argparse
import sys

from contentflow import run_workflow


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the free local ContentFlow AI workflow.")
    parser.add_argument("--brand", default="Duolingo")
    parser.add_argument("--business", default="Online language learning")
    parser.add_argument("--audience", default="Busy beginner and intermediate language learners")
    parser.add_argument("--model", default="qwen3:0.6b")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--theme", default="make language practice small and repeatable")
    args = parser.parse_args()

    try:
        result = run_workflow(
            brand=args.brand,
            business=args.business,
            audience=args.audience,
            theme=args.theme,
            model=args.model,
            ollama_url=args.ollama_url,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Finished run {result['run_id']}.")
    print(f"Outputs: {result['output_dir']}")
    print("Open final_content_pack.md and tool_logs.jsonl.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
