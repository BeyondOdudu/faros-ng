"""Write synthetic case inputs and precomputed outputs for offline presentation.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import json
from pathlib import Path

from faros_ng.cases import ALL_CASES, operator_template
from faros_ng.core.decision import evaluate_case

OUT = Path(__file__).resolve().parents[1] / "presentation_fallback"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    index = {}
    for name, fn in ALL_CASES.items():
        case = fn()
        slug = name.lower().replace(" ", "_").replace("(", "").replace(")", "")
        res = evaluate_case(case)
        (OUT / f"{slug}.input.json").write_text(case.model_dump_json(indent=2))
        (OUT / f"{slug}.output.json").write_text(json.dumps(res, indent=2, default=str))
        index[name] = {"slug": slug, "run_id": res["run_id"], "decision": res["decision"],
                       "economics_label": res["economics_label"]}
    (OUT / "index.json").write_text(json.dumps(index, indent=2))
    tpl = OUT.parent / "docs" / "templates"
    tpl.mkdir(parents=True, exist_ok=True)
    (tpl / "operator_case_template.json").write_text(operator_template().model_dump_json(indent=2))
    print(json.dumps(index, indent=2))


if __name__ == "__main__":
    main()
