"""ప్రతి ప్రాంప్ట్ అయిన వెంటనే రిపోర్ట్ చూపించి, ఫైల్స్‌లో సేవ్ చేస్తుంది."""
import json
import os

import notifier


class Reporter:
    def __init__(self, folder: str):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self.state_path = os.path.join(folder, "state.json")
        self.report_path = os.path.join(folder, "report.md")
        self.state = self._load()

    def _load(self):
        if os.path.exists(self.state_path):
            try:
                with open(self.state_path, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def is_done(self, index: int, phash: str) -> bool:
        rec = self.state.get(str(index))
        return bool(rec and rec["status"] == "success" and rec["hash"] == phash)

    def save_output(self, index: int, text: str) -> str:
        path = os.path.join(self.folder, f"prompt_{index:02d}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def report(self, index: int, total: int, rec: dict):
        """ఒక ప్రాంప్ట్ రిజల్ట్: స్క్రీన్ + report.md + state.json (వెంటనే)."""
        ok = rec["status"] == "success"
        lines = [
            "=" * 50,
            f"ప్రాంప్ట్ {index}/{total}",
            f"ప్రాంప్ట్: {rec['prompt'][:100]}",
            f"స్టేటస్: {'✅ సక్సెస్' if ok else '❌ ఫెయిల్'}  ({rec['seconds']}s)",
        ]
        if ok:
            lines += [f"సారాంశం: {rec['summary']}", f"ఫైల్: {rec['file']}"]
        else:
            lines += [f"ఎర్రర్: {rec['error']}"]
        block = "\n".join(lines)
        print(block, flush=True)
        notifier.send(block)
        if ok:
            notifier.send_file(rec["file"], f"ప్రాంప్ట్ {index}/{total} రిజల్ట్")

        with open(self.report_path, "a", encoding="utf-8") as f:
            f.write(block + "\n\n")
        self.state[str(index)] = rec
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    def final_summary(self, total: int):
        ok = sum(1 for r in self.state.values() if r["status"] == "success")
        print("=" * 50)
        print(f"పూర్తి: ✅ {ok} సక్సెస్, ❌ {total - ok} ఫెయిల్ (మొత్తం {total})")
        print(f"పూర్తి రిపోర్ట్: {self.report_path}")
        notifier.send(f"🏁 బ్యాచ్ పూర్తి: ✅ {ok} సక్సెస్, ❌ {total - ok} ఫెయిల్ (మొత్తం {total})")
