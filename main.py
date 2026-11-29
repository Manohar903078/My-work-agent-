"""వాడకం:
  python main.py single "మీ ప్రాంప్ట్"
  python main.py batch prompts.txt [--fresh]
"""
import argparse
import os
import sys
import time

from batch import load_prompts, prompt_hash
from config import Config
from llm import FatalError, run_prompt
from reporter import Reporter


def process(index, total, prompt, cfg, rep):
    """ఒక ప్రాంప్ట్ రన్ చేసి రికార్డ్ ఇస్తుంది. ఇక్కడ ఎర్రర్ వచ్చినా బ్యాచ్ ఆగదు."""
    print(f"\n▶️  ప్రాంప్ట్ {index}/{total} రన్ అవుతోంది...", flush=True)
    start = time.time()
    rec = {"prompt": prompt, "hash": prompt_hash(prompt), "file": "", "summary": "", "error": ""}
    try:
        output = run_prompt(prompt, cfg)
        rec["file"] = rep.save_output(index, f"# ప్రాంప్ట్\n{prompt}\n\n# రిజల్ట్\n{output}\n")
        rec["summary"] = " ".join(output.split())[:300]
        rec["status"] = "success"
    except FatalError:
        raise
    except Exception as e:
        rec["status"] = "failed"
        rec["error"] = f"{type(e).__name__}: {e}"
    rec["seconds"] = round(time.time() - start, 1)
    rep.report(index, total, rec)
    return rec


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="Dual-Mode Prompt Runner")
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("single", help="ఒక ప్రాంప్ట్")
    s.add_argument("prompt")
    b = sub.add_parser("batch", help="ప్రాంప్ట్స్ ఫైల్ (--- తో వేరు)")
    b.add_argument("file")
    b.add_argument("--fresh", action="store_true", help="పాత ఫలితాలు వదిలి మొదటి నుండి")
    args = ap.parse_args()

    cfg = Config()
    try:
        if args.mode == "single":
            rep = Reporter(os.path.join(cfg.output_dir, "single"))
            process(1, 1, args.prompt, cfg, rep)
        else:
            prompts = load_prompts(args.file)
            if not prompts:
                sys.exit("ఫైల్‌లో ప్రాంప్ట్స్ లేవు.")
            name = os.path.splitext(os.path.basename(args.file))[0]
            rep = Reporter(os.path.join(cfg.output_dir, name))
            if args.fresh:
                rep.state = {}
                if os.path.exists(rep.report_path):
                    os.remove(rep.report_path)
            total = len(prompts)
            print(f"బ్యాచ్ మొదలు: {total} ప్రాంప్ట్స్")
            for i, p in enumerate(prompts, 1):
                if rep.is_done(i, prompt_hash(p)):
                    print(f"⏭️  ప్రాంప్ట్ {i}/{total} ఇప్పటికే పూర్తయింది, స్కిప్.")
                    continue
                process(i, total, p, cfg, rep)
            rep.final_summary(total)
    except FatalError as e:
        sys.exit(f"\n🛑 ఆపేశా: {e}\n(ఇప్పటి వరకు ఫలితాలు సేవ్ అయ్యాయి. సరిచేసి మళ్ళీ రన్ చేస్తే మిగతావి కొనసాగుతాయి.)")
    except KeyboardInterrupt:
        sys.exit("\nమీరు ఆపారు. మళ్ళీ రన్ చేస్తే మిగిలినవి కొనసాగుతాయి.")


if __name__ == "__main__":
    main()
