import streamlit as st
import time
import subprocess
import threading
import os

st.set_page_config(page_title="Traffic Signal Simulator", layout="wide")

LANES = ["North", "East", "South", "West"]
ROAD_CONDITIONS = ["Normal", "Construction", "Accident"]

input_file = "input.txt"
status_file = "status.txt"
backend_executable = "./traffic_backend"  # adjust if needed

# Start backend in separate thread
def start_backend():
    if os.path.exists(backend_executable):
        subprocess.Popen([backend_executable])
    else:
        st.error(f"{backend_executable} not found! Compile traffic_backend.c first.")

# Sidebar inputs
st.sidebar.title("🚦 Traffic Lane Inputs")

lane_inputs = {}
for lane in LANES:
    with st.sidebar.expander(f"{lane} Lane", expanded=True):
        density = st.slider(f"Traffic Density (%) [{lane}]", 0, 100, 50)
        ambulance = st.slider(f"Ambulance Probability [{lane}]", 0.0, 1.0, 0.2, 0.05)
        pedestrian = st.checkbox(f"Pedestrian Waiting [{lane}]", False)
        speed = st.slider(f"Vehicle Speed (km/h) [{lane}]", 0, 100, 30)
        road_condition = st.selectbox(f"Road Condition [{lane}]", ROAD_CONDITIONS)
        max_cycle = st.slider(f"Max Cycle Duration (sec) [{lane}]", 10, 120, 10)

        lane_inputs[lane] = {
            "density": density,
            "ambulance": ambulance,
            "pedestrian": 1 if pedestrian else 0,
            "speed": speed,
            "road_condition": ROAD_CONDITIONS.index(road_condition),
            "max_cycle": max_cycle
        }

# Button to update input file
if st.sidebar.button("Update Backend Input"):
    with open(input_file, "w") as f:
        for lane in LANES:
            l = lane_inputs[lane]
            f.write(f"{l['density']} {l['ambulance']} {l['pedestrian']} {l['speed']} {l['road_condition']} {l['max_cycle']}\n")
    st.sidebar.success("Input file updated!")

# Start backend only once
if "backend_started" not in st.session_state:
    threading.Thread(target=start_backend, daemon=True).start()
    st.session_state.backend_started = True

st.title("🛣️ Traffic Signal Simulator")

green_style = "background-color:green;color:white;font-size:32px;text-align:center;border-radius:8px;padding:20px"
yellow_style = "background-color:yellow;color:black;font-size:32px;text-align:center;border-radius:8px;padding:20px"
red_style = "background-color:red;color:white;font-size:32px;text-align:center;border-radius:8px;padding:20px"
ambulance_flash_style = "background-color:orange;color:white;font-size:32px;text-align:center;border-radius:8px;padding:20px;animation: flash 1s infinite;"

def read_status():
    if not os.path.exists(status_file):
        return {}
    status_data = {}
    anomaly_flags = {}
    ambulance_probs = {}
    priorities = {}
    current_green = "NONE"

    with open(status_file, "r") as f:
        lines = f.readlines()
    in_priorities = False
    in_anomaly = False
    lane_name = ""
    for line in lines:
        line = line.strip()
        if line.startswith("current_green:"):
            current_green = line.split(":")[1].strip()
        if line.startswith("priorities:"):
            in_priorities = True
            continue
        if line.startswith("anomalies:"):
            in_priorities = False
            in_anomaly = True
            continue
        if in_priorities:
            if line.startswith("- name:"):
                lane_name = line.split(":")[1].strip()
            if line.startswith("priority:"):
                priorities[lane_name] = float(line.split(":")[1].strip())
            if line.startswith("ambulance_prob:"):
                ambulance_probs[lane_name] = float(line.split(":")[1].strip())
        if in_anomaly and ":" in line:
            parts = line.split(":")
            anomaly_flags[parts[0].strip()] = int(parts[1].strip())
    status_data["green"] = current_green
    status_data["priorities"] = priorities
    status_data["ambulance_probs"] = ambulance_probs
    status_data["anomaly_flags"] = anomaly_flags
    return status_data

# Live display
while True:
    status = read_status()
    cols = st.columns(4)
    for i, lane in enumerate(LANES):
        style = red_style
        label = lane

        if status.get("green", "NONE") == lane:
            style = green_style
            label = f"{lane} ✅"
            if status["ambulance_probs"].get(lane, 0) >= 0.5:
                style = ambulance_flash_style

        if status.get("anomaly_flags", {}).get(lane, 0) == 1:
            style = "background-color:#ff4c4c;color:white;font-size:32px;text-align:center;padding:20px;border-radius:8px;"
            label = f"{lane} ⚠️"

        cols[i].markdown(f"<div style='{style}'>{label}</div>", unsafe_allow_html=True)
        prio = status.get("priorities", {}).get(lane, 0)
        cols[i].caption(f"Priority: {prio:.2f}")

    time.sleep(1)
