FYPFMC Hipot System Browser Emulator (Early Prototype)

SIMULATION ONLY — NO REAL HIGH-VOLTAGE CONTROL
This is an early browser-based UI prototype for simulation and demonstration only. It does not connect to or control real high-voltage equipment, a hipot tester, or an ESP32.

Running It on PC
You need Python 3 and Streamlit. No real hardware is required.

On Windows:
Install Python 3 from https://www.python.org/downloads/ and install Git (or download the repository as a ZIP from GitHub). Then open PowerShell and run:

git clone https://github.com/FirstGit178/FYPFMC.git
cd FYPFMC
python -m pip install streamlit
python -m streamlit run .\basic_emulator.py

If python is not recognized, try py in its place.

On macOS or Linux:
Install Python 3 if not already installed, then run from the repository root:

python3 -m pip install streamlit
python3 -m streamlit run .\basic_emulator.py

Streamlit prints a local URL that opens in your web browser.

Using the Emulator
The browser page shows a status headline, simulated voltage and current readouts, a two-profile operations list (1500 V and 500 V), and operator buttons:
- Run Standard Sequence: Steps through simulated 1500 V and 500 V test profiles.
- Demo Fault Handling: Runs a short ramp and pauses at 750 V / 0.95 mA in the current script.
- EMERGENCY STOP: Sets the status to ERROR and resets displayed voltage and current to 0.

Project Context
basic_emulator.py is a standalone Streamlit script from an earlier stage of the project. It does not share code with the layered desktop simulator in Simulator/ (controller.py, hardware_sim.py, hardware_real.py, main.py). The desktop simulator is the primary demo for the project.