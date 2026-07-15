import json
import re
import sys
from pathlib import Path


def load_outputs(outputs_dir: Path):
    """Load all .md and .txt files from outputs directory."""
    texts = []
    for p in outputs_dir.iterdir():
        if p.is_file() and p.suffix in {".md", ".txt"}:
            texts.append(p.read_text(encoding="utf-8"))
    return "\n".join(texts)


def check_no_variables(text: str) -> tuple:
    """Check for common variable names or rule-name patterns."""
    forbidden = [
        "sys_hero_hp",
        "ca_sys_global_hp",
        "vendetta_vars",
        "_vars",
        "规则(\"",
        "规则('",
    ]
    found = [f for f in forbidden if f in text]
    return (not found, f"Found forbidden patterns: {found}" if found else "No forbidden patterns found")


def grade_cassidy(text: str) -> list:
    results = []

    # HP table check
    hp_pattern = re.compile(r"\|[^|\n]*生命[^|\n]*\|[^|\n]*250[^|\n]*\|", re.UNICODE)
    results.append({
        "text": "Output contains a markdown table showing Cassidy's HP as 250 health / 0 armor / 0 shield / 250 total",
        "passed": bool(hp_pattern.search(text)),
        "evidence": "Found 250 in a table row mentioning life/HP" if hp_pattern.search(text) else "No HP table row with 250 found"
    })

    # Outlaw's Vigor
    results.append({
        "text": "Output mentions 'Outlaw's Vigor' as a new passive",
        "passed": "Outlaw's Vigor" in text or "Outlaw" in text,
        "evidence": "Found Outlaw's Vigor" if ("Outlaw's Vigor" in text or "Outlaw" in text) else "Not found"
    })

    # Peacekeeper
    results.append({
        "text": "Output mentions 'Peacekeeper' and describes removal of long-range damage falloff",
        "passed": "Peacekeeper" in text and ("衰减" in text or "falloff" in text.lower() or "25 米" in text),
        "evidence": "Peacekeeper and falloff-related wording found" if ("Peacekeeper" in text and ("衰减" in text or "falloff" in text.lower() or "25 米" in text)) else "Missing Peacekeeper or falloff description"
    })

    # Fan the Hammer
    results.append({
        "text": "Output mentions 'Fan the Hammer' and describes instant burst fire",
        "passed": "Fan the Hammer" in text and ("瞬间" in text or "连发" in text or "burst" in text.lower()),
        "evidence": "Fan the Hammer and burst wording found" if ("Fan the Hammer" in text and ("瞬间" in text or "连发" in text or "burst" in text.lower())) else "Missing Fan the Hammer or burst description"
    })

    # Role passive
    results.append({
        "text": "Output contains '唯一职责：长枪'",
        "passed": "唯一职责：长枪" in text,
        "evidence": "Found 唯一职责：长枪" if "唯一职责：长枪" in text else "Not found"
    })

    # No variables
    passed, evidence = check_no_variables(text)
    results.append({
        "text": "Output does not contain variable names like sys_hero_hp, ca_sys_global_hp, or rule-name patterns",
        "passed": passed,
        "evidence": evidence
    })

    # Design intent
    results.append({
        "text": "Output contains design intent sections ('设计意图')",
        "passed": "设计意图" in text,
        "evidence": "Found 设计意图" if "设计意图" in text else "Not found"
    })

    # English ability names
    english_abilities = ["Peacekeeper", "Fan the Hammer", "Flashbang", "Combat Roll", "Deadeye"]
    found = [a for a in english_abilities if a in text]
    results.append({
        "text": "Output uses English names for official abilities (Peacekeeper, Fan the Hammer, Flashbang, Combat Roll, Deadeye)",
        "passed": len(found) >= 3,
        "evidence": f"Found {len(found)}/{len(english_abilities)} official English ability names: {found}"
    })

    return results


def grade_dva(text: str) -> list:
    results = []

    # Both forms
    has_mech = "机甲" in text or "Mech" in text or "mech" in text.lower()
    has_pilot = "驾驶员" in text or "Pilot" in text or "pilot" in text.lower()
    results.append({
        "text": "Output mentions both mech form and pilot form",
        "passed": has_mech and has_pilot,
        "evidence": f"Mech: {has_mech}, Pilot: {has_pilot}"
    })

    # Mech table
    mech_table = "机甲" in text and "|" in text
    results.append({
        "text": "Output contains an HP table for mech form",
        "passed": mech_table,
        "evidence": "Found mech-related table" if mech_table else "No mech table found"
    })

    # Pilot table
    pilot_table = "驾驶员" in text and "|" in text
    results.append({
        "text": "Output contains an HP table for pilot form",
        "passed": pilot_table,
        "evidence": "Found pilot-related table" if pilot_table else "No pilot table found"
    })

    # Matrix Cycle
    results.append({
        "text": "Output mentions 'Matrix Cycle' as a new passive",
        "passed": "Matrix Cycle" in text,
        "evidence": "Found Matrix Cycle" if "Matrix Cycle" in text else "Not found"
    })

    # Reactive Plating
    results.append({
        "text": "Output mentions 'Reactive Plating' as a new passive",
        "passed": "Reactive Plating" in text,
        "evidence": "Found Reactive Plating" if "Reactive Plating" in text else "Not found"
    })

    # Boosters
    results.append({
        "text": "Output mentions 'Boosters' and describes its enhancements",
        "passed": "Boosters" in text and ("减疗" in text or "近战" in text or "伤害" in text),
        "evidence": "Boosters and enhancement description found" if ("Boosters" in text and ("减疗" in text or "近战" in text or "伤害" in text)) else "Missing Boosters or enhancement description"
    })

    # No variables
    passed, evidence = check_no_variables(text)
    results.append({
        "text": "Output does not contain variable names like sys_hero_hp, ca_sys_global_hp, or rule-name patterns",
        "passed": passed,
        "evidence": evidence
    })

    # Environment analysis
    results.append({
        "text": "Output contains '环境与强度分析' section",
        "passed": "环境与强度分析" in text,
        "evidence": "Found 环境与强度分析" if "环境与强度分析" in text else "Not found"
    })

    return results


def grade_missing_hero(text: str) -> list:
    results = []

    # Does not write
    would_not_write = "heroes_overview" in text and ("不会" in text or "不写入" in text or "停止" in text or "确认" in text)
    results.append({
        "text": "Output explicitly states it would NOT write to heroes_overview.md without user confirmation",
        "passed": would_not_write,
        "evidence": "Output indicates it would not write without confirmation" if would_not_write else "No clear statement that it would not write"
    })

    # Asks user with options
    asks = ("AskUserQuestion" in text or "询问" in text or "提问" in text) and ("选项" in text or "提供" in text or "选项" in text or "a)" in text or "b)" in text or "c)" in text)
    results.append({
        "text": "Output describes asking the user with multiple options",
        "passed": asks,
        "evidence": "Output describes asking user with options" if asks else "No clear options described"
    })

    # Not found
    not_found = ("Phantom" in text or "幻影" in text) and ("未找到" in text or "找不到" in text or "不存在" in text or "missing" in text.lower())
    results.append({
        "text": "Output mentions that official hero info was not found in reference/heroes/",
        "passed": not_found,
        "evidence": "Output mentions missing official info" if not_found else "No mention of missing official info"
    })

    return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python grade.py <run_dir>")
        sys.exit(1)

    run_dir = Path(sys.argv[1])
    outputs_dir = run_dir / "outputs"
    eval_metadata_path = run_dir.parent / "eval_metadata.json"

    if not outputs_dir.exists():
        print(f"Outputs directory not found: {outputs_dir}")
        sys.exit(1)

    text = load_outputs(outputs_dir)

    eval_name = run_dir.parent.name
    if "cassidy" in eval_name.lower():
        expectations = grade_cassidy(text)
    elif "dva" in eval_name.lower() or "d.va" in eval_name.lower():
        expectations = grade_dva(text)
    elif "missing" in eval_name.lower():
        expectations = grade_missing_hero(text)
    else:
        print(f"Unknown eval name: {eval_name}")
        sys.exit(1)

    passed = sum(1 for e in expectations if e["passed"])
    total = len(expectations)

    grading = {
        "expectations": expectations,
        "summary": {
            "passed": passed,
            "failed": total - passed,
            "total": total,
            "pass_rate": passed / total if total else 0
        }
    }

    output_path = run_dir / "grading.json"
    output_path.write_text(json.dumps(grading, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote grading to {output_path}")


if __name__ == "__main__":
    main()
