"""
COMP1021 Exam Predictor Dashboard
Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import json
import os


def _dedup_headers(headers):
    """Make duplicate column names unique by appending suffixes."""
    seen = {}
    result = []
    for h in headers:
        if h in seen:
            seen[h] += 1
            result.append(f"{h}_{seen[h]}")
        else:
            seen[h] = 0
            result.append(h)
    return result
from collections import Counter, defaultdict
from predictor import (
    load_data,
    normalize_topic,
    analyze_topic_frequency,
    analyze_topic_by_year,
    analyze_marks_by_topic,
    analyze_difficulty_by_year,
    calculate_topic_appearance_rate,
    predict_next_exam,
    generate_predicted_exam_structure,
)
from question_generator import generate_question, generate_full_exam, GENERATORS

# ── Page Config ──
st.set_page_config(
    page_title="COMP1021 Exam Predictor",
    page_icon="🎯",
    layout="wide",
)

# ── Load Data ──
@st.cache_data
def get_data():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(script_dir, "exam.json")
    return load_data(data_path)

data = get_data()

# ── Sidebar ──
st.sidebar.title("Settings")
target_year = st.sidebar.number_input("Prediction Target Year", 2025, 2030, 2025)
exam_questions = st.sidebar.slider("Expected # of Questions", 5, 15, 8)
exam_total_marks = st.sidebar.slider("Expected Total Marks", 30, 100, 50)

# ── Header ──
st.title("🎯 COMP1021 Exam Question Predictor")
st.markdown("**7년간 기출문제(2018-2024) 기반 시험 문제 예측 시스템**")
st.markdown("---")

# ── Tab Layout ──
tab1, tab2, tab3, tab4, tab5, tab7, tab6 = st.tabs([
    "📊 Topic Analysis",
    "📅 Year Trends",
    "🔮 Predictions",
    "📝 Mock Exam",
    "✏️ Practice Questions",
    "📖 개념 정리",
    "📋 Raw Data",
])

# ══════════════════════════════════════════
# TAB 1: Topic Analysis
# ══════════════════════════════════════════
with tab1:
    st.header("Topic Frequency Analysis")

    col1, col2 = st.columns(2)

    # Topic frequency bar chart
    with col1:
        st.subheader("Overall Topic Frequency")
        freq = analyze_topic_frequency(data)
        freq_df = pd.DataFrame(
            [(t, c) for t, c in freq.most_common(20)],
            columns=["Topic", "Count"],
        )
        st.bar_chart(freq_df.set_index("Topic"), height=500)

    # Topic appearance rate
    with col2:
        st.subheader("Topic Appearance Rate (by Year)")
        appearance = calculate_topic_appearance_rate(data)
        app_data = []
        for topic, info in appearance.items():
            app_data.append({
                "Topic": topic,
                "Appearance Rate": info["appearance_rate"],
                "Years Appeared": info["appearance_count"],
                "Total Years": info["total_years"],
            })
        app_df = pd.DataFrame(app_data).sort_values("Appearance Rate", ascending=False)
        st.bar_chart(app_df.head(20).set_index("Topic")["Appearance Rate"], height=500)

    # Average marks per topic
    st.subheader("Average Marks per Topic")
    marks = analyze_marks_by_topic(data)
    marks_df = pd.DataFrame(
        [(t, m) for t, m in sorted(marks.items(), key=lambda x: x[1], reverse=True)],
        columns=["Topic", "Avg Marks"],
    )
    st.bar_chart(marks_df.head(20).set_index("Topic"), height=400)

# ══════════════════════════════════════════
# TAB 2: Year Trends
# ══════════════════════════════════════════
with tab2:
    st.header("Year-by-Year Trends")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Difficulty Trend")
        diff_trend = analyze_difficulty_by_year(data)
        diff_df = pd.DataFrame(
            [(y, d) for y, d in diff_trend.items()],
            columns=["Year", "Avg Difficulty (1=Low, 3=High)"],
        )
        st.line_chart(diff_df.set_index("Year"), height=300)

    with col2:
        st.subheader("Questions per Year")
        year_counts = Counter(q["year"] for q in data)
        count_df = pd.DataFrame(
            [(y, c) for y, c in sorted(year_counts.items())],
            columns=["Year", "Question Count"],
        )
        st.bar_chart(count_df.set_index("Year"), height=300)

    # Topic heatmap by year
    st.subheader("Topic × Year Heatmap")
    year_topic = analyze_topic_by_year(data)
    all_years = sorted(year_topic.keys())
    all_topics = sorted(set(
        normalize_topic(t)
        for q in data
        for t in q["topic"]
    ))

    # Filter to top topics only
    top_topics = [t for t, _ in freq.most_common(15)]

    heatmap_data = []
    for topic in top_topics:
        row = {"Topic": topic}
        for year in all_years:
            row[str(year)] = year_topic.get(year, {}).get(topic, 0)
        heatmap_data.append(row)
    heatmap_df = pd.DataFrame(heatmap_data).set_index("Topic")
    st.dataframe(
        heatmap_df.style.background_gradient(cmap="YlOrRd", axis=None),
        width="stretch",
        height=600,
    )

    # Difficulty distribution per year
    st.subheader("Difficulty Distribution by Year")
    diff_map = {"Low": 1, "Medium": 2, "High": 3, "Very High": 4}
    diff_dist = defaultdict(lambda: Counter())
    for q in data:
        diff_dist[q["year"]][q["difficulty"]] += 1

    dist_data = []
    for year in sorted(diff_dist.keys()):
        for diff_level in ["Low", "Medium", "High", "Very High"]:
            dist_data.append({
                "Year": year,
                "Difficulty": diff_level,
                "Count": diff_dist[year].get(diff_level, 0),
            })
    dist_df = pd.DataFrame(dist_data)
    pivot_df = dist_df.pivot_table(index="Year", columns="Difficulty", values="Count", fill_value=0)
    st.bar_chart(pivot_df, height=400)

# ══════════════════════════════════════════
# TAB 3: Predictions
# ══════════════════════════════════════════
with tab3:
    st.header(f"🔮 {target_year} Exam Predictions")

    predictions = predict_next_exam(data, target_year=target_year)

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    high_prob = sum(1 for p in predictions.values() if p["probability"] >= 0.8)
    med_prob = sum(1 for p in predictions.values() if 0.5 <= p["probability"] < 0.8)
    low_prob = sum(1 for p in predictions.values() if p["probability"] < 0.5)

    col1.metric("Total Topics Analyzed", len(predictions))
    col2.metric("High Probability (>=80%)", high_prob, delta=None)
    col3.metric("Medium Probability (50-79%)", med_prob, delta=None)
    col4.metric("Low Probability (<50%)", low_prob, delta=None)

    # Prediction table
    st.subheader("Topic Prediction Rankings")
    pred_rows = []
    for topic, info in predictions.items():
        prob = info["probability"]
        if prob >= 0.8:
            risk = "🔴 Very Likely"
        elif prob >= 0.6:
            risk = "🟠 Likely"
        elif prob >= 0.4:
            risk = "🟡 Possible"
        else:
            risk = "🟢 Unlikely"

        pred_rows.append({
            "Likelihood": risk,
            "Topic": topic,
            "Probability": f"{prob:.0%}",
            "Prob_Value": prob,
            "Avg Marks": info["avg_marks"],
            "Last Appeared": info["last_appeared"],
            "Base Rate": f"{info['base_rate']:.0%}",
            "Recency Boost": f"+{info['recency_boost']:.0%}",
            "Streak Bonus": f"+{info['streak_bonus']:.0%}",
        })

    pred_df = pd.DataFrame(pred_rows)
    st.dataframe(
        pred_df[["Likelihood", "Topic", "Probability", "Avg Marks", "Last Appeared", "Base Rate", "Recency Boost", "Streak Bonus"]],
        width="stretch",
        height=600,
    )

    # Probability chart
    st.subheader("Prediction Probability Chart")
    chart_df = pd.DataFrame(
        [(t, info["probability"]) for t, info in list(predictions.items())[:20]],
        columns=["Topic", "Probability"],
    )
    st.bar_chart(chart_df.set_index("Topic"), height=400)

# ══════════════════════════════════════════
# TAB 4: Mock Exam
# ══════════════════════════════════════════
with tab4:
    st.header(f"📝 {target_year} Predicted Exam Structure")
    st.markdown(f"Based on analysis of 7 years of COMP1021 exams, here is a predicted exam with **{exam_questions} questions** totaling **~{exam_total_marks} marks**.")

    predictions = predict_next_exam(data, target_year=target_year)
    exam = generate_predicted_exam_structure(predictions, total_marks=exam_total_marks, num_questions=exam_questions)

    total_marks = 0
    for q in exam:
        total_marks += q["estimated_marks"]
        prob = q["probability"]
        color = "red" if prob >= 0.8 else "orange" if prob >= 0.6 else "green"

        st.markdown(f"""
**{q['question_no']}** — `{q['estimated_marks']} marks` — Difficulty: **{q['estimated_difficulty']}**
- Predicted Topic: **{q['predicted_topic']}**
- Confidence: :{color}[{prob:.0%}]
- Last appeared: {q['last_appeared']}
""")
        st.progress(prob)

    st.markdown(f"### Total Estimated Marks: **{total_marks}**")

    # Study recommendations
    st.markdown("---")
    st.subheader("📚 Study Recommendations")

    must_study = [t for t, info in predictions.items() if info["probability"] >= 0.7]
    should_study = [t for t, info in predictions.items() if 0.4 <= info["probability"] < 0.7]
    bonus_study = [t for t, info in predictions.items() if 0.2 <= info["probability"] < 0.4]

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("### 🔴 Must Study")
        for t in must_study[:10]:
            st.markdown(f"- **{t}**")
    with col2:
        st.markdown("### 🟡 Should Study")
        for t in should_study[:10]:
            st.markdown(f"- {t}")
    with col3:
        st.markdown("### 🟢 Bonus Topics")
        for t in bonus_study[:10]:
            st.markdown(f"- {t}")

# ══════════════════════════════════════════
# TAB 5: Practice Questions
# ══════════════════════════════════════════
with tab5:
    st.header("✏️ Practice Question Generator")
    st.markdown("기출 패턴 기반 변형 문제를 생성합니다. 예측 확률에 따라 가중치가 적용됩니다.")

    predictions = predict_next_exam(data, target_year=target_year)

    # Controls
    col_topic, col_mode = st.columns(2)
    with col_topic:
        available_topics = sorted(GENERATORS.keys())
        topic_choice = st.selectbox(
            "Topic (or Random)",
            ["Random (weighted by prediction)"] + available_topics,
        )
    with col_mode:
        practice_mode = st.radio("Mode", ["Single Question", "Full Exam"], horizontal=True)

    # ── Single Question Mode ──
    if practice_mode == "Single Question":
        if st.button("🎲 Generate New Question", type="primary"):
            selected_topic = None if topic_choice.startswith("Random") else topic_choice
            q = generate_question(topic=selected_topic, predictions=predictions)
            st.session_state["practice_q"] = q

        if "practice_q" in st.session_state:
            q = st.session_state["practice_q"]

            st.markdown("---")
            st.markdown(
                f"**Topic:** `{q['topic']}` | **Marks:** `{q['marks']}` | "
                f"**Difficulty:** `{q['difficulty']}`"
            )
            # Show reference to real exam questions
            if q.get("reference"):
                refs = q["reference"]
                ref_str = " / ".join(refs) if isinstance(refs, list) else str(refs)
                st.caption(f"Similar to: {ref_str}")
            # Show code (if present)
            if q.get("code"):
                st.markdown("#### Code")
                st.code(q["code"], language="python")

            # Show turtle images (for visual selection questions)
            if q.get("images"):
                imgs = q["images"]
                if len(imgs) == 1:
                    st.image(imgs[0], caption="Turtle Drawing Output")
                else:
                    img_cols = st.columns(len(imgs))
                    for i, (col, img) in enumerate(zip(img_cols, imgs)):
                        col.image(img, caption=f"Option {chr(65 + i)}")

            st.markdown(f"#### Question\n{q['question_text']}")

            user_answer = st.text_input("Your Answer:", key="practice_answer")
            if st.button("✅ Check Answer"):
                correct = q["answer"].strip()
                given = user_answer.strip()
                if given.lower() == correct.lower():
                    st.success(f"Correct! The answer is: `{correct}`")
                    st.balloons()
                else:
                    st.error(f"Incorrect. Your answer: `{given}`")
                    st.warning(f"Correct answer: `{correct}`")

            with st.expander("📖 Show Solution & Trace Table"):
                st.markdown("#### Explanation")
                st.markdown(q["explanation"])
                # Show rendered turtle output in solution if available
                if q.get("images") and len(q["images"]) == 1:
                    st.image(q["images"][0], caption="Correct Output")
                if q.get("trace_table"):
                    st.markdown("#### Trace Table")
                    headers = _dedup_headers(q["trace_table"][0])
                    rows = q["trace_table"][1:]
                    trace_df = pd.DataFrame(rows, columns=headers)
                    st.dataframe(trace_df, width="stretch")

    # ── Full Exam Mode ──
    else:
        num_practice = st.slider("Number of questions", 5, 15, 8, key="practice_num")
        if st.button("📄 Generate Full Practice Exam", type="primary"):
            exam_qs = generate_full_exam(predictions, num_questions=num_practice)
            st.session_state["practice_exam"] = exam_qs
            # Clear previous answers
            for k in list(st.session_state.keys()):
                if k.startswith("exam_ans_"):
                    del st.session_state[k]

        if "practice_exam" in st.session_state:
            exam_qs = st.session_state["practice_exam"]
            st.markdown("---")
            total_marks = sum(q["marks"] for q in exam_qs)
            st.markdown(f"**Practice Exam** — {len(exam_qs)} questions, {total_marks} marks total")

            for idx, q in enumerate(exam_qs):
                st.markdown("---")
                st.markdown(
                    f"### {q['question_no']} — `{q['marks']} marks` — "
                    f"Topic: **{q['topic']}** — Difficulty: **{q['difficulty']}**"
                )
                if q.get("reference"):
                    refs = q["reference"]
                    ref_str = " / ".join(refs) if isinstance(refs, list) else str(refs)
                    st.caption(f"Similar to: {ref_str}")
                if q.get("code"):
                    st.code(q["code"], language="python")
                if q.get("images"):
                    imgs = q["images"]
                    if len(imgs) == 1:
                        st.image(imgs[0], caption="Turtle Drawing")
                    else:
                        img_cols = st.columns(len(imgs))
                        for ic, (col, img) in enumerate(zip(img_cols, imgs)):
                            col.image(img, caption=f"Option {chr(65 + ic)}")
                st.markdown(q["question_text"])

                ans_key = f"exam_ans_{idx}"
                user_ans = st.text_input(f"Answer for {q['question_no']}:", key=ans_key)

                col_check, col_show = st.columns(2)
                with col_check:
                    if st.button(f"Check {q['question_no']}", key=f"check_{idx}"):
                        if user_ans.strip().lower() == q["answer"].strip().lower():
                            st.success("Correct!")
                        else:
                            st.error(f"Incorrect. Correct answer: `{q['answer']}`")
                with col_show:
                    with st.expander(f"Solution for {q['question_no']}"):
                        st.markdown(q["explanation"])
                        if q.get("trace_table"):
                            headers = _dedup_headers(q["trace_table"][0])
                            rows = q["trace_table"][1:]
                            st.dataframe(
                                pd.DataFrame(rows, columns=headers),
                                width="stretch",
                            )

# ══════════════════════════════════════════
# TAB 7: Concept Guide (개념 정리)
# ══════════════════════════════════════════
with tab7:
    st.header("📖 시험 핵심 개념 정리")
    st.markdown("코딩을 처음 배우는 사람도 쉽게 이해할 수 있도록 정리했습니다. **실제 기출문제 출처**를 함께 표시합니다.")
    st.markdown("---")

    # ── Show predicted importance ──
    predictions = predict_next_exam(data, target_year=target_year)

    concept_sections = [
        ("Turtle Graphics", "🐢 Turtle Graphics (거북이 그래픽)", "danger"),
        ("Arithmetic", "🔢 Arithmetic (산술 연산)", "danger"),
        ("Conditionals", "🔀 Conditionals (조건문 if/elif/else)", "danger"),
        ("Loops", "🔄 Loops (반복문 for/while)", "danger"),
        ("Nested Loops", "🔄🔄 Nested Loops (중첩 반복문)", "danger"),
        ("Lists", "📋 Lists (리스트)", "danger"),
        ("String Slicing", "✂️ String Slicing (문자열 슬라이싱)", "warning"),
        ("String Operations", "📝 String Operations (문자열 연산)", "warning"),
        ("Functions", "⚙️ Functions (함수)", "warning"),
        ("Boolean Logic", "✅ Boolean Logic (불리언 논리)", "warning"),
        ("Random Module", "🎲 Random Module (랜덤 모듈)", "warning"),
        ("Modulo Operator", "➗ Modulo Operator (나머지 연산자 %)", "warning"),
        ("2D Lists", "📊 2D Lists (2차원 리스트)", "info"),
        ("While Loop", "🔁 While Loop (while 반복문)", "info"),
        ("Debugging", "🐛 Debugging (디버깅)", "info"),
    ]

    # Importance bar
    st.subheader("출제 확률 기반 중요도")
    imp_rows = []
    for topic_key, label, _ in concept_sections:
        if topic_key in predictions:
            p = predictions[topic_key]
            imp_rows.append({"개념": label.split("(")[0].strip().split(" ", 1)[1], "출제확률": p["probability"], "평균배점": p["avg_marks"]})
    if imp_rows:
        imp_df = pd.DataFrame(imp_rows).sort_values("출제확률", ascending=False)
        st.dataframe(imp_df, width="stretch", hide_index=True)
    st.markdown("---")

    # ══════════════════════════════════════════
    # 1. Turtle Graphics — 대폭 확장
    # ══════════════════════════════════════════
    with st.expander("🐢 Turtle Graphics (거북이 그래픽) — 매년 3~5문제, 최다빈출!", expanded=True):
        st.markdown("""
### 출제 이력 (7년간 33문제!)
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q2 | 5점 | 빈칸 (각도) |
| 2024 Demo | Q2, Q4, Q5 | 8, 4, 7점 | 모듈로+중첩루프, 숫자 추적, 색상리스트 |
| 2023 Midterm | Q4 | 6점 | 모듈로 2개 + circle + 색상 |
| 2022 Midterm | Q4, Q6, Q11 | 7, 8, 9점 | 리스트순환, 파이차트, 함수+원 세기 |
| 2021 Midterm | Q3, Q6, Q7, Q9, Q12, Q13 | 5~10점 | 경로추적, 이미지선택, 별세기 등 |
| 2021 Practice | Q4, Q5, Q6 | 15, 20, 20점 | 모듈로패턴, 색상리스트, 원 세기 |
| 2020 Midterm | A-Q2, A-Q4, A-Q6, A-Q7, B-Q1, B-Q3 | 각 10점 | 도형불가판별, 그라디언트, 글자추적 등 |
| 2019 Midterm | Q3, Q5, Q6, Q7, Q11 | 6~16점 | 사각형세기, 디버깅, 그라디언트, 숫자추적, 피아노 |
| 2018 Midterm | Q1, Q3, Q5, Q6, Q7 | 7~15점 | 사각형세기, 도형선택, 그라디언트, 숫자추적 |

> **실제 시험의 Turtle 문제는 단순 다각형 그리기가 아닙니다!** 모듈로 연산, 색상 리스트, circle(), fill, 함수 등이 결합된 복잡한 문제가 대부분입니다.

---

### 기본 명령어
```python
import turtle

turtle.forward(100)      # 앞으로 100칸 이동
turtle.backward(50)      # 뒤로 50칸 이동
turtle.right(90)         # 오른쪽으로 90도 회전
turtle.left(90)          # 왼쪽으로 90도 회전
turtle.up() / turtle.penup()     # 펜 들기 (이동해도 선 안 그림)
turtle.down() / turtle.pendown() # 펜 내리기
turtle.color("red")      # 색상 변경
turtle.dot(10)           # 점 찍기 (크기 10)
turtle.goto(x, y)        # 특정 좌표로 이동
turtle.circle(r)         # 반지름 r의 원 그리기
turtle.circle(r, 180)    # 반원 (180도만)
turtle.begin_fill()      # 색 채우기 시작
turtle.end_fill()        # 색 채우기 끝
turtle.bgcolor("black")  # 배경색 변경
turtle.write("text", font=("Arial", 16, "bold"))  # 글씨 쓰기
turtle.speed(0)          # 최대 속도
turtle.hideturtle()      # 거북이 숨기기
```

---

### 유형 1: 정다각형 + 각도 계산
> 출제: **2024 Midterm Q2** (5점), **2018 Q3** (7점)

```python
# 2024 Midterm Q2 — 정9각형 그리기, 최소 각도 정수 찾기
length = 80
angle = SEE_QUESTION     # ← 이것을 구해야 함
for _ in range(9):
    turtle.forward(length)
    turtle.right(angle)
# 정N각형의 외각 = 360 / N = 360 / 9 = 40
# 답: 40
```
> **공식: 외각 = 360 / 변의 수**

---

### 유형 2: 모듈로(%) + 중첩루프 — 가장 자주 출제!
> 출제: **2024 Demo Q2** (8점), **2023 Midterm Q4** (6점), **2021 Practice Q4** (15점)

```python
# 2024 Demo Q2 — 모듈로로 회전 정사각형 패턴 결정
x = input("Please enter a magic number:")
y = (int(x) + 2) % 6       # ← 핵심: 모듈로 연산
for i in range(y):          # y개의 정사각형을 그림
    for _ in range(4):      # 정사각형 1개 그리기
        turtle.forward(40)
        turtle.right(90)
    turtle.right(360 / y)   # 균등 회전
# 그림에 정사각형이 5개 → y=5 필요
# (int(x)+2) % 6 = 5 → x=3이 최솟값
```

```python
# 2023 Midterm Q4 (6점) — 모듈로가 2군데!
a = SEE_QUESTION
turtle.left(900 % a)           # ← 첫 번째 모듈로: 초기 회전각
if a % 45 == 0:                # ← 두 번째 모듈로: 조건 충족해야 그림
    for thing in colors:       # 8개 색상 리스트 순회
        turtle.color(thing)
        turtle.begin_fill()
        turtle.circle(radius)  # 양수 반지름: 반시계 원
        turtle.circle(-radius) # 음수 반지름: 시계 원 (8자 모양!)
        turtle.end_fill()
        radius = int(radius * 0.5)
# a는 45의 배수이면서 900을 나누어야 함 → 답: 450 (최대)
```
> **핵심**: `circle(r)`은 반시계방향, `circle(-r)`은 시계방향으로 그립니다!

---

### 유형 3: 색상 리스트 + begin_fill/end_fill
> 출제: **2024 Demo Q5** (7점), **2021 Practice Q5** (20점), **2022 Midterm Q4** (7점)

```python
# 2024 Demo Q5 — 색상 리스트 타입 판별
colors = SEE_QUESTION    # 8가지 후보 중 올바른 것 세기
count = 0
while count < 4:
    turtle.color(colors[count])
    turtle.begin_fill()
    while side < 4:
        turtle.forward((4 - count) * 50)  # 점점 작아지는 사각형
        turtle.left(90)
        side = side + 1
    turtle.write(colors[count], font=("Arial", 16, 'bold'))
    turtle.end_fill()
    count = count + 1
# 리스트 ["green","blue","red","yellow"] ← OK
# 튜플 ('green','blue','red','yellow') ← OK (인덱싱 가능!)
# 문자열 "green,blue,red,yellow" ← 안됨! (colors[0]='g')
```

```python
# 2022 Midterm Q4 (7점) — 리스트 순환 (cycling)
all_colors = ["black", "blue", "red", "brown"]
index = 0
while True:
    turtle.bgcolor(all_colors[index])
    time.sleep(1)
    index = SEE_QUESTION    # ← (index + 1) % 4
# 0→1→2→3→0→1→2→3... 무한 반복
```

---

### 유형 4: 그레이스케일 그라디언트 (3년 연속 출제!)
> 출제: **2018 Q6** (15점), **2019 Q6** (10점), **2020 A-Q4** (10점)

```python
# 2018 Midterm Q6 (15점) — 빈칸 3개 채우기
turtle.bgcolor( _______ )       # "black"
diameter = 400
for x in range(100):
    turtle.color( "grey" + str(x*10) )  # ← str() 변환 핵심!
    # "grey0", "grey10", "grey20", ... "grey990"
    turtle.dot(diameter)
    diameter = diameter - 4      # 400에서 4씩 줄임
```
> **핵심**: `"grey" + str(숫자)` 형태로 색상명을 만드는 문자열 연결

---

### 유형 5: 숫자(digit) 추적 — circle()의 양수/음수 반지름
> 출제: **2018 Q7** (7점), **2019 Q7** (6점), **2024 Demo Q4** (4점)

```python
# 2018/2019 Midterm Q7 — 함수로 숫자 그리기
def do_digit1():
    turtle.circle(100)         # 왼쪽 위 원 (반시계)
    turtle.circle(-100)        # 오른쪽 아래 원 (시계)
    # → 8자 모양 = 숫자 8!
    turtle.up()
    turtle.forward(150)
    turtle.down()

def do_digit2():
    turtle.circle(100, 180)    # 반원 (위쪽 반)
    turtle.left(180)
    turtle.circle(-100, 180)   # 반원 (중간 S커브)
    turtle.left(180)
    turtle.circle(-100, 180)
    turtle.right(180)
    turtle.circle(100, 180)    # 반원 (아래쪽)
    # → 숫자 3!

# 2018: do_digit1(), do_digit2(), do_digit2() → 833
# 2019: do_digit1(), do_digit2(), do_digit2(), do_digit2() → 8333
```
> **circle(r, angle)**: r>0이면 반시계, r<0이면 시계 방향으로 angle도만큼 호를 그림

```python
# 2024 Demo Q4 (4점) — 직선 명령어로 숫자 추적 (더 간단)
turtle.forward(100)
turtle.right(90)
turtle.up()         # ← 펜 들기! 이 구간은 선이 안 그려짐
turtle.forward(100)
turtle.down()       # ← 다시 그리기 시작
turtle.forward(100)
# ... 총 15줄, forward/right/up/down 추적하면 숫자 5
```

---

### 유형 6: 도형/별 세기 — 중첩 루프 추적
> 출제: **2018 Q1** (7점), **2019 Q3** (6점), **2021 Q9** (10점), **2021 Practice Q6** (20점)

```python
# 2021 Midterm Q9 (10점) — 3중 중첩 while, 금색 별 세기
length = 1
while length < 5:        # length: 1,2,3,4 → 4회
    repetition = 0
    while repetition <= 4:  # repetition: 0,1,2,3,4 → 5회
        # 별 1개 그리기
        count = 0
        while count < 5:    # 별의 5개 꼭짓점
            turtle.forward(length * 20)
            turtle.left(144)  # ← 별 각도! (180 - 36)
            count = count + 1
        repetition = repetition + 1
    length = length + 1
# 총 별 개수 = 4 × 5 = 20개
```

```python
# 2021 Practice Q6 (20점) — 교대 색상 원 세기
this_colour = "yellow"
y = 0
while y < 4:          # 4행
    x = 0
    while x < 5:      # 5열
        turtle.color(this_colour)
        turtle.dot(30)
        if this_colour == "yellow":
            this_colour = "blue"
        elif this_colour == "blue":
            this_colour = "yellow"
        x = x + 1
    y = y + 1
# 총 20개 점, 색상이 행을 넘어서도 계속 교대
# yellow로 시작, 줄바꿈해도 리셋 안 됨!
# 파란 원 = 10개
```

---

### 유형 7: 이미지 선택 / 불가능한 이미지 판별
> 출제: **2018 Q3, Q5** (각 7점), **2020 A-Q2** (10점), **2021 Q6, Q13** (8, 10점)

```python
# 2020 Midterm A-Q2 — 어떤 이미지를 만들 수 없는가?
m = int(input("Enter m:"))
n = int(input("Enter n:"))
for _ in range(m):
    for _ in range(n):
        turtle.forward(30)
        turtle.right(360 / n)  # 정n각형 그리기
    turtle.up()
    turtle.forward(50)         # ← 도형 사이 간격!
    turtle.right(360 / m)
    turtle.down()
# m개의 정n각형을 원형으로 배치
# forward(50)으로 간격이 있으므로 중심에서 붙은 패턴은 불가능
```

```python
# 2021 Midterm Q13 (10점) — 4개 프로그램 중 맞는 것 선택
# 그라디언트 배경 + "1021!" 텍스트 이미지
for number in range(-300, 300):
    grey_number = int((number + 301) / 6)
    turtle.color("grey" + str(grey_number))
    turtle.up()
    turtle.goto(number, -300)      # ← 세로선(vertical)?
    turtle.down()
    turtle.goto(number, 300)       # ← 가로선(horizontal)?
# 프로그램 A~D가 미세하게 다름 (수식, 선 방향)
# 이미지와 대조하여 정확한 프로그램 선택
```

---

### 유형 8: 함수 + turtle 결합 — 고난도
> 출제: **2022 Midterm Q11** (9점), **2019 Q11** (16점)

```python
# 2022 Midterm Q11 (9점) — 함수 3개 + 리스트 슬라이싱
def cloud():
    turtle.circle(random.randint(4, 70))  # 원 1개

def tree():
    turtle.circle(random.randint(30, 80)) # 원 1개

def flowers(total):
    for number in range(total):
        for _ in range(4):
            turtle.circle(r)              # 원 4개/꽃
            turtle.left(360 / 6)

steps = [39,43,25,30,32,30,29,24,46,28,35,24,41,20,31,18,17]
result = steps[-14:]    # 마지막 14개: [30,32,30,...]
# cloud() × result[0]=30  → 30개 원
# tree() × result[1]=32   → 32개 원
# flowers(result[2]=30)   → 30×4=120개 원
# 총: 30 + 32 + 120 = 182개
```

```python
# 2019 Midterm Q11 (16점, Very High!) — 피아노 건반
# Turtle 객체 생성, shapesize, 모듈로로 검은 건반 패턴
for count in range(13):
    ThisOne = count % 7                    # ← 옥타브 패턴
    if ThisOne==0 or ThisOne==1 \\
       or ThisOne==3 or ThisOne==4 \\
       or ThisOne==5:                      # ← 검은 건반 위치
        t = turtle.Turtle()
        t.shape("square")
        t.color("white", "black")
        t.shapesize(8 * 0.75, 3, 3)
# 빈칸 4개 채우기: range(14), 0.5, %7, 5
```

---

### 유형 9: 곡선/글자 그리기 — 미세 이동 추적
> 출제: **2020 A-Q6** (10점), **2021 Q3** (5점)

```python
# 2020 Midterm A-Q6 — 글자 S 그리기 (2700번 반복!)
turtle.left(90)
for d in range(2):
    for i in range(2700):
        turtle.forward(0.1)     # 아주 작은 이동
        if d:                   # d=1이면 (truthy)
            turtle.right(0.1)   #   → 오른쪽 곡선
        else:                   # d=0이면 (falsy)
            turtle.left(0.1)    #   → 왼쪽 곡선
# d=0: 270도 반시계 호, d=1: 270도 시계 호 → S자
# 핵심: if d: 에서 0은 False, 1은 True!
```

```python
# 2021 Midterm Q3 (5점) — 간단한 경로 추적
turtle.left(45)          # 45도 왼쪽 (대각선 위)
turtle.forward(100)      # 대각선으로 100
turtle.backward(50)      # 대각선 되돌아 50
turtle.right(270)        # = left(90)과 같음!
turtle.forward(50)       # → 글자 Y
```

---

### 유형 10: 무한루프 + random 도형
> 출제: **2020 A-Q7** (10점)

```python
# 2020 Midterm A-Q7 — while True에서 나타나는 도형
while True:
    x = random.randint(0, 500)
    y = random.randint(0, 500)
    while x + y > 500:        # ← 조건 제한!
        x = random.randint(0, 500)
        y = random.randint(0, 500)
    turtle.goto(x - 250, y - 250)
# x >= 0, y >= 0, x + y <= 500 → 직각삼각형 영역
# 답: triangle
```
""")

    # ══════════════════════════════════════════
    # 2. Arithmetic
    # ══════════════════════════════════════════
    with st.expander("🔢 Arithmetic (산술 연산) — 매년 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q1 | 4점 | Quadrillion 나누기 |
| 2024 Midterm | Q5 | 8점 | math.pi 넓이 계산 |
| 2023 Midterm | Q1 | 4점 | 339/108 소수점 나누기 |
| 2022 Midterm | Q5 | 8점 | 역추적 산술 (loop + 곱하기) |
| 2022 Midterm | Q10 | 9점 | 다항식 수식 계산 (x^4) |
| 2021 Midterm | Q1 | 5점 | 학번 제곱 |

### 연산자 종류
```python
5 + 3     # 8       더하기
10 - 4    # 6       빼기
3 * 7     # 21      곱하기
10 / 3    # 3.3333  나누기 (항상 소수점 나옴!)
10 // 3   # 3       몫 (정수 부분만)
10 % 3    # 1       나머지
2 ** 5    # 32      거듭제곱 (2의 5승)
```

### 연산 우선순위 (중요!)
```
1순위: **       거듭제곱
2순위: * / // %  곱하기, 나누기, 몫, 나머지
3순위: + -      더하기, 빼기
```
> **같은 순위는 왼쪽에서 오른쪽으로** 계산됩니다.

### 시험 패턴 1: 큰 수 나누기 (2024 Midterm Q1, 4점)
```python
# "Quadrillion을 4로 나누면?"
1000000000000000 / 4  # → 2.5e+14 (과학적 표기법!)
```
> Python은 큰 수를 `2.5e+14` 같이 표시합니다. `e+14`는 x10^14이라는 뜻!

### 시험 패턴 2: 역추적 산술 (2022 Midterm Q5, 8점)
```python
# special_number를 역으로 계산
stage1 = special_number * 2
stage2 = stage1
for _ in range(1300):
    stage2 = stage2 + 7011
# 출력이 51026840이면, special_number는?
# stage2 = special_number*2 + 7011*1300
# 51026840 = special_number*2 + 9114300
# special_number = (51026840 - 9114300) / 2 = 20956270
```

### 시험 패턴 3: 다항식 수식 (2022 Midterm Q10, 9점)
```python
x = 54
result = (18111/2)*x**4 - 90555*x**3 + (633885/2)*x**2 - 452773*x + 217331
# Python에 그대로 입력하면 됨. 답: 63640243007.0
```

### int() 변환 주의! (2024 Midterm Q5)
```python
int(3.7)    # → 3   (소수점 버림, 반올림 아님!)
int(3.999)  # → 3
int(-3.7)   # → -3  (0 방향으로 버림)
```
""")

    # ══════════════════════════════════════════
    # 3. Conditionals
    # ══════════════════════════════════════════
    with st.expander("🔀 Conditionals (조건문) — 매년 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q3 | 6점 | 중첩 if + 모듈로 (과일 가게) |
| 2022 Midterm | Q8 | 7점 | 조건문 디버깅 (패스코드) |
| 2021 Midterm | Q10 | 10점 | if/elif 로 숫자→문자 변환 |
| 2020 Midterm | B-Q2 | 10점 | 조건문 빈칸 채우기 |
| 2019 Midterm | Q1 | 6점 | if/elif/else 흐름 추적 |

### 기본 구조
```python
age = 20
if age >= 20:
    print("성인입니다")      # age가 20 이상이면 실행
elif age >= 13:
    print("청소년입니다")    # 위 조건이 거짓이고, 13 이상이면
else:
    print("어린이입니다")    # 위 조건 모두 거짓이면
```

### 비교 연산자
```python
==    # 같다 (= 하나는 대입, == 두 개는 비교!)
!=    # 같지 않다
>  <  >=  <=   # 크기 비교
```

### 실전: 2024 Midterm Q3 (6점) — 중첩 조건문 + 모듈로
```python
STUDENTID = 35000
if STUDENTID > 25000:                    # True → 들어감
    if STUDENTID > 75000:                # False → 건너뜀
        print("cherry")
    elif STUDENTID % 2 == 0:             # 35000%2=0 → True
        if STUDENTID % 4 == 0:           # 35000%4=0 → True
            if STUDENTID % 3 == 0:       # 35000%3=2 → False
                print("banana")
            else:
                print("grape")           # ← 이것이 출력!
        else:
            print("pear")
    else:
        print("orange")
else:
    print("mango")
```
> **추적 방법**: 위에서부터 하나씩 조건을 확인하고, True인 블록으로 들어갑니다.
> 한 번 블록에 들어가면 같은 레벨의 elif/else는 건너뜁니다!
""")

    # ══════════════════════════════════════════
    # 4. Loops (for + range)
    # ══════════════════════════════════════════
    with st.expander("🔄 for 반복문 & range() — 매년 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2022 Midterm | Q2 | 6점 | range() 개수 세기 |
| 2022 Final | Q2 | 5점 | range() 역순 |
| 2024 Midterm | Q6 | 8점 | for 루프 + count() |

### for 반복문
```python
for i in range(5):        # 0, 1, 2, 3, 4 (5번)
    print(i)
for i in range(2, 5):     # 2, 3, 4
    print(i)
for i in range(0, 10, 2): # 0, 2, 4, 6, 8
    print(i)
for i in range(10, 0, -2):# 10, 8, 6, 4, 2
    print(i)
```

### range() 핵심 규칙
```python
range(stop)              # 0부터 stop-1까지
range(start, stop)       # start부터 stop-1까지
range(start, stop, step) # start부터 stop-1까지, step 간격으로
```
> **stop 값은 포함되지 않습니다!** range(5)는 0,1,2,3,4

### 실전: 2022 Midterm Q2 (6점) — range 개수 세기
```python
range(1197, -9700055, -101)
# 공식: 개수 = ceil((stop - start) / step)
# = ceil((-9700055 - 1197) / -101)
# = ceil(9701252 / 101) = 96052
```
> 음수 step일 때 개수 = (start - stop) / |step| 올림
""")

    # ══════════════════════════════════════════
    # 5. Nested Loops
    # ══════════════════════════════════════════
    with st.expander("🔄🔄 Nested Loops (중첩 반복문) — 고난도, 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2023 Midterm | Q8 | 9점 | 4중 중첩 while, "x" 1350번 |
| 2022 Midterm | Q3 | 7점 | 중첩 for, 격자에서 O 찾기 |
| 2022 Midterm | Q12 | 9점 | 대포알 합 (수학+루프) |
| 2021 Midterm | Q9 | 10점 | 3중 while, 별 세기 |
| 2021 Practice | Q6 | 20점 | 중첩 while, 원 세기 |
| 2019 Midterm | Q2 | 6점 | 3중 루프 "hello" 세기 |
| 2020 Midterm | B-Q5 | 10점 | break/continue 추적 |

### 실행 원리
```python
for i in range(3):       # 바깥 루프: 0, 1, 2
    for j in range(2):   # 안쪽 루프: 0, 1
        print("hello")
# 총 횟수 = 바깥(3) × 안쪽(2) = 6번
```

### 실전: 2019 Midterm Q2 (6점) — "hello" 세기
```python
a = 3
while a != 1:                    # a: 3→2 (2회)
    for b in range(3):           # b: 0,1,2 (3회)
        for c in range(2, 4):    # c: 2,3 (2회)
            print("hello")
    a = a - 1
# 총: 2 × 3 × 2 = 12번
```

### 실전: 2023 Midterm Q8 (9점) — 4중 중첩, "x" 1350번
```python
count = 0
a = 1
while a <= SEE_QUESTION:   # ← 이것을 구해야 함
    b = 1
    while b < 4:           # b: 1,2,3 → 3회
        c = 0
        while c != 5:      # c: 0,1,2,3,4 → 5회
            d = 10
            while d > 0:   # d: 10→1 → 10회
                e = 3
                while e < 4: # e: 3 → 1회
                    print("x")
                    e = e + 1
                d = d - 1
            c = c + 1
        b = b + 1
    a = a + 1
# 한 바퀴: 3 × 5 × 10 × 1 = 150번
# 1350 / 150 = 9 → a는 1부터 9까지 → 답: 9
```

### 추적 테이블 (시험 필수 기술!)
| 단계 | a | b | c | d | e | 출력 |
|------|---|---|---|---|---|------|
| 1 | 1 | 1 | 0 | 10 | 3 | x |
| 2 | 1 | 1 | 0 | 9 | 3 | x |
| ... | | | | | | |
> 종이에 표를 만들어서 한 줄씩 추적하세요!
""")

    # ══════════════════════════════════════════
    # 6. While Loop
    # ══════════════════════════════════════════
    with st.expander("🔁 While Loop (while 반복문) — 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2023 Midterm | Q5 | 7점 | while + 리스트 append (투표) |
| 2021 Midterm | Q7 | 8점 | 무한루프/종료 판별 |
| 2020 Midterm | A-Q1 | 10점 | while + 리스트 remove |
| 2020 Midterm | B-Q1 | 10점 | 중첩 while 위치 추적 (함정!) |
| 2020 Midterm | B-Q5 | 10점 | break/continue 점수 추적 |

### 기본 구조
```python
count = 0
while count < 5:     # 조건이 True인 동안 반복
    print(count)     # 0, 1, 2, 3, 4
    count = count + 1   # 빠뜨리면 무한루프!
```

### 실전: 2020 Midterm B-Q1 (10점) — 함정 문제!
```python
turtle.forward(1)      # x = 1
turtle.forward(1)      # x = 2
turtle.forward(1)      # x = 3
turtle.forward(1)      # x = 4
turtle.forward(1)      # x = 5
step = 6
while step != 11:      # step: 6→7→8→9→10 (5회)
    turtle.forward(5)  # +5
    turtle.forward(5)  # +5 → 매회 +10
    change = 1
    while change > 3:  # ← 1 > 3은 False! 실행 안 됨!
        turtle.forward(10)
        change = change + 10
    step = step + 1
# 답: 5 + (5 × 10) = 55
# 함정: 안쪽 while은 조건이 처음부터 False라 한 번도 안 돌아감!
```

### break vs continue (2020 Midterm B-Q5)
```python
for i in range(10):
    if i == 3:
        continue   # 3을 건너뛰고 다음으로
    if i == 7:
        break      # 7에서 루프 완전 탈출
    print(i)       # 출력: 0, 1, 2, 4, 5, 6
```
| 키워드 | 의미 |
|--------|------|
| `break` | 루프를 **완전히 빠져나감** |
| `continue` | 이번 회차만 **건너뛰고** 다음 회차로 |
""")

    # ══════════════════════════════════════════
    # 7. Lists
    # ══════════════════════════════════════════
    with st.expander("📋 Lists (리스트) — 매년 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q4 | 6점 | 인덱스로 값 변경 |
| 2024 Midterm | Q6 | 8점 | count() 메서드 |
| 2023 Midterm | Q5 | 7점 | append + while 루프 |
| 2022 Final | Q1 | 4점 | sum() 함수 |
| 2022 Midterm | Q11 | 9점 | 리스트 슬라이싱 [-14:] |
| 2021 Midterm | Q2 | 5점 | 인덱싱 + 모듈로 |
| 2021 Midterm | Q11 | 10점 | sum()/len() 평균 |
| 2021 Practice | Q1 | 15점 | .index() 메서드 |
| 2020 Midterm | A-Q1 | 10점 | while + remove |
| 2020 Midterm | B-Q6 | 10점 | count() 구현 |
| 2019 Midterm | Q4 | 8점 | reverse/insert |
| 2018 Midterm | Q4 | 10점 | sort/reverse/remove |

### 기본 사용법
```python
fruits = ["apple", "banana", "cherry", "date"]
fruits[0]     # "apple"     (첫 번째, 0부터 시작!)
fruits[-1]    # "date"      (마지막)
fruits[-2]    # "cherry"    (뒤에서 두 번째)
fruits[1] = "blueberry"     # 값 변경
len(fruits)   # 4
```

### 주요 메서드 (시험 단골!)
```python
nums = [3, 1, 4, 1, 5]
nums.append(9)      # 끝에 추가 → [3, 1, 4, 1, 5, 9]
nums.insert(2, 99)  # 2번 위치에 삽입 → [3, 1, 99, 4, 1, 5, 9]
nums.remove(1)      # 첫 번째 1만 제거 → [3, 99, 4, 1, 5, 9]
nums.pop()          # 마지막 꺼내기 → [3, 99, 4, 1, 5]
nums.sort()         # 정렬 → [1, 3, 4, 5, 99]
nums.reverse()      # 뒤집기 → [99, 5, 4, 3, 1]
nums.count(3)       # 3이 몇 개? → 1
nums.index(5)       # 5의 위치? → 1
```
> **주의**: `sort()`, `reverse()`는 원본을 변경하고 **None**을 반환합니다!
> ```python
> x = [3, 1, 2]
> y = x.sort()   # y는 None! x는 [1, 2, 3]
> ```

### 실전: 2018 Midterm Q4 (10점) — 메서드 연속 적용
```python
s = [10, 20, 30, 40, 50]
t = [60, 70, 80]
s.insert(2, t)          # s = [10, 20, [60,70,80], 30, 40, 50]
s.reverse()             # s = [50, 40, 30, [60,70,80], 20, 10]
s.append(t)             # s = [50, 40, 30, [60,70,80], 20, 10, [60,70,80]]
print(s[-1])            # [60, 70, 80]
print(t[-1])            # 80
```

### 리스트 슬라이싱 (2022 Midterm Q11)
```python
steps = [39,43,25,30,32,30,29,24,46,28,35,24,41,20,31,18,17]
steps[-14:]   # 뒤에서 14개 가져오기
steps[2:5]    # [25, 30, 32] (2번~4번)
```
""")

    # ══════════════════════════════════════════
    # 8. String Slicing
    # ══════════════════════════════════════════
    with st.expander("✂️ String Slicing (문자열 슬라이싱) — 고배점, 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2023 Midterm | Q6 | 8점 | 양수/음수 슬라이싱 + count() |
| 2022 Final | Q5 | 6점 | 날짜 형식 변환 |
| 2020 Midterm | B-Q4 | 10점 | "python is cool" 조합 |
| 2019 Midterm | Q8 | 15점 | 5개 부분 추출 |
| 2018 Midterm | Q8 | 16점 | "eat melon" 음수 슬라이싱 |

### 인덱스 이해하기
```
문자열:  P  y  t  h  o  n
양수:    0  1  2  3  4  5
음수:   -6 -5 -4 -3 -2 -1
```

### 슬라이싱 문법: `s[start:stop:step]`

### 실전: 2019 Midterm Q8 (15점)
```python
s = "I can't wait for the samsung fold phone"
#    0123456789...

part1 = s[29:33]           # "old "
part2 = s[2:5]             # "can"
part3 = s[18:20]           # "go"  (... 문맥에 따라)
part4 = s[-2:-5:-1]        # "noh" → 음수 step!
part5 = s[37:41]           # "hone"
```

### 음수 step (역방향) — 시험 핵심!
```python
s = "watermelon"
#    0123456789
#   -10 ...  -1

s[-3:-15:-1]
# 시작: -3 = 'l' (인덱스 7)
# 끝: -15 → 범위 밖이므로 처음까지
# step: -1 → 역방향
# 결과: "loremrtaw" (뒤집어서 읽기)
```

### 핵심 규칙
| step | 방향 | start와 stop |
|------|------|--------------|
| 양수 | → 왼→오 | start < stop |
| 음수 | ← 오→왼 | start > stop |

### 실전: 2023 Midterm Q6 (8점) — 슬라이싱 + count()
```python
x = "???????????????????"  # 18글자 (숨겨진 문자열)
result1 = x[2:13:9]        # 2번, 11번 → 2글자
result2 = x[-3:-15:SEE_QUESTION]  # ← step을 구해야 함
# result1 + " " + result2 = "so coy"
# x.count('c') == 1, x.count('o') == 1
```
> **시험 팁**: 종이에 인덱스 번호를 모두 적고, step 방향대로 하나씩 짚어가세요!
""")

    # ══════════════════════════════════════════
    # 9. Functions
    # ══════════════════════════════════════════
    with st.expander("⚙️ Functions (함수) — 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q7 | 6점 | 수식 함수 (고양이 나이) |
| 2022 Final | Q6 | 7점 | def/return 단계별 계산 |
| 2022 Midterm | Q11 | 9점 | 중첩 함수 호출 + 원 세기 |
| 2021 Midterm | Q8 | 8점 | 함수 추적 ("really" 세기) |
| 2019 Midterm | Q1 | 6점 | 지역변수/전역변수 |
| 2018 Midterm | Q2 | 7점 | 지역변수/전역변수 |

### 핵심 1: return vs print
```python
def add(a, b):
    return a + b    # 값을 돌려줌
def show(a, b):
    print(a + b)    # 출력만 함
x = add(3, 4)      # x = 7
y = show(3, 4)     # 7 출력됨, y = None!
```

### 핵심 2: 지역변수 vs 전역변수 (2018 Q2, 2019 Q1)
```python
# 2018 Midterm Q2 (7점) — girlfriends_quantity
girlfriends_quantity = 5

def check(girlfriends_quantity):  # ← 이건 지역변수!
    girlfriends_quantity += 10    # 지역변수만 변경
    if girlfriends_quantity > 10:
        girlfriends_quantity = 1
    return girlfriends_quantity

result = check(girlfriends_quantity)
print(girlfriends_quantity)  # 여전히 5! (전역은 안 바뀜)
```
> **가장 많이 틀리는 부분!** 함수 안의 변수와 밖의 변수는 **같은 이름이어도 별개**

### 핵심 3: 함수 호출 추적 (2021 Midterm Q8, 8점)
```python
def get_back_together():
    print("really")
    anniversary()

def anniversary():
    print("really")

def birthday():
    get_back_together()

def wife():
    birthday()
    birthday()

wife()
# birthday → get_back_together → "really" + anniversary → "really"
# × 2회 = "really" 4번
```

### 실전: 2024 Midterm Q7 (6점) — 수식 함수
```python
# 고양이 나이 → 사람 나이 변환
# 공식: human_age = 12.3 + (4.7 * cat_age)
def convert(m):
    return 12.3 + (4.7 * m)    # ← SEE_QUESTION

print(convert(10))   # 59.3
print(convert(15))   # 82.8
```
""")

    # ══════════════════════════════════════════
    # 10. Boolean Logic
    # ══════════════════════════════════════════
    with st.expander("✅ Boolean Logic (불리언 논리) — 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2023 Midterm | Q2 | 4점 | 부동소수점 정밀도 비교 |
| 2023 Midterm | Q3 | 6점 | not 연산자 |
| 2022 Midterm | Q7 | 8점 | and/or/not 복합 연산 |

### 논리 연산자
```python
True and True    # True    (둘 다 True일 때만)
True and False   # False
True or False    # True    (하나라도 True이면)
False or False   # False
not True         # False   (반대로)
not False        # True
```

### 연산 우선순위: `not` > `and` > `or`

### 실전: 2022 Midterm Q7 (8점) — 복합 불리언
```python
a = False
b = True
c = True
d = False
middle1 = not a and b       # True and True = True
middle2 = c or not d        # True or True = True
middle3 = middle1 and middle2  # True and True = True
# ... 여러 단계 거쳐 최종 출력 판별
```

### 실전: 2023 Midterm Q3 (6점) — not 연산자
```python
partner_happy = True
wang_sad = not partner_happy   # False
# = 대입, not 연산, 괄호 없이 작성해야 함
```
""")

    # ══════════════════════════════════════════
    # 11. Random Module
    # ══════════════════════════════════════════
    with st.expander("🎲 Random Module (랜덤) — 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Demo | Q3 | 7점 | 최대값 계산 (a*b-c) |
| 2023 Midterm | Q7 | 6점 | random.choice 디버깅 |
| 2021 Midterm | Q4 | 5점 | randint 확률 적합성 판별 |
| 2021 Practice | Q2 | 15점 | 최대값 계산 |
| 2020 Midterm | A-Q5 | 10점 | randint 적합성 디버깅 |
| 2018 Midterm | Q10 | 12점 | 출력 디버깅 |

### 주요 함수
```python
import random
random.randint(1, 10)        # 1~10 중 랜덤 정수 (10 포함!)
random.choice(["a", "b"])    # 리스트에서 랜덤 선택
```

### 실전: 2024 Demo Q3 (7점) — 최대값 계산
```python
a = random.randint(1, 10)   # 최대 10, 최소 1
b = random.randint(2, 5)    # 최대 5,  최소 2
c = random.randint(3, 6)    # 최대 6,  최소 3
result = a * b - c
# 최대값: 10 × 5 - 3 = 47
# 최소값: 1 × 2 - 6 = -4
```
> **최대값 = 곱셈은 최대끼리, 빼기는 최소를 빼기**

### 실전: 2021 Midterm Q4 (5점) — 확률 적합성 판별
```python
x = random.randint(1, 10)
if x <= 3:
    dest = "Seoul"      # 3/10 = 30%
elif x <= 7:
    dest = "Tokyo"      # 4/10 = 40%
else:
    dest = "London"     # 3/10 = 30%
# "이 코드가 주어진 확률표와 맞는지?" → YES 또는 NO
```
""")

    # ══════════════════════════════════════════
    # 12. Modulo
    # ══════════════════════════════════════════
    with st.expander("➗ Modulo Operator (나머지 %) — Turtle과 함께 자주 출제"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q3 | 6점 | 조건문 내 %2, %4, %3 |
| 2024 Demo | Q2 | 8점 | (int(x)+2)%6 Turtle 패턴 |
| 2023 Midterm | Q4 | 6점 | 900%a, a%45 Turtle |
| 2022 Midterm | Q4 | 7점 | (index+1)%4 리스트 순환 |
| 2021 Midterm | Q2 | 5점 | len(dwarfs)%6 |
| 2019 Midterm | Q11 | 16점 | count%7 피아노 건반 |

### 기본 사용법
```python
10 % 3    # 1   (10 ÷ 3 = 3 나머지 1)
15 % 5    # 0   (나머지 없음 = 배수!)
7 % 2     # 1   (홀수!)
8 % 2     # 0   (짝수!)
```

### 핵심 활용 1: 리스트 순환 (2022 Midterm Q4)
```python
colors = ["black", "blue", "red", "brown"]
index = 0
while True:
    turtle.bgcolor(colors[index])
    index = (index + 1) % 4   # 0→1→2→3→0→1→2→3→...
```

### 핵심 활용 2: Turtle 패턴 역추적 (2024 Demo Q2)
```python
y = (int(x) + 2) % 6
# 그림에 5개 정사각형 → y=5 필요
# (x+2) % 6 = 5 → x+2 = 5, 11, 17...
# 최소 x = 3
```

### 핵심 활용 3: 배수/짝홀수 판별 (2024 Midterm Q3)
```python
if x % 2 == 0:    print("짝수")
if x % 3 == 0:    print("3의 배수")
if x % 45 == 0:   print("45의 배수")
```
""")

    # ══════════════════════════════════════════
    # 13. 2D Lists
    # ══════════════════════════════════════════
    with st.expander("📊 2D Lists (2차원 리스트) — 고난도"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2022 Midterm | Q9 | 7점 | 2D 리스트 인덱싱 + 연산 |
| 2019 Midterm | Q9 | 12점 | n/s/e/w 네비게이션 |
| 2018 Midterm | Q9 | 12점 | n/s/e/w 탈출구 찾기 |

### 기본 사용법
```python
grid = [
    ["A", "B", "C"],     # grid[0]
    ["D", "E", "F"],     # grid[1]
    ["G", "H", "I"]      # grid[2]
]
grid[0][0]   # "A"
grid[1][2]   # "F"
grid[-1][-1] # "I"
```

### 실전: 2022 Midterm Q9 (7점) — 2D 연산
```python
friends = [["Alice",90,85,88,...], ["Bob",70,75,...], ...]
# friends[3][7]은 4번째 사람의 8번째 값
# friends[-8][4]는 뒤에서 8번째 사람의 5번째 값
output = friends[3][7] - friends[-8][4]  # → -17
```

### 실전: 2019 Midterm Q9 (12점) — HKUST 지도 네비게이션
```python
# n(북)/s(남)/e(동)/w(서) 방향으로 이동
# "n" → row -= 1   (위로)
# "s" → row += 1   (아래로)
# "e" → col += 1   (오른쪽)
# "w" → col -= 1   (왼쪽)
# 탈출구("exit")까지 가는 경로를 찾아야 함
```
""")

    # ══════════════════════════════════════════
    # 14. String Operations
    # ══════════════════════════════════════════
    with st.expander("📝 String Operations (문자열 연산)"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2022 Midterm | Q1 | 6점 | 주석 + print(end="") |
| 2022 Midterm | Q13 | 9점 | 문자열→변수 매핑 |
| 2021 Practice | Q3 | 15점 | 문자열 반복 + end="" |
| 2018~2020 | Turtle문제들 | 10~15점 | "grey"+str(x) 색상명 조합 |

### 기본 연산
```python
"Hello" + " " + "World"    # "Hello World"  (연결)
"Ha" * 3                   # "HaHaHa"  (반복)
len("Python")              # 6
```

### print(end="") — 2022 Midterm Q1 (6점)
```python
#print("cat")       ← 주석! 실행 안 됨
print("me", end="")
print("er", end="")
print("kat")
# 출력: "meerkat" (줄바꿈 없이 이어짐)
```

### 문자열 + str() 변환 — Turtle 그라디언트 필수
```python
# "grey" + str(50) → "grey50" (색상명)
for x in range(100):
    turtle.color("grey" + str(x))
```

### count() 메서드
```python
s = "hello world"
s.count("l")       # 3
s.count("o")       # 2
```
""")

    # ══════════════════════════════════════════
    # 15. Debugging
    # ══════════════════════════════════════════
    with st.expander("🐛 Debugging (디버깅) — 실수 찾기"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2023 Midterm | Q7 | 6점 | random.choice 버그 찾기 |
| 2022 Midterm | Q8 | 7점 | 패스코드 검증 버그 |
| 2021 Midterm | Q7 | 8점 | 프로그램 종료 가능 여부 |
| 2020 Midterm | A-Q5 | 10점 | randint 적합성 디버깅 |
| 2020 Midterm | B-Q3 | 10점 | 색상 리스트 누락 |
| 2019 Midterm | Q5 | 7점 | Turtle random walk 디버깅 |

### 자주 나오는 버그 유형

**1) = vs == 혼동**
```python
if password = "1234":     # SyntaxError!
if password == "1234":    # 올바른 비교
```

**2) 콜론(:) 빠짐 (2021 Midterm Q7)**
```python
while x < 200     # SyntaxError! 콜론 빠짐
while x < 200:    # 올바름
```

**3) 무한루프 (2021 Midterm Q7)**
```python
while True:
    if mynumber > 200:
        continue       # ← 이후 코드 실행 안 됨!
    mynumber += 20     # continue 때문에 여기 도달 불가
# mynumber가 200 넘으면 영원히 루프
```

**4) 리스트에 항목 누락 (2020 B-Q3)**
```python
# 무지개 + 검은 중심 필요한데
colours = ["red","orange","yellow","green","blue","violet"]
# "black"이 빠져서 중심이 안 그려짐!
# 수정: colours에 "black" 추가
```

### 시험 팁
> "몇 번째 줄이 잘못됐는가?" 형태로 출제됩니다.
> 코드를 한 줄씩 추적하며 **예상 결과 vs 실제 결과**를 비교하세요.
""")

    # ══════════════════════════════════════════
    # 16. Indentation
    # ══════════════════════════════════════════
    with st.expander("📐 Indentation (들여쓰기) — 2024 Midterm Q8 (7점)"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q8 | 7점 | 노래 가사 코드, 특정 줄 들여쓰기 단위 |

### 들여쓰기 규칙
```python
for i in range(3):          # 0단위
    print(i)                # 1단위 (for 안)
    if i > 0:               # 1단위 (for 안)
        print("positive")   # 2단위 (if 안)
        for j in range(2):  # 2단위 (if 안)
            print(j)        # 3단위 (for j 안)
    print("done")           # 1단위 (for i 안, if 밖)
```

### 판별법
1. `if`, `for`, `while`, `def` 뒤에 `:` → 다음 줄 **+1단위**
2. 블록 끝나면 → 이전 단위로 복귀
3. `elif`, `else` → 대응하는 `if`와 **같은 단위**
""")

    # ══════════════════════════════════════════
    # 17. Math Module
    # ══════════════════════════════════════════
    with st.expander("📏 Math Module — 2024 Midterm Q5 (8점)"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2024 Midterm | Q5 | 8점 | math.pi로 원 넓이 → 음영 넓이 |

### 실전: 2024 Midterm Q5 (8점) — 정사각형에 내접하는 원
```python
import math
length = 187917112
square_area = length ** 2                  # 정사각형 넓이
radius = length / 2                        # 반지름 = 변/2
circle_area = math.pi * (radius ** 2)      # 원 넓이
shaded = square_area - circle_area         # 음영 = 사각형 - 원
answer = int(shaded)                       # 소수점 버림!
```

### math 주요 함수
```python
math.pi          # 3.141592653589793
math.sqrt(16)    # 4.0
math.floor(3.7)  # 3 (내림)
math.ceil(3.2)   # 4 (올림)
```
""")

    # ══════════════════════════════════════════
    # 18. Dictionary
    # ══════════════════════════════════════════
    with st.expander("📚 Dictionary (딕셔너리) — 2019 Midterm Q10 (8점)"):
        st.markdown("""
### 출제 이력
| 시험 | 문제 번호 | 배점 | 유형 |
|------|-----------|------|------|
| 2022 Final | Q8 | 8점 | 딕셔너리 + 튜플 + Turtle 이벤트 |
| 2019 Midterm | Q10 | 8점 | .items() 순회 + 비율 계산 |

### 기본 사용법
```python
student = {"name": "Tom", "age": 20, "grade": "A"}
student["name"]      # "Tom"
student["age"]       # 20
```

### 실전: 2019 Midterm Q10 (8점) — .items() 순회
```python
Information = {"Mac": (20, 50), "PC": (30, 40), "Linux": (10, 60)}
TotalMacs = 0
TotalStudents = 0
for key, value in Information.items():
    TotalMacs = TotalMacs + value[0]    # ← 빈칸 1
    TotalStudents = TotalStudents + value[0] + value[1]
percentage = (TotalMacs / TotalStudents) * 100  # ← 빈칸 2
```
""")

    st.markdown("---")
    st.info("💡 **시험 꿀팁**: 코드를 읽을 때 항상 종이에 변수 값을 적어가면서 한 줄씩 추적하세요. 머리로만 하면 실수합니다!")

# ══════════════════════════════════════════
# TAB 6: Raw Data
# ══════════════════════════════════════════
with tab6:
    st.header("Raw Exam Data")

    # Filters
    col1, col2, col3 = st.columns(3)
    years = sorted(set(q["year"] for q in data))
    exams = sorted(set(q["exam"] for q in data))
    diffs = sorted(set(q["difficulty"] for q in data))

    sel_years = col1.multiselect("Filter by Year", years, default=years)
    sel_exams = col2.multiselect("Filter by Exam Type", exams, default=exams)
    sel_diffs = col3.multiselect("Filter by Difficulty", diffs, default=diffs)

    filtered = [
        q for q in data
        if q["year"] in sel_years
        and q["exam"] in sel_exams
        and q["difficulty"] in sel_diffs
    ]

    raw_df = pd.DataFrame(filtered)
    raw_df["topic"] = raw_df["topic"].apply(lambda x: ", ".join(x))
    st.dataframe(raw_df, width="stretch", height=600)

    st.metric("Total Questions", len(filtered))

# ── Footer ──
st.markdown("---")
st.markdown(
    "*Built for COMP1021 exam preparation. "
    f"Analyzing {len(data)} questions across {len(set(q['year'] for q in data))} years.*"
)
