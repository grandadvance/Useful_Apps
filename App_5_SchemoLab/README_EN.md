# SchemoLab — Educational Circuit Simulator (DC Analysis Prototype)

An interactive desktop application built with Python and PySide6 for designing and simulating Direct Current (DC) electrical circuits. Designed for physics and electrical engineering students, SchemoLab turns abstract circuit theory into hands-on virtual lab experiments.

---

## 🎯 Project Goal

To provide learners with an intuitive, risk-free sandbox for building circuits, taking measurements, and verifying Ohm's and Kirchhoff's laws without the fear of damaging real lab equipment.

---

## ✨ Key Features

* **Drag-and-Drop Schematic Editor:** Place components onto a snap-to-grid canvas and route wires effortlessly.
* **Component Library:**
  * **Resistor** (`0.01 Ω – 10 MΩ`).
  * **Potentiometer** with adjustable total resistance, wiper position (`0–100%`), and built-in voltage/current rating checks.
  * **DC Voltage Source** (`0.1 – 350 V`).
  * **Multimeter** supporting three modes: Voltmeter (up to `1000 V`), Ammeter (up to `100 A`), and Ohmmeter.
  * **Ground** (`0 V` reference node).
  * *(AC components — Capacitor, Inductor, and AC Source — are visible in the palette as placeholders for future expansion).*
* **Modified Nodal Analysis (MNA) Engine:**
  * Computes node voltages, branch currents, and equivalent resistance.
  * Detects common circuit faults: short circuits, missing ground references, open circuits, and component overloads.
* **Productivity & Workflow:**
  * Smooth mouse-wheel zooming and canvas panning (Right-click or Middle-click drag).
  * `90°` component rotation (`Ctrl+R`) and quick copy-pasting (`Ctrl+C` / `Ctrl+V` or click-to-place).
  * Multi-step Undo history (`Ctrl+Z`, up to 50 actions).
  * Save and load schematics in `.json` format.

---

## 🛠 Tech Stack

* **Language:** Python 3.9+
* **GUI Framework:** PySide6 (Qt for Python)
* **Solver Core:** Pure-Python linear system solver (Gaussian elimination with partial pivoting) — zero heavy scientific dependencies required.

---

## 📂 Project Structure

```text
SchemoLab/
├── main.py             # Application entry point
├── main_window.py      # Main UI, component palette, canvas view, file I/O, and Undo stack
├── graphics_items.py   # Custom QGraphicsItems for components, pins, wires, and grid
├── dialogs.py          # Property configuration dialogs and alert popups
├── models.py           # Component data models and electrical parameters
├── solver.py           # DC Modified Nodal Analysis (MNA) solver
├── README_RU.md        # Russian documentation
├── README_EN.md        # English documentation
└── LICENSE             # MIT License text
```

---

## 🚀 Getting Started

1. **Clone the repository:**
   ```bash
   git clone git@github.com:grandadvance/Useful_Apps.git
   cd Useful_Apps/SchemoLab
   ```

2. **Install PySide6:**
   ```bash
   pip install PySide6
   ```

3. **Run the application:**
   ```bash
   python main.py
   ```

---

## ⌨️ Controls & Shortcuts

| Action | Shortcut / Gesture |
| :--- | :--- |
| **Place component** | Drag from the left palette onto the grid |
| **Draw wire** | Left-click a pin → hover over or click the target pin |
| **Edit value / mode** | Double-click a component |
| **Rotate 90°** | Select component + `Ctrl + R` |
| **Copy & Paste** | Select component + `Ctrl + C`, then Left-click canvas (or `Ctrl + V`) |
| **Undo** | `Ctrl + Z` |
| **Delete item** | Select + `Delete` or `Backspace` |
| **Cancel wiring / paste** | `Esc` or `Right-click` |
| **Zoom / Pan canvas** | `Mouse Wheel` / Hold `Right-click` or `Middle-click` |
| **Save circuit** | `Ctrl + S` |

---

## 📄 License

This project is licensed under the **MIT License** — you are free to use, copy, modify, and distribute the software with proper attribution. See the [LICENSE](LICENSE) file for full details.

---

## 👨‍💻 Author & Contact

* **Developer:** Ildar Mustafin
* **Email:** main@brainsburg.university

