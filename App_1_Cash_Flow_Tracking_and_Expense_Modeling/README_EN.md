# Interactive Balance Forecaster & Burn-Rate Simulator

An interactive Python tool for analyzing monetary balance dynamics, separating net budget burn from gross daily expenses, projecting capital depletion dates (Runway), and performing income-adjusted what-if expenditure simulations.

Built on **NumPy** and **Matplotlib**, the application features custom interactive UI widgets, dynamic calendar date formatting anchored to the current date, and a dark-mode color scheme optimized for extended visual analysis.

---

## Key Features

*   **Dual-Metric Burn & Expenditure Analysis:**
    *   **Net Burn Rate (OLS Trend):** Fits a linear regression model (y = kx + b) across all historical data points to measure the net rate at which overall capital shrinks (accounting for both expenses and periodic inflows).
    *   **Gross Expenditure & Mean Daily Income:** Isolates negative daily balance deltas to calculate pure spending velocity (`Gross Expenditure`) and derives the average daily replenishment rate (`Mean Daily Income`).
*   **Calendar-Anchored Timeline:** Automatically maps the final empirical entry to today's date (`datetime.now()`) and formats the horizontal axis and future projections in a clean `DD Mon` format (e.g., `10 Dec`).
*   **Annotated Zero-Crossing Projections:** Extrapolates the baseline trend to estimate the exact depletion date and highlights X-axis intersections with distinct, non-overlapping date badges.
*   **Income-Adjusted What-If Modeling:** A built-in control panel lets users input a target daily spending limit (`Target Daily Expense`) and immediately simulates the resulting trajectory from the current actual balance—automatically factoring in historical mean daily inflows (and alerting if the budget becomes sustainable when `expense <= income`).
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
| `LinearForecaster` | Core mathematical engine: computes OLS linear regression (`np.polyfit`), isolates gross daily expenditure and mean daily income, and calculates baseline and income-adjusted simulated depletion points. |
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
Create a `data.md` file in the root directory containing your **end-of-day account balances** arranged in chronological order and separated by semicolons (`;`). Each value represents the total remaining funds on that specific day (including days with inflows/replenishments), with the **final entry corresponding to today's date**. Multi-line formatting is supported:

```text
# Chronological end-of-day balances (last value = today)
150000; 148500; 147200; 175000; 173800; 171000; 169500; 168000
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

*Visualizing historical balance dynamics alongside baseline OLS projections (`Net Burn Rate`) and income-adjusted target expenditure simulations (`Gross Expenditure`).*

## About the Author

This project was developed within the **Brainsburg** educational ecosystem.

* **Author:** An instructor specializing in mathematics, Python programming, machine learning, and neural networks (with 17 years of experience in software development and adult education).


## License

This project is distributed under the **MIT** open-source license. Further details can be found in the [LICENSE](LICENSE) file.
