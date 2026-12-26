# app.py
# Main Streamlit interface for the Smart Grade What-If Tool.

import streamlit as st
import pandas as pd
import altair as alt
import database as db
import calculator as calc

st.set_page_config(page_title="Smart Grade What-If Tool", layout="centered")

def is_demo_mode():
    """The public demo sets DEMO_MODE = "true" in the Streamlit secrets."""
    try:
        return str(st.secrets.get("DEMO_MODE", "false")).lower() == "true"
    except Exception:
        return False


DEMO_MODE = is_demo_mode()

if DEMO_MODE:
    # Each visitor gets a private temporary database with sample data.
    if "demo_db_path" not in st.session_state:
        st.session_state["demo_db_path"] = db.create_demo_database()
    db.use_database(st.session_state["demo_db_path"])
else:
    db.use_database(db.DEFAULT_DB_NAME)

db.create_tables()

st.title("Smart Grade What-If Tool")

if DEMO_MODE:
    st.caption(
        "Demo mode: your data is private to this browser session. "
        "It resets when you refresh the page."
    )

# ---------- Section 1: Course management ----------
st.header("1. Your Courses")

with st.form("add_course_form", clear_on_submit=True):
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
    current_course = next(c for c in courses if c[0] == selected_course_id)

    with st.expander("Edit or delete this course"):
        edit_course_name = st.text_input(
            "Course name", value=current_course[1],
            key=f"edit_course_name_{selected_course_id}"
        )
        edit_semester = st.text_input(
            "Semester", value=current_course[2] or "",
            key=f"edit_course_semester_{selected_course_id}"
        )

        if st.button("Update Course"):
            db.update_course(selected_course_id, edit_course_name, edit_semester)
            st.success("Course updated.")
            st.rerun()

        st.divider()
        confirm_delete = st.checkbox(
            "Yes, delete this course and all of its components",
            key=f"confirm_delete_course_{selected_course_id}"
        )
        if st.button("Delete Course", disabled=not confirm_delete):
            db.delete_course(selected_course_id)
            st.success("Course deleted.")
            st.rerun()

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
                    row_score = row["score_obtained"] if "score_obtained" in csv_data.columns else None
                    row_is_completed = bool(pd.notna(row_score))
                    db.add_component(
                        selected_course_id,
                        str(row["component_name"]),
                        float(row["weight_percent"]),
                        float(row_score) if row_is_completed else None,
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
        components_table = pd.DataFrame([
            {
                "Component": c["component_name"],
                "Weight (%)": c["weight_percent"],
                "Score": str(c["score_obtained"]) if c["is_completed"] else "-",
                "Status": "Done" if c["is_completed"] else "Pending",
            }
            for c in components
        ])
        st.dataframe(components_table, hide_index=True)

        delete_options = {
            f"{c['component_name']} (#{c['component_id']})": c["component_id"] for c in components
        }
        delete_label = st.selectbox(
            "Delete a component",
            list(delete_options.keys()),
            key=f"delete_comp_select_{selected_course_id}"
        )
        if st.button("Delete Component"):
            db.delete_component(delete_options[delete_label])
            st.rerun()

        with st.expander("Edit a component"):
            comp_options = {
                f"{c['component_name']} (#{c['component_id']})": c for c in components
            }
            edit_comp_label = st.selectbox(
                "Select a component to edit",
                list(comp_options.keys()),
                key=f"edit_comp_select_{selected_course_id}"
            )
            edit_comp = comp_options[edit_comp_label]
            cid = edit_comp["component_id"]

            new_comp_name = st.text_input(
                "Component name", value=edit_comp["component_name"], key=f"edit_comp_name_{cid}"
            )
            new_weight = st.number_input(
                "Weight (%)", min_value=0.0, max_value=100.0, step=1.0,
                value=float(edit_comp["weight_percent"]), key=f"edit_comp_weight_{cid}"
            )
            new_is_done = st.checkbox(
                "Already graded?", value=edit_comp["is_completed"], key=f"edit_comp_done_{cid}"
            )

            new_score = None
            if new_is_done:
                default_score = edit_comp["score_obtained"] if edit_comp["score_obtained"] is not None else 0.0
                new_score = st.number_input(
                    "Score obtained", min_value=0.0, max_value=100.0, step=1.0,
                    value=float(default_score), key=f"edit_comp_score_{cid}"
                )

            if st.button("Update Component"):
                db.update_component(cid, new_comp_name, new_weight, new_score, new_is_done)
                st.success("Component updated.")
                st.rerun()

        current_grade = calc.calculate_final_grade(components)
        st.metric("Current grade so far", current_grade)

        # Save the finished course to history (FR-08)
        total_weight = sum(c["weight_percent"] for c in components)
        all_graded = all(c["is_completed"] for c in components)
        can_save = all_graded and abs(total_weight - 100) < 0.01

        if not can_save:
            st.caption("To save this course to history, grade every component and make the weights total 100%.")
        if st.button("Save final grade to history", disabled=not can_save):
            db.add_history(current_course[1], current_course[2] or "Unknown", current_grade)
            st.success("Saved to history. See section 5 below.")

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

# ---------- Section 5: Grade history and trends (FR-08, FR-09) ----------
st.header("5. Grade History and Trends")

with st.form("add_history_form", clear_on_submit=True):
    hist_course = st.text_input("Past course name")
    hist_semester = st.text_input("Semester (e.g. Semester 1)")
    hist_grade = st.number_input("Final grade", min_value=0.0, max_value=100.0, step=1.0)
    hist_submitted = st.form_submit_button("Add to History")
    if hist_submitted:
        if hist_course and hist_semester:
            db.add_history(hist_course, hist_semester, hist_grade)
            st.success(f"Saved {hist_course} ({hist_semester}).")
        else:
            st.warning("Please fill in the course name and semester.")

history_rows = db.get_history()

if not history_rows:
    st.info("No history yet. Add a past result above, or save a finished course.")
else:
    history = [
        {"history_id": r[0], "course_name": r[1], "semester": r[2], "final_grade": r[3]}
        for r in history_rows
    ]

    st.write("**Saved results:**")
    history_table = pd.DataFrame([
        {
            "Course": h["course_name"],
            "Semester": h["semester"],
            "Final grade": h["final_grade"],
        }
        for h in history
    ])
    st.dataframe(history_table, hide_index=True)

    history_delete_options = {
        f"{h['course_name']} ({h['semester']}) #{h['history_id']}": h["history_id"] for h in history
    }
    history_delete_label = st.selectbox(
        "Delete a saved result",
        list(history_delete_options.keys()),
        key="delete_history_select"
    )
    if st.button("Delete Result"):
        db.delete_history(history_delete_options[history_delete_label])
        st.rerun()

    averages = calc.semester_averages(history)

    if len(averages) < 2:
        st.info("Add results from at least 2 different semesters to see a trend chart.")
    else:
        chart_data = pd.DataFrame({
            "Semester": [a["semester_number"] for a in averages],
            "Average grade": [a["average_grade"] for a in averages],
        })
        y_min = max(0, int(chart_data["Average grade"].min() // 10) * 10 - 10)
        trend_chart = (
            alt.Chart(chart_data)
            .mark_line(point=True)
            .encode(
                x=alt.X("Semester:O", title="Semester"),
                y=alt.Y(
                    "Average grade:Q",
                    title="Average grade",
                    scale=alt.Scale(domain=[y_min, 100])
                ),
                tooltip=["Semester", "Average grade"],
            )
        )
        st.altair_chart(trend_chart, width="stretch")

        latest = averages[-1]
        previous = averages[-2]
        difference = round(latest["average_grade"] - previous["average_grade"], 2)
        st.metric(
            f"Average grade in {latest['semester']}",
            latest["average_grade"],
            delta=difference
        )