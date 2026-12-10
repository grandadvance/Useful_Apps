from datetime import datetime, timedelta
from matplotlib.ticker import FuncFormatter
import matplotlib.pyplot as plt
from matplotlib.widgets import Button, TextBox
import numpy as np

# Background color extracted from the attached image
BG_COLOR = '#282a30'
TEXT_COLOR = '#e6e6e6'
GRID_COLOR = '#454852'
INPUT_BG_COLOR = '#343740'
SELECT_BG_COLOR = '#3a6ea5'


class SelectableTextBox(TextBox):
    """Enhanced TextBox supporting mouse drag selection, double-click, and Ctrl+A."""

    def __init__(self, ax, label, initial='', **kwargs):
        super().__init__(ax, label, initial=initial, **kwargs)
        self._sel_start: int = 0
        self._sel_end: int = 0
        self._is_dragging: bool = False
        self._drag_anchor: int = 0

        # Highlight rectangle for the selected character range
        self._select_patch = plt.Rectangle(
            (0, 0),
            0,
            0,
            transform=self.ax.transAxes,
            facecolor=SELECT_BG_COLOR,
            edgecolor='none',
            alpha=0.75,
            visible=False,
            zorder=1,
        )
        self.ax.add_patch(self._select_patch)
        self.text_disp.set_zorder(2)

        canvas = self.ax.figure.canvas
        canvas.mpl_connect('button_press_event', self._on_mouse_press)
        canvas.mpl_connect('motion_notify_event', self._on_mouse_move)
        canvas.mpl_connect('button_release_event', self._on_mouse_release)

    @property
    def _has_selection(self) -> bool:
        """Returns True if at least one character is selected."""
        return self._sel_start != self._sel_end

    def _get_char_index_at_x(self, x_display: float) -> int:
        """Determines the character index in the string from the display X coordinate."""
        text = self.text
        if not text:
            return 0

        renderer = self.ax.figure.canvas.get_renderer()
        if renderer is None:
            self.ax.figure.canvas.draw()
            renderer = self.ax.figure.canvas.get_renderer()

        text_bbox = self.text_disp.get_window_extent(renderer=renderer)
        x0, x1 = text_bbox.x0, text_bbox.x1

        if x_display <= x0:
            return 0
        if x_display >= x1:
            return len(text)

        # Linear interpolation of character position (numeric digits have uniform width)
        ratio = (x_display - x0) / (x1 - x0)
        return max(0, min(len(text), round(ratio * len(text))))

    def _update_selection_visuals(self) -> None:
        """Renders blue highlight strictly beneath the selected character range."""
        if not self._has_selection or not self.text:
            self._select_patch.set_visible(False)
            self.ax.figure.canvas.draw_idle()
            return

        renderer = self.ax.figure.canvas.get_renderer()
        if renderer is None:
            self.ax.figure.canvas.draw()
            renderer = self.ax.figure.canvas.get_renderer()

        text_bbox = self.text_disp.get_window_extent(renderer=renderer)
        inv = self.ax.transAxes.inverted()
        (ax_x0, ax_y0), (ax_x1, ax_y1) = inv.transform(text_bbox.get_points())

        n = len(self.text)
        start = min(self._sel_start, self._sel_end)
        end = max(self._sel_start, self._sel_end)

        char_w = (ax_x1 - ax_x0) / n
        sel_x0 = ax_x0 + start * char_w
        sel_w = (end - start) * char_w

        pad_x = 0.008
        pad_y = 0.06
        self._select_patch.set_bounds(
            sel_x0 - pad_x,
            ax_y0 - pad_y,
            sel_w + 2 * pad_x,
            (ax_y1 - ax_y0) + 2 * pad_y,
        )
        self._select_patch.set_visible(True)
        self.ax.figure.canvas.draw_idle()

    def _set_selection(self, start: int, end: int) -> None:
        """Sets selection bounds [start, end] and updates rendering."""
        self._sel_start = max(0, min(len(self.text), start))
        self._sel_end = max(0, min(len(self.text), end))
        self._update_selection_visuals()

    def _clear_selection(self) -> None:
        """Clears the current selection."""
        self._set_selection(0, 0)

    def _on_mouse_press(self, event) -> None:
        """Handles drag selection initiation or double-click."""
        if event.button != 1:
            return

        if event.inaxes != self.ax:
            if self._has_selection:
                self._clear_selection()
            return

        if event.dblclick:
            self._is_dragging = False
            self._set_selection(0, len(self.text))
            return

        idx = self._get_char_index_at_x(event.x)
        self._is_dragging = True
        self._drag_anchor = idx
        self._set_selection(idx, idx)

    def _on_mouse_move(self, event) -> None:
        """Expands selection while dragging with the left mouse button pressed."""
        if not self._is_dragging:
            return

        idx = self._get_char_index_at_x(event.x)
        self._set_selection(self._drag_anchor, idx)
        self.cursor_index = idx
        self._rendercursor()

    def _on_mouse_release(self, event) -> None:
        """Finalizes mouse drag selection."""
        if event.button == 1 and self._is_dragging:
            self._is_dragging = False

    def _click(self, event) -> None:
        super()._click(event)
        if not getattr(event, 'dblclick', False) and not self._is_dragging:
            self._clear_selection()

    def _replace_selected_text(self, replacement: str) -> None:
        """Replaces the selected substring with replacement without triggering on_submit."""
        start = min(self._sel_start, self._sel_end)
        end = max(self._sel_start, self._sel_end)
        new_text = self.text[:start] + replacement + self.text[end:]

        self.eventson = False
        self.set_val(new_text)
        self.eventson = True

        self.cursor_index = start + len(replacement)
        self._rendercursor()
        self._clear_selection()

    def _keypress(self, event) -> None:
        """Handles Ctrl+A, deletion/replacement of selected text, and standard input."""
        if not self.capturekeystrokes:
            return

        key = event.key or ''

        # Select all (Ctrl+A / Ctrl+Ф)
        if key.lower() in ('ctrl+a', 'ctrl+ф'):
            self._set_selection(0, len(self.text))
            return

        # Actions when text is selected (either full or partial)
        if self._has_selection:
            if key in ('backspace', 'delete'):
                self._replace_selected_text('')
                return
            elif len(key) == 1:
                self._replace_selected_text(key)
                return
            elif key in ('left', 'right', 'home', 'end', 'escape'):
                self._clear_selection()
                return

        super()._keypress(event)


class FinancialData:
    """Class for loading and preprocessing financial data from a file."""

    def __init__(self, filepath: str, scale: float = 1000.0):
        self.filepath = filepath
        self.scale = scale
        self.days: np.ndarray = np.array([])
        self.amounts: np.ndarray = np.array([])
        self._load()

    def _load(self) -> None:
        """Private method for parsing the input file."""
        values = []
        with open(self.filepath, 'r', encoding='utf-8') as file:
            for line in file:
                for part in line.strip().split(';'):
                    if part.strip():
                        values.append(float(part.strip()) / self.scale)

        self.amounts = np.array(values)
        self.days = np.arange(1, len(self.amounts) + 1)


class LinearForecaster:
    """Class for constructing a linear trend and estimating the depletion point."""

    def __init__(self, data: FinancialData):
        self.data = data
        self.slope: float = 0.0
        self.intercept: float = 0.0
        self.zero_day: float | None = None
        self.pred_days: np.ndarray = np.array([])
        self.pred_amounts: np.ndarray = np.array([])
        self._calculate()

    def _calculate(self) -> None:
        """Computes the parameters of the linear equation y = kx + b and the zero-crossing point."""
        self.slope, self.intercept = np.polyfit(
            self.data.days, self.data.amounts, 1
        )

        if self.slope < 0:
            self.zero_day = -self.intercept / self.slope
            last_day = self.data.days[-1]
            end_pred_day = max(last_day + 1, int(np.ceil(self.zero_day)))

            self.pred_days = np.arange(last_day, end_pred_day + 1)
            self.pred_amounts = self.slope * self.pred_days + self.intercept

    @property
    def daily_rate_rub(self) -> float:
        """Returns the mean daily balance change in RUB (accounting for the scaling factor)."""
        return self.slope * self.data.scale

    def get_trend_line(self) -> np.ndarray:
        """Returns trendline values across the empirical data range."""
        return self.slope * self.data.days + self.intercept

    def simulate_custom_expense(self, daily_expense_rub: float):
        """Computes an alternative projection from the final data point given a specified daily expenditure."""
        if daily_expense_rub <= 0:
            return None, np.array([]), np.array([])

        last_day = self.data.days[-1]
        last_amount = self.data.amounts[-1]
        scaled_expense = daily_expense_rub / self.data.scale

        days_left = last_amount / scaled_expense
        custom_zero_day = last_day + days_left

        end_day = max(last_day + 1, int(np.ceil(custom_zero_day)))
        sim_days = np.arange(last_day, end_day + 1)
        sim_amounts = last_amount - scaled_expense * (sim_days - last_day)

        return custom_zero_day, sim_days, sim_amounts

    def print_summary(self) -> None:
        """Outputs a text summary of the forecast to the console."""
        print(f'Trend equation: y = {self.slope:.4f}x + {self.intercept:.2f}')
        if self.zero_day is not None:
            print(f'Mean daily expenditure: {abs(self.daily_rate_rub):.2f} RUB/day')
            print(
                f'Projected depletion day: ~Day {self.zero_day:.1f} '
                f'(rounded: Day {round(self.zero_day)})'
            )
        else:
            print(
                f'Mean daily inflow: +{self.daily_rate_rub:.2f} RUB/day — balance does not converge to zero.'
            )

            

class InteractiveBalanceChart:
    """Class for rendering an interactive chart with zoom, panning, and expenditure simulation."""

    def __init__(
        self,
        data: FinancialData,
        forecaster: LinearForecaster,
        zoom_scale: float = 1.2,
    ):
        self.data = data
        self.forecaster = forecaster
        self.zoom_scale = zoom_scale

        # Reference point: the last data entry corresponds to today's date
        self.today = datetime.now().date()
        self.last_day_idx = int(self.data.days[-1])

        # Panning state
        self._is_panning = False
        self._press_x: float | None = None
        self._press_y: float | None = None

        # References to graphical objects of the alternative projection
        self._custom_line = None
        self._custom_marker = None
        self._custom_annotation = None

        # Window initialization with dark background #282a30
        self.fig, self.ax = plt.subplots(figsize=(14, 6.5), facecolor=BG_COLOR)
        self.ax.set_facecolor(BG_COLOR)
        self.fig.subplots_adjust(right=0.72)

        self._setup_plot()
        self._setup_widgets()
        self._connect_events()

    def _day_to_date_str(self, day_val: float) -> str:
        """Converts a numeric day index into a 'DD Mon' date string relative to today."""
        months = (
            'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
            'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
        )
        offset_days = int(round(day_val)) - self.last_day_idx
        target_date = self.today + timedelta(days=offset_days)
        return f'{target_date.day:02d} {months[target_date.month - 1]}'

    def _setup_plot(self) -> None:
        """Renders the primary chart layers and configures the dark theme."""
        self.ax.axhline(0, color='#b0b5c0', linewidth=1.8, zorder=2)
        self.ax.axvline(0, color='#b0b5c0', linewidth=1.8, zorder=2)

        # Empirical data
        self.ax.plot(
            self.data.days,
            self.data.amounts,
            marker='o',
            markersize=3,
            linestyle='-',
            color='#4da6ff',
            linewidth=1.5,
            label='Empirical Data',
            zorder=3,
        )

        # Baseline projection
        daily_rate = self.forecaster.daily_rate_rub
        if self.forecaster.zero_day is not None:
            zero_date_str = self._day_to_date_str(self.forecaster.zero_day)
            self.ax.plot(
                self.data.days,
                self.forecaster.get_trend_line(),
                linestyle=':',
                color='#ffa64d',
                alpha=0.55,
                linewidth=1,
            )
            self.ax.plot(
                self.forecaster.pred_days,
                self.forecaster.pred_amounts,
                linestyle='-.',
                color='#ffa64d',
                linewidth=1.8,
                label='Baseline Projection',
                zorder=3,
            )
            self.ax.plot(
                self.forecaster.zero_day,
                0,
                marker='X',
                markersize=8,
                color='#ff5c5c',
                label=f'Baseline Depletion (~{zero_date_str})',
                zorder=4,
            )
            self.ax.annotate(
                zero_date_str,
                xy=(self.forecaster.zero_day, 0),
                xytext=(0, 10),
                textcoords='offset points',
                ha='center',
                va='bottom',
                fontsize=9,
                fontweight='bold',
                color='#ff5c5c',
                bbox=dict(
                    boxstyle='round,pad=0.25',
                    facecolor=INPUT_BG_COLOR,
                    edgecolor='#ff5c5c',
                    alpha=0.9,
                ),
                zorder=5,
            )
            self.ax.plot(
                [],
                [],
                ' ',
                label=f'Mean Expenditure: {abs(daily_rate):.2f} RUB/day',
            )
        else:
            self.ax.plot(
                [],
                [],
                ' ',
                label=f'Mean Inflow: +{daily_rate:.2f} RUB/day',
            )

        # Formatting title, axis labels, spines, and grid
        self.ax.set_title(
            'Monetary Balance Dynamics and Expenditure Modeling',
            fontsize=14,
            pad=12,
            color=TEXT_COLOR,
        )
        self.ax.set_xlabel('Date', fontsize=12, color=TEXT_COLOR)
        self.ax.set_ylabel(
            f'Monetary Balance (1:{int(self.data.scale)} scale)',
            fontsize=12,
            color=TEXT_COLOR,
        )

        # Date formatter for the horizontal axis
        self.ax.xaxis.set_major_formatter(
            FuncFormatter(lambda x, pos: self._day_to_date_str(x))
        )

        self.ax.tick_params(colors=TEXT_COLOR, which='both')
        for spine in self.ax.spines.values():
            spine.set_color(GRID_COLOR)

        self.ax.grid(
            True, linestyle='--', color=GRID_COLOR, alpha=0.6, zorder=1
        )
        self._update_legend()

    def _update_legend(self) -> None:
        """Updates the legend block in the upper-right section of the figure."""
        legend = self.ax.legend(
            loc='upper left',
            bbox_to_anchor=(1.02, 1.0),
            borderaxespad=0.0,
            frameon=True,
            facecolor=INPUT_BG_COLOR,
            edgecolor=GRID_COLOR,
        )
        for text in legend.get_texts():
            text.set_color(TEXT_COLOR)

    def _setup_widgets(self) -> None:
        """Creates the SelectableTextBox input field and 'Simulate' button below the legend."""
        self.fig.text(
            0.74,
            0.50,
            'Alternative Expenditure (RUB/day):',
            fontsize=10,
            weight='bold',
            color=TEXT_COLOR,
        )

        # Input field supporting double-click and Ctrl+A
        ax_box = self.fig.add_axes([0.74, 0.43, 0.22, 0.05])
        default_val = f'{abs(self.forecaster.daily_rate_rub):.0f}'
        self.text_box = SelectableTextBox(
            ax_box,
            '',
            initial=default_val,
            color=INPUT_BG_COLOR,
            hovercolor='#3e424d',
        )
        self.text_box.text_disp.set_color(TEXT_COLOR)
        self.text_box.cursor.set_color(TEXT_COLOR)
        for spine in ax_box.spines.values():
            spine.set_color(GRID_COLOR)

        # Trigger simulation upon pressing Enter in the input field
        self.text_box.on_submit(self._on_simulate_clicked)

        # "Simulate" button
        ax_btn = self.fig.add_axes([0.74, 0.35, 0.22, 0.06])
        self.btn_simulate = Button(
            ax_btn,
            'Simulate',
            color='#3a6ea5',
            hovercolor='#4d88c4',
        )
        self.btn_simulate.label.set_color('#ffffff')
        self.btn_simulate.label.set_weight('bold')
        for spine in ax_btn.spines.values():
            spine.set_color(GRID_COLOR)
        self.btn_simulate.on_clicked(self._on_simulate_clicked)

        # Text element for displaying input validation errors
        self.status_text = self.fig.text(
            0.74, 0.29, '', fontsize=9, color='#ff6b6b'
        )

    def _on_simulate_clicked(self, event) -> None:
        """Event handler for the 'Simulate' button click."""
        raw_text = self.text_box.text.strip().replace(',', '.')
        try:
            custom_expense = float(raw_text)
            if custom_expense <= 0:
                raise ValueError('Expenditure must be strictly positive')
        except ValueError:
            self.status_text.set_text('Error: enter a value > 0')
            self.fig.canvas.draw_idle()
            return

        self.status_text.set_text('')
        zero_day, sim_days, sim_amounts = (
            self.forecaster.simulate_custom_expense(custom_expense)
        )

        # Remove the previous alternative trajectory if already rendered
        if self._custom_line is not None:
            self._custom_line.remove()
        if self._custom_marker is not None:
            self._custom_marker.remove()
        if self._custom_annotation is not None:
            self._custom_annotation.remove()

        # Render the new alternative trajectory (bright green dash-dot line)
        (self._custom_line,) = self.ax.plot(
            sim_days,
            sim_amounts,
            linestyle='-.',
            color='#4cd964',
            linewidth=2.0,
            label=f'Simulated ({custom_expense:.0f} RUB/day)',
            zorder=4,
        )
        sim_zero_date_str = self._day_to_date_str(zero_day)
        (self._custom_marker,) = self.ax.plot(
            zero_day,
            0,
            marker='D',
            markersize=7,
            color='#4cd964',
            label=f'Simulated Depletion (~{sim_zero_date_str})',
            zorder=5,
        )
        self._custom_annotation = self.ax.annotate(
            sim_zero_date_str,
            xy=(zero_day, 0),
            xytext=(0, -14),
            textcoords='offset points',
            ha='center',
            va='top',
            fontsize=9,
            fontweight='bold',
            color='#4cd964',
            bbox=dict(
                boxstyle='round,pad=0.25',
                facecolor=INPUT_BG_COLOR,
                edgecolor='#4cd964',
                alpha=0.9,
            ),
            zorder=6,
        )

        # Update the legend and automatically rescale the axes to fit the new trajectory
        self._update_legend()
        self.ax.relim()
        self.ax.autoscale_view()
        self.fig.canvas.draw_idle()

    def _connect_events(self) -> None:
        """Binds mouse event handlers to the canvas."""
        canvas = self.fig.canvas
        canvas.mpl_connect('scroll_event', self._on_scroll)
        canvas.mpl_connect('button_press_event', self._on_press)
        canvas.mpl_connect('motion_notify_event', self._on_motion)
        canvas.mpl_connect('button_release_event', self._on_release)

    def _on_scroll(self, event) -> None:
        if event.inaxes != self.ax:
            return

        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()
        xdata, ydata = event.xdata, event.ydata

        if event.button == 'up':
            scale_factor = 1 / self.zoom_scale
        elif event.button == 'down':
            scale_factor = self.zoom_scale
        else:
            return

        new_width = (cur_xlim[1] - cur_xlim[0]) * scale_factor
        new_height = (cur_ylim[1] - cur_ylim[0]) * scale_factor

        relx = (cur_xlim[1] - xdata) / (cur_xlim[1] - cur_xlim[0])
        rely = (cur_ylim[1] - ydata) / (cur_ylim[1] - cur_ylim[0])

        self.ax.set_xlim(
            [xdata - new_width * (1 - relx), xdata + new_width * relx]
        )
        self.ax.set_ylim(
            [ydata - new_height * (1 - rely), ydata + new_height * rely]
        )
        self.fig.canvas.draw_idle()

    def _on_press(self, event) -> None:
        if event.inaxes != self.ax or event.button != 1:
            return
        if self.fig.canvas.toolbar.mode != '':
            return

        self._is_panning = True
        self._press_x = event.xdata
        self._press_y = event.ydata

    def _on_motion(self, event) -> None:
        if not self._is_panning or event.inaxes != self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return

        dx = event.xdata - self._press_x
        dy = event.ydata - self._press_y

        self.ax.set_xlim(
            [self.ax.get_xlim()[0] - dx, self.ax.get_xlim()[1] - dx]
        )
        self.ax.set_ylim(
            [self.ax.get_ylim()[0] - dy, self.ax.get_ylim()[1] - dy]
        )
        self.fig.canvas.draw_idle()

    def _on_release(self, event) -> None:
        if event.button == 1:
            self._is_panning = False

    def show(self) -> None:
        """Launches the interactive chart window."""
        plt.show()


if __name__ == '__main__':
    financial_data = FinancialData('data.md', scale=1000.0)

    forecaster = LinearForecaster(financial_data)
    forecaster.print_summary()

    chart = InteractiveBalanceChart(financial_data, forecaster)
    chart.show()
