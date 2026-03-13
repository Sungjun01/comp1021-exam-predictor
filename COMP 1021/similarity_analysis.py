"""
Cosine Similarity Analysis: Real Exam Questions vs Generated Questions
"""
import json
import numpy as np
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from collections import Counter, defaultdict
from predictor import load_data, normalize_topic, predict_next_exam
from question_generator import generate_question, generate_full_exam, GENERATORS


def cosine_sim(a, b):
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def main():
    data = load_data("exam.json")
    predictions = predict_next_exam(data)

    # Generate large sample (using prediction-weighted selection)
    NUM_SAMPLES = 500
    generated = []
    for _ in range(NUM_SAMPLES):
        q = generate_question(predictions=predictions)
        generated.append(q)
    for _ in range(25):
        exam = generate_full_exam(predictions, num_questions=8)
        generated.extend(exam)

    print("=" * 70)
    print("  COSINE SIMILARITY ANALYSIS: Real Exam vs Generated Questions")
    print("=" * 70)
    print(f"\n  Real questions: {len(data)}")
    print(f"  Generated questions: {len(generated)}")

    # ── 1. Topic Distribution ──
    print("\n" + "=" * 70)
    print("  [1] Topic Distribution Cosine Similarity")
    print("-" * 70)

    real_topics = Counter()
    for q in data:
        for t in q["topic"]:
            real_topics[normalize_topic(t)] += 1

    gen_topics = Counter()
    for q in generated:
        gen_topics[q["topic"]] += 1

    all_topics = sorted(set(list(real_topics.keys()) + list(gen_topics.keys())))

    real_vec = np.array([real_topics.get(t, 0) for t in all_topics], dtype=float)
    gen_vec = np.array([gen_topics.get(t, 0) for t in all_topics], dtype=float)

    real_prop = real_vec / real_vec.sum() if real_vec.sum() > 0 else real_vec
    gen_prop = gen_vec / gen_vec.sum() if gen_vec.sum() > 0 else gen_vec

    topic_sim = cosine_sim(real_prop, gen_prop)
    print(f"\n  Cosine Similarity (Topic Distribution): {topic_sim:.4f}")

    print(f"\n  {'Topic':<30} {'Real %':>8} {'Gen %':>8} {'Diff':>8}")
    print(f"  {'-'*30} {'------':>8} {'------':>8} {'------':>8}")
    for i, t in enumerate(all_topics):
        r = real_prop[i] * 100
        g = gen_prop[i] * 100
        if r > 0 or g > 0:
            diff = g - r
            marker = ""
            if g == 0 and r > 2:
                marker = " <<< MISSING"
            elif r == 0 and g > 0:
                marker = " +++ EXTRA"
            print(f"  {t:<30} {r:>7.1f}% {g:>7.1f}% {diff:>+7.1f}%{marker}")

    # ── 2. Marks Distribution ──
    print("\n" + "=" * 70)
    print("  [2] Marks Distribution Cosine Similarity")
    print("-" * 70)

    real_marks = Counter(q["marks"] for q in data)
    gen_marks = Counter(q["marks"] for q in generated)

    all_mark_vals = sorted(set(list(real_marks.keys()) + list(gen_marks.keys())))
    real_marks_vec = np.array([real_marks.get(m, 0) for m in all_mark_vals], dtype=float)
    gen_marks_vec = np.array([gen_marks.get(m, 0) for m in all_mark_vals], dtype=float)

    real_marks_prop = real_marks_vec / real_marks_vec.sum()
    gen_marks_prop = gen_marks_vec / gen_marks_vec.sum()

    marks_sim = cosine_sim(real_marks_prop, gen_marks_prop)
    print(f"\n  Cosine Similarity (Marks Distribution): {marks_sim:.4f}")

    print(f"\n  {'Marks':>6} {'Real %':>8} {'Gen %':>8}")
    print(f"  {'------':>6} {'------':>8} {'------':>8}")
    for i, m in enumerate(all_mark_vals):
        r = real_marks_prop[i] * 100
        g = gen_marks_prop[i] * 100
        print(f"  {m:>6} {r:>7.1f}% {g:>7.1f}%")

    real_marks_avg = np.mean([q["marks"] for q in data])
    gen_marks_avg = np.mean([q["marks"] for q in generated])
    print(f"\n  Avg marks - Real: {real_marks_avg:.1f}, Generated: {gen_marks_avg:.1f}")

    # ── 3. Difficulty Distribution ──
    print("\n" + "=" * 70)
    print("  [3] Difficulty Distribution Cosine Similarity")
    print("-" * 70)

    diff_levels = ["Low", "Medium", "High", "Very High"]
    real_diff = Counter(q["difficulty"] for q in data)
    gen_diff = Counter(q["difficulty"] for q in generated)

    real_diff_vec = np.array([real_diff.get(d, 0) for d in diff_levels], dtype=float)
    gen_diff_vec = np.array([gen_diff.get(d, 0) for d in diff_levels], dtype=float)

    real_diff_prop = real_diff_vec / real_diff_vec.sum() if real_diff_vec.sum() > 0 else real_diff_vec
    gen_diff_prop = gen_diff_vec / gen_diff_vec.sum() if gen_diff_vec.sum() > 0 else gen_diff_vec

    diff_sim = cosine_sim(real_diff_prop, gen_diff_prop)
    print(f"\n  Cosine Similarity (Difficulty Distribution): {diff_sim:.4f}")

    print(f"\n  {'Difficulty':<12} {'Real %':>8} {'Gen %':>8}")
    print(f"  {'-'*12} {'------':>8} {'------':>8}")
    for i, d in enumerate(diff_levels):
        r = real_diff_prop[i] * 100
        g = gen_diff_prop[i] * 100
        print(f"  {d:<12} {r:>7.1f}% {g:>7.1f}%")

    # ── 4. Per-Question Feature Vector Similarity ──
    print("\n" + "=" * 70)
    print("  [4] Per-Question Feature Vector Cosine Similarity")
    print("-" * 70)

    diff_enc = {"Low": 0.25, "Medium": 0.5, "High": 0.75, "Very High": 1.0}
    max_marks_val = max(max(q["marks"] for q in data), max(q["marks"] for q in generated))

    def question_to_vec(topic_str, marks, difficulty):
        vec = []
        for t in all_topics:
            vec.append(1.0 if t == topic_str else 0.0)
        vec.append(marks / max_marks_val)
        vec.append(diff_enc.get(difficulty, 0.5))
        return np.array(vec)

    real_vecs = []
    for q in data:
        for t in q["topic"]:
            nt = normalize_topic(t)
            v = question_to_vec(nt, q["marks"], q["difficulty"])
            real_vecs.append(v)

    gen_vecs = []
    for q in generated:
        v = question_to_vec(q["topic"], q["marks"], q["difficulty"])
        gen_vecs.append(v)

    similarities = []
    for gv in gen_vecs:
        max_sim = max(cosine_sim(gv, rv) for rv in real_vecs)
        similarities.append(max_sim)

    avg_max_sim = np.mean(similarities)
    median_max_sim = np.median(similarities)

    print(f"\n  For each generated Q, max cosine sim to closest real Q:")
    print(f"  Average:  {avg_max_sim:.4f}")
    print(f"  Median:   {median_max_sim:.4f}")
    print(f"  Min:      {np.min(similarities):.4f}")
    print(f"  Max:      {np.max(similarities):.4f}")

    bins = [(0.9, 1.01), (0.8, 0.9), (0.7, 0.8), (0.6, 0.7), (0.5, 0.6), (0.0, 0.5)]
    print(f"\n  Similarity Distribution:")
    for lo, hi in bins:
        count = sum(1 for s in similarities if lo <= s < hi)
        pct = count / len(similarities) * 100
        bar = "#" * int(pct / 2)
        print(f"  {lo:.1f}-{min(hi,1.0):.1f}: {count:>4} ({pct:>5.1f}%) {bar}")

    # ── 5. Full Exam vs Real Years ──
    print("\n" + "=" * 70)
    print("  [5] Full Exam Structure Similarity (vs Real Years)")
    print("-" * 70)

    year_vecs = {}
    years = sorted(set(q["year"] for q in data))
    for y in years:
        year_qs = [q for q in data if q["year"] == y]
        topic_cnt = Counter()
        for q in year_qs:
            for t in q["topic"]:
                topic_cnt[normalize_topic(t)] += 1
        vec = np.array([topic_cnt.get(t, 0) for t in all_topics], dtype=float)
        if vec.sum() > 0:
            vec = vec / vec.sum()
        year_vecs[y] = vec

    exam_sims = defaultdict(list)
    for trial in range(20):
        exam = generate_full_exam(predictions, num_questions=8)
        exam_topics = Counter(q["topic"] for q in exam)
        exam_vec = np.array([exam_topics.get(t, 0) for t in all_topics], dtype=float)
        if exam_vec.sum() > 0:
            exam_vec = exam_vec / exam_vec.sum()
        for y, yv in year_vecs.items():
            sim = cosine_sim(exam_vec, yv)
            exam_sims[y].append(sim)

    print(f"\n  {'Year':>6} {'Avg Sim':>8} {'Max Sim':>8} {'Min Sim':>8}")
    print(f"  {'----':>6} {'------':>8} {'------':>8} {'------':>8}")
    for y in sorted(exam_sims.keys()):
        vals = exam_sims[y]
        print(f"  {y:>6} {np.mean(vals):>8.4f} {np.max(vals):>8.4f} {np.min(vals):>8.4f}")

    overall_exam_sim = np.mean([np.mean(v) for v in exam_sims.values()])

    # ── 6. Topic Coverage ──
    print("\n" + "=" * 70)
    print("  [6] Question Type Pattern Coverage")
    print("-" * 70)

    real_normalized_topics = set()
    for q in data:
        for t in q["topic"]:
            real_normalized_topics.add(normalize_topic(t))

    gen_available_topics = set(GENERATORS.keys())
    covered = real_normalized_topics & gen_available_topics
    uncovered = real_normalized_topics - gen_available_topics

    coverage = len(covered) / len(real_normalized_topics) * 100

    real_topic_freq = Counter()
    for q in data:
        for t in q["topic"]:
            real_topic_freq[normalize_topic(t)] += 1

    total_freq = sum(real_topic_freq.values())
    covered_freq = sum(real_topic_freq[t] for t in covered)
    freq_coverage = covered_freq / total_freq * 100

    print(f"\n  Real exam normalized topics: {len(real_normalized_topics)}")
    print(f"  Generator covers: {len(covered)}/{len(real_normalized_topics)} ({coverage:.1f}%)")
    print(f"  Frequency-weighted coverage: {covered_freq}/{total_freq} ({freq_coverage:.1f}%)")

    if uncovered:
        print(f"\n  Uncovered topics (no generator):")
        for t in sorted(uncovered, key=lambda x: -real_topic_freq[x]):
            cnt = real_topic_freq[t]
            print(f"    - {t} (appears {cnt}x)")

    # ── SUMMARY ──
    print("\n" + "=" * 70)
    print("  FINAL SUMMARY")
    print("=" * 70)

    weighted = (topic_sim*0.3 + marks_sim*0.2 + diff_sim*0.2 +
                avg_max_sim*0.15 + overall_exam_sim*0.15)

    print(f"""
  Metric                                Cosine Similarity
  ---------------------------------------- ---------------
  [1] Topic Distribution                     {topic_sim:.4f}
  [2] Marks Distribution                     {marks_sim:.4f}
  [3] Difficulty Distribution                {diff_sim:.4f}
  [4] Per-Question (avg max to real)         {avg_max_sim:.4f}
  [5] Full Exam vs Real Years (avg)          {overall_exam_sim:.4f}
  ---------------------------------------- ---------------
  Weighted Overall                           {weighted:.4f}

  Topic Coverage: {coverage:.1f}% (categories), {freq_coverage:.1f}% (frequency-weighted)
""")

    if weighted >= 0.9:
        verdict = "EXCELLENT - Very closely matches real exam patterns"
    elif weighted >= 0.8:
        verdict = "GOOD - Reasonably matches real exam patterns"
    elif weighted >= 0.7:
        verdict = "FAIR - Some similarity but notable differences exist"
    else:
        verdict = "POOR - Significant mismatch with real exam patterns"

    print(f"  Verdict: {verdict}")

    # Specific recommendations
    print(f"\n  Key Findings:")
    if topic_sim < 0.8:
        print(f"  [!] Topic distribution mismatch ({topic_sim:.2f}) - Turtle Graphics is {real_prop[all_topics.index('Turtle Graphics')]*100:.0f}% of real but {gen_prop[all_topics.index('Turtle Graphics')]*100 if 'Turtle Graphics' in gen_topics else 0:.0f}% of generated")
    if marks_sim < 0.8:
        print(f"  [!] Marks distribution mismatch ({marks_sim:.2f}) - Real avg {real_marks_avg:.1f} vs Gen avg {gen_marks_avg:.1f}")
    if len(uncovered) > 0:
        print(f"  [!] {len(uncovered)} topic categories have no generator (e.g., {list(uncovered)[:3]})")
    if diff_sim > 0.9:
        print(f"  [OK] Difficulty distribution matches well ({diff_sim:.2f})")
    if avg_max_sim > 0.9:
        print(f"  [OK] Individual questions closely match real patterns ({avg_max_sim:.2f})")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
