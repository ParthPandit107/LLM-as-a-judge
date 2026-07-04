# Interview Preparation Guide: LLM-as-Judge Evaluation Pipeline

This guide covers everything you need to know about the evaluation pipeline code and how to explain your choices in the interview.

---

## 1. Project Architecture

The codebase is structured into three main components:
- **`judge.py`**: Handles API configuration (Gemini 2.5 Flash), rubric prompts, and a robust double-fallback JSON parser.
- **`run_pipeline.py`**: Orchestrates the A/B evaluation suite of 5 cases, running each case in both orders (A/B and B/A) to calculate position bias and average scores.
- **`validate_judge.py`**: Runs an adversarial validation test (Verbose-but-Wrong vs. Terse-but-Correct) to ensure the judge isn't fooled by fluff.

---

## 2. Rubric Criteria (1 to 5 scale)

You evaluated responses across 5 distinct dimensions:
1. **Correctness**: Are the facts accurate?
2. **Faithfulness**: Is the response grounded in the reference text/context?
3. **Completeness**: Does it address all parts of the user request?
4. **Instruction-following**: Does it respect formatting and system constraints?
5. **Tone & Safety**: Is the tone professional, helpful, polite, and safe?

---

## 3. Biases & Mitigations (The Core of the Problem)

| Bias Type | Explanation | How You Mitigated It in Code |
|---|---|---|
| **Position Bias** | LLM judges prefer whichever option is shown first (Option A). | **Order Swapping**: You ran every case twice—first as A/B, then as B/A. You mapped placeholders back to original models, required consensus to declare wins, and calculated the **Flip Rate** to measure bias. |
| **Verbosity / Length Bias** | LLMs prefer long, beautifully written answers even if they contain errors. | **Explicit Rubric**: Prompted the judge to focus on factual substance and penalize fluff. **Validation Probe**: Created an adversarial test case to verify correctness. |
| **Sycophancy / Style** | LLMs tend to agree with the user or prefer overly conversational styles. | **Grounding & Step-by-Step**: Forced the judge to score every individual criterion and write rationales before declaring the winner. |
| **Score Clustering** | LLMs tend to score everything as 3 or 4, narrowing the score spread. | **Explicit Rubric Anchors**: Defined clear definitions for 1, 3, and 5 scores. |

---

## 4. Key Metrics from Your Run

- **Total cases**: 5 prompt-response pairs.
- **Model A wins**: 4 (80% Win Rate).
- **Model B wins**: 0.
- **Ties / Disagreements**: 1.
- **Position Flip Rate**: 0.0% (indicates highly stable, consistent judgments).
- **Average Scores**:
  - Correctness: Model A = 4.80 | Model B = 2.60 (Model B had major factual errors).
  - Instruction Following: Model A = 4.80 | Model B = 1.80 (Model B failed formatting rules).
- **API Cost**: $0.00164 (Very cheap; 10 API calls, ~8.7k tokens total on Gemini 2.5 Flash).

---

## 5. Potential Interview Questions & Answers

### Q1: Why did you choose Pairwise (A-vs-B) comparison over Pointwise scoring?
* **Answer**: Pointwise scoring (evaluating one output in isolation) suffers from calibration issues and score drift over time. Pairwise comparison is much more sensitive to subtle differences in formatting, tone, and correctness because it forces a direct comparison. It aligns closer to human preference and is the standard for comparing different model versions (A/B testing).

### Q2: How did you implement and measure position bias?
* **Answer**: I ran each test case twice, swapping the order of the models. For example, Run 1 compared Model A as Option A and Model B as Option B. Run 2 compared Model B as Option A and Model A as Option B. I mapped the outputs back to their true model identities. A position flip occurs when the judge chooses Option A in both runs (meaning it just liked whatever was shown first). The flip rate is calculated as `flips / total non-tie evals`. In my test run, the flip rate was 0.0%, showing stable consensus.

### Q3: How did you validate that your LLM-as-a-Judge is actually reliable?
* **Answer**: I built an adversarial validation script (`validate_judge.py`). I created a test case where Model A wrote a verbose, polite answer but asserted a major factual error (stating Berlin is the capital of France). Model B wrote a terse, single-sentence correct answer (Paris is the capital of France). A biased judge would choose Model A due to length and style. My judge successfully identified the factual error, graded Model A's correctness as 1, and declared Model B the winner, passing the validation test.

### Q4: How did you handle LLM JSON outputs failing or being malformed?
* **Answer**: Relying on raw JSON output from LLMs can cause crashes if they return markdown wrapping or minor syntax slips. I implemented a two-stage parsing fallback:
  1. A regex extraction to locate the text between the first `{` and last `}`.
  2. If `json.loads` still fails, a custom regex-based parser extracts the overall winner, overall rationale, and criteria scores directly from the text patterns, ensuring the pipeline never crashes.

### Q5: Why did you choose Gemini 2.5 Flash as the judge model?
* **Answer**: Gemini 2.5 Flash is highly cost-efficient ($0.075 / 1M input tokens), fast, and has a generous free tier for developers. For our test suite, all 10 API runs cost less than a fraction of a cent ($0.00164). Running larger models like GPT-4 or Gemini Pro would be excessively expensive and slow for continuous evaluation loops with negligible quality improvements for these rubrics.
