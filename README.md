FYPFMC Hipot System Control Panel (Desktop Simulator)

SIMULATION ONLY — NO REAL HIGH-VOLTAGE CONTROL
This project is for simulation and demonstration only. The real tester and ESP32 drivers are incomplete placeholders. Do not use this software to control real high-voltage equipment.

Running It on PC
For the desktop simulator, you need Python 3 with Tkinter available. No extra Python packages or real hardware are needed for simulation mode.

On Windows:
Install Python 3 from https://www.python.org/downloads/ and make sure the Tcl/Tk and IDLE option is selected in the installer. Install Git if you want to clone the repository (or download it as a ZIP from GitHub). Then run in PowerShell:

git clone https://github.com/FirstGit178/FYPFMC.git
cd FYPFMC
python .\Simulator\main.py

If python is not recognized, try py in its place.

On macOS or Linux:
Install Python 3 and Tkinter for your distribution if not already installed, then run from the repository root:

python3 Simulator/main.py

Controls
The desktop app opens with the Main Control and Emulator Settings tabs and starts in simulation mode with the simulated interlock (HVIL) already CLOSED, so you can run a test right away.

Action                                      On-Screen Button    Keyboard Key
Run standard sequence                       Run Standard        S
Emergency stop                              STOP                E
Reset the panel                             Reset               R
Close the simulated interlock               —                   C
Open the simulated interlock (triggers stop) —                  O

Simulating Pass and Fail Runs
In the Emulator Settings tab, you can change the simulated leakage readings (in µA) for the 1500 V and 500 V tests:
- Defaults: 250 µA (1500 V test) and 50 µA (500 V test)
- Test limits: 500 µA (1500 V test) and 100 µA (500 V test)

Set a leakage value above its limit and click Apply Simulation Settings to simulate a failure during Run Standard (Test 1 fails if over 500 µA; Test 2 fails if over 100 µA). Settings can only be changed when a test is not running.

Project Files
Simulator/
├── main.py             # Tkinter desktop application
├── controller.py       # Test sequencing, state, and safety stop behavior
├── hardware_sim.py     # Simulated tester and ESP32 adapters
└── hardware_real.py    # Incomplete real hardware adapter placeholders

Hardware Status
Simulator/main.py runs in simulation mode by default (use_sim = True). The classes in Simulator/hardware_real.py are incomplete placeholders and are not ready for hardware operation. Keep the application in simulation mode.