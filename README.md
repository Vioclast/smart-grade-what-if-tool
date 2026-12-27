# Smart Grade What-If Tool

An interactive app that helps students calculate the minimum score needed to reach a target grade, with real-time what-if simulation and grade trend tracking.

## Why this project

Students often ask: "What score do I need on the final exam to reach a B+?" Most people work this out by hand with a calculator. That is slow and easy to get wrong, especially when each assessment has a different weight.

This tool answers that question automatically. You enter your assessment components, and it shows the score you still need.

**Live demo:** https://smart-grade-tool.streamlit.app

## Features

- **Course management:** add, edit and delete courses
- **Assessment components:** add, edit and delete components with their weights and scores
- **CSV import:** load many components at once
- **Grade calculation:** weighted average of all graded components
- **Target grade range:** the minimum score needed for a safe pass and for an ideal grade
- **What-if slider:** drag a slider to see the projected final grade in real time
- **Grade history:** save final grades for each semester
- **Trend chart:** see how the average grade changes from semester to semester
- **Clear messages** when a target is already reached, impossible, or has no components left

## How to use

1. **Add a course.** Enter a course name and a semester, then click Add Course.
2. **Add assessment components.** Enter the name and weight (%) of each one. Tick "Already graded?" and enter the score if you already have it.
3. **Check your current grade.** The app shows your grade so far. The weights should add up to 100%.
4. **Set a target.** Choose a minimum and an ideal grade to see the score you need on the remaining components.
5. **Try the what-if slider.** Pick a possible score for the pending components and see the final grade.
6. **Save and track.** Save the final grade to your history and view the semester trend chart.

You can also import many components at once with a CSV file. See the CSV format section below.

## Tech stack

- Python 3.13
- Streamlit (user interface)
- SQLite (database)
- pandas (CSV import and charts)

## Project structure

The code is split into three layers.

```
smart-grade-what-if-tool/
├── app.py            # Presentation layer: Streamlit interface
├── calculator.py     # Business logic layer: grade calculations
├── database.py       # Data access layer: SQLite operations
├── requirements.txt  # Python dependencies
└── README.md
```

## How the calculation works

- Current grade = sum of (weight × score ÷ 100) for all graded components
- Required score = (target grade − current grade) ÷ remaining weight × 100

If the required score is above 100, the app tells you the target is no longer reachable.

## Run it locally

```
git clone https://github.com/Vioclast/smart-grade-what-if-tool.git
cd smart-grade-what-if-tool
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

On macOS or Linux, use `source venv/bin/activate` instead of `venv\Scripts\activate`.

Your data is stored in a local file called `grades.db`. This file is not uploaded to GitHub.

## CSV format

The CSV file needs the columns `component_name` and `weight_percent`. The column `score_obtained` is optional. Leave it empty for components that are not graded yet.

```
component_name,weight_percent,score_obtained
Quiz 1,10,85
Assignment,20,90
Midterm,20,
Final Exam,50,
```

## Development process

This project follows the SDLC Waterfall model. It started with a requirement document that defines nine MVP features (F1 to F9), then moved on to design and implementation.

## Planned improvements

These ideas are outside the current scope:

- GPA calculator and GPA what-if
- Simulation of several assessments at once
- Risk classifier for each course
- Study time recommendation
- Comparison with a class grade distribution
- Deadline reminders
- PDF report export
- Login and multi-user support