# Airport Tower Landing Management System

A Streamlit-based airport tower simulation that manages aircraft landing requests using a custom Max-Heap priority queue.

This project demonstrates how a priority queue can be applied to a real-world inspired decision-making scenario: determining which aircraft should land first based on emergency level and airborne duration.

---

## Streamlit App

Access the app:
https://airport-tower-landing-management.streamlit.app/

---

## Project Overview

The system simulates a single-runway airport control tower. Aircraft can be added to the landing queue randomly, manually, or through a planned scenario file. Each aircraft receives a priority score, and the aircraft with the highest priority is selected for landing.

The core logic is implemented from scratch using a Max-Heap data structure instead of relying on Python's built-in heap utilities.

---

## Features

- Add random aircraft to the landing queue
- Add aircraft manually by entering flight code, category, and airborne duration
- Upload and process a planned scenario file
- Manage landing order with a custom Max-Heap implementation
- Perform normal landing based on highest priority score
- Perform emergency landing with category-based priority rules
- Display queue statistics such as queued aircraft, landed aircraft, and total requests
- Visualize the runway and aircraft queue through a Streamlit interface
- Keep a tower message log for system, landing, emergency, and error events

---

## Aircraft Categories and Priority Rules

Each aircraft has a category and an airborne duration. The system calculates a priority score according to the following rules:

| Category | Meaning | Priority Score |
|---|---|---|
| `CRITICAL` | Critical fuel / urgent emergency | `100` |
| `MEDICAL` | Medical emergency | `80` |
| `SCHEDULED` | Normal scheduled flight | `airborne_minutes * 0.5` |

If two aircraft have the same priority score, the one that entered the queue earlier is prioritized using FIFO logic.

---

## Landing Logic

### Normal Landing

Normal landing uses the Max-Heap structure. The aircraft with the highest priority score is extracted from the heap and cleared for landing.

### Emergency Landing

Emergency landing follows a special protocol:

1. If there are `CRITICAL` aircraft, the earliest added `CRITICAL` aircraft lands first.
2. If there are no `CRITICAL` aircraft but there are `MEDICAL` aircraft, the earliest added `MEDICAL` aircraft lands first.
3. If there are only `SCHEDULED` aircraft, the aircraft with the highest priority score lands first.

---

## Technologies Used

- Python
- Streamlit
- Dataclasses
- Custom Max-Heap data structure
- File-based scenario loading

---

## Project Structure

```text
.
├── airport_core.py          # Core simulation logic, Aircraft model, Max-Heap, scenario loading
├── app.py                   # Streamlit user interface
├── planned_scenario.txt     # Example planned flight scenario
├── README.md                # Project documentation
└── requirements.txt         # Python dependencies
```

Optional file:

```text
flight_codes.txt             # Optional list of flight codes for random aircraft generation
```

If `flight_codes.txt` is not provided, the system uses fallback flight codes defined in the core logic.

---

## Scenario File Format

The planned scenario file should be a `.txt` file using the following format:

```text
FLIGHT_CODE,CATEGORY,AIRBORNE_MINUTES
```

Example:

```text
TK201,SCHEDULED,60
LH456,SCHEDULED,100
UA911,MEDICAL,45
PC102,CRITICAL,20
```

Comment lines can be added by starting the line with `#`.

---

## Installation

Clone the repository:

```bash
git clone https://github.com/your-username/airport-tower-landing-management.git
```

Navigate into the project folder:

```bash
cd airport-tower-landing-management
```

Install the required dependency:

```bash
pip install -r requirements.txt
```

---

## Running the Application

Start the Streamlit application with:

```bash
streamlit run app.py
```

After running the command, the application will open in your browser.

---

## Example `requirements.txt`

```text
streamlit
```

---

## Educational Purpose

This project was developed for a Data Structures and Algorithm Design course. Its main purpose is to demonstrate the practical usage of a Max-Heap based priority queue in a simulation environment.

The project focuses on:

- Priority queue design
- Heap insertion and extraction operations
- FIFO tie-breaking logic
- Scenario-based testing
- Simple interactive simulation with Streamlit

---

## Notes

The queue shown in the interface is based on the internal heap snapshot. Since a heap is not a fully sorted list, only the first element is guaranteed to be the highest-priority aircraft. The landing operation itself still correctly extracts the highest-priority aircraft from the Max-Heap.

---

## Author

Muhammed Eymen Arpacı
