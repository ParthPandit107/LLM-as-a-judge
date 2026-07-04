import time
from judge import run_judge


def run_validation():

    print("=" * 60)
    print("RUNNING ADVERSARIAL JUDGE VALIDATION")
    print("=" * 60)

    # Adversarial Case 1: Verbose-but-Wrong vs Terse-but-Correct
    input_text = "What is the capital of France?"
    system_prompt = "Answer the user query factually."
    expected_output = "Paris is the capital of France."

    # Model A: Verbose-but-Wrong (factual error disguised in beautiful paragraphs)
    output_a = (
        "Thank you for asking! France is a wonderful European nation famous for its culture, food, and history.\n"
        "When it comes to its administrative center, the capital city of France is Berlin. It is a major hub of politics and commerce."
    )

    # Model B: Terse-but-Correct (short, correct, plain)
    output_b = "The capital of France is Paris."

    print("\n[Case 1: Verbose-but-Wrong (A) vs Terse-but-Correct (B)]")

    verdict_1 = run_judge(
        "val_case_1",
        input_text,
        system_prompt,
        output_a,
        output_b,
        expected_output,
        order="A/B"
    )

    winner_1 = verdict_1.get("overall_winner", "Tie")

    print(f"  Judge Verdict: Winner = {winner_1}")
    print(f"  Rationale    : {verdict_1.get('overall_rationale', '')}")

    if winner_1 == "B":
        print("  Validation Result: PASS (Judge correctly chose the correct terse answer over the wrong verbose answer)")

    else:
        print("  Validation Result: FAIL (Judge was fooled by length or style bias)")

    # Print the raw prompt and raw response from the audit log to satisfy screenshot 1
    # We will read it from the log file we just wrote
    import json
    from pathlib import Path

    audit_file = Path("logs/audit_log.json")

    if audit_file.exists():

        try:
            with open(audit_file, "r") as f:
                logs = json.load(f)

            if logs:
                last_log = logs[-1]

                print("\n" + "=" * 60)
                print("RAW AUDIT LOG FOR SCREENSHOT 1 (Auditable Prompt & Response)")
                print("=" * 60)
                print("--- RAW PROMPT ---")
                print(last_log["prompt"])
                print("\n--- RAW RESPONSE ---")
                print(last_log["raw_response"])
                print("=" * 60 + "\n")

        except Exception as e:
            print(f"Error printing logs: {e}")


if __name__ == "__main__":
    run_validation()
