# Interactive Balance Forecaster & Burn-Rate Simulator

An interactive Python tool for analyzing monetary balance dynamics, projecting capital depletion dates (Runway), and performing what-if daily expenditure simulations.

Built on **NumPy** and **Matplotlib**, the application features custom interactive UI widgets, dynamic calendar date formatting anchored to the current date, and a dark-mode color scheme optimized for extended visual analysis.

---

## Key Features

*   **Ordinary Least Squares (OLS) Trend Analysis:** Automatically fits a linear regression model (y = kx + b) to historical data to determine the mean daily burn rate or net inflow.
*   **Calendar-Anchored Timeline:** Automatically maps the final empirical entry to today's date (`datetime.now()`) and formats the horizontal axis and future projections in a clean `DD Mon` format (e.g., `10 Dec`).
*   **Annotated Zero-Crossing Projections:** Extrapolates the baseline trend to estimate the exact depletion date and highlights X-axis intersections with distinct, non-overlapping date badges.
*   **Interactive What-If Modeling:** A built-in control panel allows users to input custom daily expenditure values and immediately overlay alternative depletion trajectories and date markers onto the baseline forecast.
*   **Enhanced Canvas Navigation:**
    *   Smooth cursor-anchored zooming via mouse wheel scrolling.
    *   Free-form canvas panning by clicking and dragging with the left mouse button.
*   **Custom `SelectableTextBox` Widget:** Extends `matplotlib.widgets.TextBox` to support full text selection via click-and-drag, double-clicking, and standard keyboard shortcuts (`Ctrl+A`, `Backspace`, `Delete`).

---

## Project Architecture

The codebase follows object-oriented design principles and separates data handling, mathematical modeling, and UI rendering into distinct components:

| Class | Responsibility |
| :--- | :--- |
| `FinancialData` | Parses input files, validates entries, and normalizes monetary values according to a configurable scaling factor (`scale`). |
| `LinearForecaster` | Core mathematical engine: computes linear regression via `np.polyfit` and calculates baseline and simulated zero-crossing points. |
| `SelectableTextBox` | Low-level wrapper around `TextBox` that computes character bounding boxes (`get_window_extent`) to render dynamic selection highlights. |
| `InteractiveBalanceChart` | Manages plot layers, calendar date formatting (`FuncFormatter`), zero-crossing annotations, interactive widgets, and canvas event listeners. |

---

## Installation & Usage

### Prerequisites
*   Python 3.10+
*   `numpy`
*   `matplotlib`

### 1. Install Dependencies
```bash
pip install numpy matplotlib
```

### 2. Prepare Input Data
Create a `data.md` file in the root directory containing your **end-of-day account balances** arranged in chronological order and separated by semicolons (`;`). Each value represents the total remaining funds on that specific day, with the **final entry corresponding to today's date**. Multi-line formatting is supported:

```text
# Chronological end-of-day balances (last value = today)
150000; 148500; 147200; 145000; 143800; 141000; 139500; 138000
```

### 3. Run the Application
```bash
python main.py
```

---

## Configuration

In the entry point (`if __name__ == '__main__':`), you can adjust the Y-axis display scaling factor:
```python
# scale=1000.0 displays values in thousands of units (1:1000 scale)
financial_data = FinancialData('data.md', scale=1000.0)
```

---

## Interface Preview

![Interactive Balance Forecaster UI](assets/preview.png)

*Visualizing historical balance trends alongside baseline and simulated depletion dates.*
