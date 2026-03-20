### 🌐 3D Social Networking Simulator
An interactive 3D visualization tool built with Streamlit and NetworkX to explore social connection algorithms and hidden pathways.

### ✨ Features
3D Interactive Graph: Rotate, pan, and zoom to explore the social cluster.

Node Selection: Click any individual in the graph to view their specific profile.

Path Tracking: See the exact chain of connections (e.g., Alice -> Bob -> Charlie).

### 🚀 How to Run (VS Code Setup)
1. Open the Project
Launch VS Code and go to File > Open Folder. Select the project folder containing the script files.

2. Open the Terminal
Go to the top menu and select Terminal > New Terminal (or press Ctrl + Shift + `).

3. Setup the Virtual Environment
In the terminal window at the bottom, type the following and press Enter:
```bash
python -m venv .venv
```
4. Activate the Environment
Depending on your computer, type one of these and press Enter:

Windows: 
```bash
.venv\Scripts\activate
```

If running into issues on Powershell (Windows):
```bash
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```

Mac/Linux: 
```bash
source .venv/bin/activate
```

5. Install Dependencies
Type the following and press Enter to install the required libraries:
```bash
pip install -r requirements.txt
```
6. Select the Right Python Version (If needed)
Press Ctrl + Shift + P on your keyboard.

Search for Python: Select Interpreter.

Choose the option that includes ('venv': venv).

7. Launch the Application
To start the simulator, type the following command into the terminal and press Enter:
```bash
streamlit run main.py
```