# app.py
# Main Streamlit interface for the Smart Grade What-If Tool.

import streamlit as st
import pandas as pd
import database as db
import calculator as calc

st.set_page_config(page_title="Smart Grade What-If Tool", layout="centered")

db.create_tables()

st.title("Smart Grade What-If Tool")

# ---------- Section 1: Course management ----------
st.header("1. Your Courses")

with st.form("add_course_form"):
    course_name = st.text_input("Course name")
    semester = st.text_input("Semester (e.g. Semester 3)")
    submitted = st.form_submit_button("Add Course")
    if submitted and course_name:
        db.add_course(course_name, semester)
        st.success(f"Course '{course_name}' added.")
        st.rerun()

courses = db.get_courses()

if not courses:
    st.info("No courses yet. Add one above to get started.")
else:
    course_options = {f"{c[1]} ({c[2]})": c[0] for c in courses}
    selected_label = st.selectbox("Select a course", list(course_options.keys()))
    selected_course_id = course_options[selected_label]

    # ---------- Section 2: Components ----------
    st.header("2. Assessment Components")

    comp_name = st.text_input("Component name (e.g. Quiz, Midterm, Final)")
    weight = st.number_input("Weight (%)", min_value=0.0, max_value=100.0, step=1.0)
    is_done = st.checkbox("Already graded?")

    score = None
    if is_done:
        score = st.number_input("Score obtained", min_value=0.0, max_value=100.0, step=1.0)

    if st.button("Add Component"):
        if comp_name:
            db.add_component(selected_course_id, comp_name, weight, score, is_done)
            st.success(f"Component '{comp_name}' added.")
            st.rerun()
        else:
            st.warning("Please enter a component name first.")

    # ---------- CSV import (FR-03) ----------
    st.subheader("Or import components from CSV")
    uploaded_file = st.file_uploader("Upload CSV file", type="csv")

    if uploaded_file is not None:
        csv_data = pd.read_csv(uploaded_file)
        required_columns = {"component_name", "weight_percent"}

        if not required_columns.issubset(csv_data.columns):
            st.error("CSV must contain at least 'component_name' and 'weight_percent' columns.")
        else:
            st.write("Preview:")
            st.dataframe(csv_data)

            if st.button("Confirm Import"):
                for _, row in csv_data.iterrows():
                    name = row["component_name"]
                    row_weight = row["weight_percent"]
                    row_score = row["score_obtained"] if "score_obtained" in csv_data.columns else None
                    row_is_completed = pd.notna(row_score)
                    db.add_component(
                        selected_course_id,
                        name,
                        row_weight,
                        row_score if row_is_completed else None,
                        row_is_completed
                    )
                st.success(f"Imported {len(csv_data)} components.")
                st.rerun()

    components_raw = db.get_components(selected_course_id)

    if not components_raw:
        st.info("No components yet for this course.")
    else:
        components = []
        for row in components_raw:
            components.append({
                "component_id": row[0],
                "component_name": row[2],
                "weight_percent": row[3],
                "score_obtained": row[4],
                "is_completed": bool(row[5])
            })

        st.write("**Current components:**")
        header_cols = st.columns([3, 2, 2, 2, 1])
        header_cols[0].write("Component")
        header_cols[1].write("Weight (%)")
        header_cols[2].write("Score")
        header_cols[3].write("Status")

        for c in components:
            row_cols = st.columns([3, 2, 2, 2, 1])
            row_cols[0].write(c["component_name"])
            row_cols[1].write(c["weight_percent"])
            row_cols[2].write(c["score_obtained"] if c["is_completed"] else "-")
            row_cols[3].write("Done" if c["is_completed"] else "Pending")
            if row_cols[4].button("🗑️", key=f"delete_{c['component_id']}", help="Delete this component"):
                db.delete_component(c["component_id"])
                st.rerun()

        current_grade = calc.calculate_final_grade(components)
        st.metric("Current grade so far", current_grade)

        # ---------- Section 3: Target grade range (FR-07) ----------
        st.header("3. Target Grade Range")

        col1, col2 = st.columns(2)
        with col1:
            min_target = st.number_input(
                "Minimum grade you need (e.g. to pass)",
                min_value=0.0, max_value=100.0, step=1.0, value=50.0
            )
        with col2:
            ideal_target = st.number_input(
                "Ideal grade you want",
                min_value=0.0, max_value=100.0, step=1.0, value=85.0
            )

        def show_target_result(label, target, result):
            if result["status"] == "already_achieved":
                st.success(f"{label}: already reached! Current grade: {result['current_grade']}")
            elif result["status"] == "no_components_left":
                st.error(f"{label}: no components left. Current grade: {result['current_grade']} (not reached).")
            elif result["status"] == "unrealistic":
                st.error(f"{label}: not achievable — would need {result['required_score']}%.")
            else:
                st.info(f"{label}: need an average of **{result['required_score']}%** on remaining components.")

        min_result = calc.calculate_required_score(components, min_target)
        ideal_result = calc.calculate_required_score(components, ideal_target)

        show_target_result(f"To reach {min_target} (minimum)", min_target, min_result)
        show_target_result(f"To reach {ideal_target} (ideal)", ideal_target, ideal_result)

        # ---------- Section 4: What-if slider ----------
        st.header("4. What-If Slider")

        pending_components = [c for c in components if not c["is_completed"]]

        if not pending_components:
            st.info("All components are already graded — nothing left to simulate.")
        else:
            pending_options = {c["component_name"]: c for c in pending_components}
            selected_name = st.selectbox("Simulate a score for:", list(pending_options.keys()))
            selected_component = pending_options[selected_name]

            simulated_score = st.slider(
                f"If you score this much on {selected_name}:",
                min_value=0, max_value=100, value=70
            )

            simulated_components = []
            for c in components:
                if c["component_id"] == selected_component["component_id"]:
                    simulated_components.append({
                        **c,
                        "score_obtained": simulated_score,
                        "is_completed": True
                    })
                else:
                    simulated_components.append(c)

            simulated_grade = calc.calculate_final_grade(simulated_components)
            st.metric(f"Projected grade if {selected_name} = {simulated_score}", simulated_grade)