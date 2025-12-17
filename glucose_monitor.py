"""
Glucose Monitor with PID Control Application

This application provides a GUI for monitoring glucose levels using Raman spectroscopy data and
controlling a hypothetical pump using a PID controller to maintain glucose at desired levels.

Dependencies:
- Python 3.x
- Tkinter
- Matplotlib
- numpy (for matplotlib)
- server_communication module (custom module for Raman analysis)

Author: [Dominik Engel]
Date: [23.01.2025]
Version: 1.1
"""

# nuitka-project: --windows-icon-from-ico=fav.ico

# nuitka-project: --output-dir=dist
# nuitka-project: --include-data-file=config.json=config.json
# nuitka-project: --mode=standalone
# nuitka-project: --windows-console-mode=attach
# nuitka-project: --enable-plugin=tk-inter
# nuitka-project: --include-package=clr_loader


from tkinter import (
    DoubleVar,
    Tk,
    filedialog,
    messagebox,
    Label,
    Button,
    StringVar,
    Frame,
    Entry,
)
from datetime import datetime
import threading
import os
from tkinter.ttk import Combobox, Treeview
from matplotlib.pyplot import subplots
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mplcursors import cursor

from src.PID import PIDController
from src.pump_settings import PumpSettings, PumpSettingsWindow
from src.constants import date_to_str, open_config

from src.analysis import RamanAnalysis, RamanResult
from src.file_writer import DataLogger
from src.pump_control import AzuraPumpController

UPDATE_RATE_SECONDS = 1


class DataMonitor:
    """Manages data reading, displaying, and plotting."""

    logger: DataLogger | None = None
    pump_control: AzuraPumpController = AzuraPumpController()

    def __init__(self, master: Tk):
        """
        Initialize the DataMonitor with GUI elements and data structures.

        :param master: Tkinter root window
        """
        self.master: Tk = master

        config = open_config()

        self.target_concentration: DoubleVar = DoubleVar(master, 10.0)
        self.tracking_concentration: StringVar = StringVar(master, "")
        self.max_pump_rate: DoubleVar = DoubleVar(
            master,
            config["max_pump_rate"] if "max_pump_rate" in config else 20.0,
        )

        self.Kp: DoubleVar = DoubleVar(master, 1.0)
        self.Ki: DoubleVar = DoubleVar(master, 0.1)
        self.Kd: DoubleVar = DoubleVar(master, 0.01)
        self.file_selector: "AnalysisThread" = AnalysisThread(master, self)
        self.last_update_time: StringVar = StringVar(master, "-")
        self.target_pump_rate: DoubleVar = DoubleVar(master, 0)
        self.actual_pump_rate: StringVar = StringVar(master, "-")
        self.fig, self.ax = subplots(figsize=(10, 6))
        self.ax2 = self.ax.twinx()
        self.canvas: FigureCanvasTkAgg = FigureCanvasTkAgg(
            self.fig, master=self.master
        )

        self.fig.tight_layout()
        self.canvas.draw()
        self.master.update_idletasks()

        cursor([self.ax, self.ax2], hover=True)
        self.data: dict[str, list[float]] = {}
        self.SDs: dict[str, list[float]] = {}

        self.times: list[datetime] = []
        self.pump_rates: list[float] = []
        self.pid: PIDController = PIDController(
            Kp=1,
            Ki=0.1,
            Kd=0.01,
            target=float(self.target_concentration.get()),
            max_rate=self.max_pump_rate.get(),
        )

        self.analysis: RamanAnalysis = RamanAnalysis()

        self.pump_settings: PumpSettings = {
            "m": 1.0,
            "b": 0.0,
            "volume": 1.0,  # [L]
            "feed_concentrations": {},
        }
        self.total_fed_volume = DoubleVar(master, 0.0)
        self.last_time: datetime | None = None
        self.fed_amounts: dict[str, tuple[float, float]] = {}  # [fed, feeding]
        self.consumed_amounts: dict[str, tuple[float, float]] = (
            {}
        )  # [consumed, consuming]

        self.create_widgets()

    def create_widgets(self) -> None:
        """Set up GUI elements for data display and chart with restructured layout."""
        self.file_selector.create_widgets()

        main_frame: Frame = Frame(self.master)
        main_frame.pack(fill="both", expand=True, padx=10, pady=1)

        left_panel: Frame = Frame(main_frame)
        left_panel.pack(side="left", fill="y", padx=(0, 0))

        control_frame: Frame = Frame(left_panel)
        control_frame.pack(fill="x", pady=(0, 10))

        Label(control_frame, text="Target Conc. [g/L]:").grid(
            row=0, column=0, padx=5, pady=2
        )
        target_entry = Entry(
            control_frame, textvariable=self.target_concentration, width=6
        )
        target_entry.grid(row=0, column=1, pady=2)
        target_entry.bind("<Return>", self.update_pid_params)

        Label(control_frame, text="P:").grid(row=0, column=2, padx=5, pady=2)
        p_entry = Entry(control_frame, textvariable=self.Kp, width=6)
        p_entry.grid(row=0, column=3, pady=2)
        p_entry.bind("<Return>", self.update_pid_params)

        Label(control_frame, text="I:").grid(row=0, column=4, padx=5, pady=2)
        I_entry = Entry(control_frame, textvariable=self.Ki, width=6)
        I_entry.grid(row=0, column=5, pady=2)
        I_entry.bind("<Return>", self.update_pid_params)

        Label(control_frame, text="D:").grid(row=0, column=6, padx=5, pady=2)
        D_entry = Entry(control_frame, textvariable=self.Kd, width=6)
        D_entry.grid(row=0, column=7, pady=2)
        D_entry.bind("<Return>", self.update_pid_params)
        Button(
            control_frame, text="Update", command=self.update_pid_params
        ).grid(row=0, column=8, columnspan=1, pady=5)

        Label(control_frame, text="Max Pump (%):").grid(
            row=1, column=0, padx=5, pady=2
        )
        max_pump_rate_entry = Entry(
            control_frame, textvariable=self.max_pump_rate, width=6
        )
        max_pump_rate_entry.grid(row=1, column=1, pady=2)
        max_pump_rate_entry.bind("<Return>", self.update_pid_params)

        Label(control_frame, text="Target Pump:").grid(
            row=1, column=2, padx=5, pady=2
        )
        Label(control_frame, textvariable=self.target_pump_rate, width=6).grid(
            row=1, column=3, pady=2
        )

        Label(control_frame, text="Actual:").grid(
            row=1, column=4, padx=5, pady=2
        )
        Label(control_frame, textvariable=self.actual_pump_rate).grid(
            row=1, column=5, pady=2
        )

        Label(control_frame, text="Fed volume [mL]:").grid(
            row=1, column=6, padx=5, pady=2
        )
        Label(control_frame, textvariable=self.total_fed_volume).grid(
            row=1, column=7, pady=2
        )

        Label(control_frame, text="Last Updated:").grid(row=1, column=9, pady=1)
        Label(control_frame, textvariable=self.last_update_time).grid(
            row=1, column=12, pady=1
        )

        concentrations_frame: Frame = Frame(left_panel)
        concentrations_frame.pack(fill="y", pady=(0, 0))
        self.tree: Treeview = Treeview(
            concentrations_frame,
            columns=("Name", "Concentration", "Standard Deviation"),
            show="headings",
            height=1,
        )
        self.tree.heading("Name", text="Name")
        self.tree.heading("Concentration", text="Concentration")
        self.tree.heading("Standard Deviation", text="Standard Deviation (±)")
        self.tree.column("Name", width=150, anchor="w")
        self.tree.column("Concentration", width=150, anchor="e")
        self.tree.column("Standard Deviation", width=150, anchor="e")
        self.tree.pack()

        self.feed_frame: Frame = Frame(left_panel)
        self.feed_frame.pack(fill="x", pady=(0, 10))

        self.feed_tree: Treeview = Treeview(
            self.feed_frame,
            columns=("Name", "Fed", "Feeding", "Consumed", "Consuming"),
            show="headings",
            height=1,
        )
        self.feed_tree.heading("Name", text="Name")
        self.feed_tree.heading("Fed", text="Fed [g/L]")
        self.feed_tree.heading("Feeding", text="Feeding [g/L/h]")
        self.feed_tree.heading("Consumed", text="Consumed [g/L]")
        self.feed_tree.heading("Consuming", text="Consuming [g/L/h]")
        self.feed_tree.column("Name", width=150, anchor="w")
        self.feed_tree.column("Fed", width=150, anchor="e")
        self.feed_tree.column("Feeding", width=150, anchor="e")
        self.feed_tree.column("Consumed", width=150, anchor="e")
        self.feed_tree.column("Consuming", width=150, anchor="e")
        self.feed_tree.pack()

        self.canvas.get_tk_widget().pack(
            fill="both", expand=True, pady=5, padx=5
        )

    def open_pump_settings(self) -> None:
        PumpSettingsWindow(
            self.master,
            self.analysis.get_concentrations(),
            self.save_pump_settings,
        )

    def save_pump_settings(self, settings: PumpSettings) -> None:
        self.pump_settings = settings
        self.fed_amounts = {
            conc: (0.0, 0.0) for conc in settings["feed_concentrations"]
        }
        self.consumed_amounts = {
            conc: (0.0, 0.0) for conc in settings["feed_concentrations"]
        }
        print(f"Saved pump settings: {settings}")

    def calculate_feed_rate(self, pump_percentage: float) -> float:
        """Calculate feed rate in mL/h based on pump percentage"""
        return (
            self.pump_settings["m"] * pump_percentage + self.pump_settings["b"]
        )

    def update_pid_params(self, event=None) -> None:
        """Update the PID controller's parameters when the user changes them."""
        self.master.focus()
        try:
            self.pid.target = float(self.target_concentration.get())
        except ValueError:
            messagebox.showerror(
                "Error",
                "Please enter a valid number for the target glucose level.",
            )
        try:
            self.pid = PIDController(
                float(self.Kp.get()),
                float(self.Ki.get()),
                float(self.Kd.get()),
                self.pid.target,
                max_rate=float(self.max_pump_rate.get()),
            )
        except ValueError:
            messagebox.showerror(
                "Error", "Please enter valid numbers for PID parameters"
            )
        if self.pid:
            self.file_selector.analyse_spectrum()
        self.update_ui()

    def compute_analysis(self, spectrum_file: str | None) -> None:
        if not spectrum_file:
            return
        value_dict: dict[str, RamanResult] = self.analysis.analyze(
            spectrum_file
        )
        if self.file_selector.stop_event.is_set():
            return
        self.update_data(value_dict)

    def update_data(self, value_dict: dict[str, RamanResult]) -> None:
        if not value_dict or not any(value_dict.values()):
            return

        now: datetime = datetime.now()

        if self.last_time and self.target_pump_rate.get() > 0:
            time_delta: float = (now - self.last_time).total_seconds() / 3600
            feed_rate: float = self.calculate_feed_rate(
                self.target_pump_rate.get()
            )
            fed_volume: float = round(feed_rate * time_delta, 2)
            self.total_fed_volume.set(self.total_fed_volume.get() + fed_volume)

            reactor_volume: float = self.pump_settings["volume"]
            for substance, result in value_dict.items():
                if substance in self.pump_settings["feed_concentrations"]:
                    feed_conc: float = self.pump_settings[
                        "feed_concentrations"
                    ][substance]
                    fed_rate: float = (feed_conc * feed_rate) / (
                        reactor_volume * 1000
                    )
                    fed_tuple = (
                        self.fed_amounts[substance][0]
                        + (fed_rate * time_delta),
                        fed_rate,
                    )
                    self.fed_amounts[substance] = fed_tuple
                    if len(self.data.get(substance, [])) > 0:
                        prev_conc: float = self.data[substance][-1]
                        current_conc: float = result["concentration"]
                        consumed: float = max(
                            0,
                            (prev_conc - current_conc + fed_rate * time_delta),
                        )
                        consuming = consumed / time_delta

                        consumed_tuple = (
                            self.consumed_amounts[substance][0] + consumed,
                            consuming,
                        )
                        self.consumed_amounts[substance] = consumed_tuple

        self.last_update_time.set(date_to_str(now))

        self.tree.delete(*self.tree.get_children())
        for key, result in value_dict.items():
            if result is not None:
                if key not in self.data:
                    self.data[key] = []
                if key not in self.SDs:
                    self.SDs[key] = []

                self.data[key].append(result["concentration"])
                self.SDs[key].append(result["SD"])

                self.tree.insert(
                    "",
                    "end",
                    values=(
                        key,
                        f"{result['concentration']:.2f}",
                        f"±{result['SD']:.2f}",
                    ),
                )

                if key == self.tracking_concentration.get():
                    pump_rate: float = self.pid.compute(result["concentration"])
                    self.pump_rates.append(pump_rate)
                    self.set_pump_rate(pump_rate)

        self.tree.configure(height=len(self.tree.get_children()))

        self.feed_tree.delete(*self.feed_tree.get_children())
        for substance in self.pump_settings["feed_concentrations"]:
            fed, feeding = self.fed_amounts.get(substance, [])
            consumed, consumed = self.consumed_amounts.get(substance, [])
            print(substance, fed, feeding, consumed, consumed)
            self.feed_tree.insert(
                "",
                "end",
                values=(
                    substance,
                    f"{fed:.2f}",
                    f"{feeding:.2f}",
                    f"{consumed:.2f}",
                    f"{consumed:.2f}",
                ),
            )
        self.feed_tree.configure(
            height=len(self.pump_settings["feed_concentrations"])
        )

        self.times.append(now)
        self.last_time = now

        if self.logger:
            row: list[datetime | str | float] = [date_to_str(now)]
            for key in self.data.keys():
                row.append(value_dict[key]["concentration"])
                row.append(value_dict[key]["SD"])
            row += [
                self.target_concentration.get(),
                self.target_pump_rate.get(),
                self.actual_pump_rate.get(),
            ]
            self.logger.write(row)
        self.update_ui()

    def update_ui(self) -> None:
        """Update the UI with current data, including clearing and redrawing the plot."""
        self.ax.clear()
        self.ax2.clear()
        try:
            if self.data:
                for key, concentration_values in self.data.items():
                    y_error = self.SDs[key] if key in self.SDs else None
                    self.ax.errorbar(
                        self.times,
                        concentration_values,
                        label=key.split(" ")[0],
                        yerr=y_error,
                        elinewidth=0.5,
                        fmt="o" if len(self.times) == 1 else "",
                    )
                    self.ax.set_xlabel("Time [h]")
                    self.ax.set_ylabel("Concentration [g/L]")

                self.ax.axhline(
                    y=self.pid.target,
                    color="r",
                    linestyle="--",
                    label="Setpoint",
                )
                self.ax2.plot(
                    self.times,
                    self.pump_rates,
                    label="Pump Rate",
                    color="green",
                    linestyle="-.",
                )
                self.ax2.set_ylabel("Pump Rate [%]", color="green")
                self.ax2.tick_params(axis="y", colors="green")
                self.ax2.yaxis.tick_right()
                self.ax2.yaxis.set_label_position("right")

                lines1, labels1 = self.ax.get_legend_handles_labels()
                lines2, labels2 = self.ax2.get_legend_handles_labels()
                self.ax.legend(
                    lines1 + lines2,
                    labels1 + labels2,
                    bbox_to_anchor=(1.06, 1),
                    loc="upper left",
                )

                self.ax.set_title(
                    f"Concentration Monitor (PID: P={self.pid.Kp}, I={self.pid.Ki}, D={self.pid.Kd})"
                )
                self.fig.autofmt_xdate()
                self.fig.subplots_adjust(right=0.80)
                self.canvas.draw_idle()
                self.master.update_idletasks()
                self.fig.canvas.draw()
                self.fig.canvas.flush_events()
        except ValueError as e:
            print(f"Error updating UI with value error: {e}. Trying to fix")
            self.times = self.times[
                -len(self.data[self.tracking_concentration.get()]) :
            ]
        except Exception as e:
            print(f"Error updating UI: {e}")

    def set_pump_rate(self, rate: float) -> None:
        """Set the pump rate."""
        self.target_pump_rate.set(rate)
        if self.pump_control:
            self.pump_control.set_pump_percentage(rate)
            self.actual_pump_rate.set(self.pump_control.read_pump_status())


class MainApplication:
    def __init__(self, master: Tk):
        self.master: Tk = master
        master.title("Raman Monitor with PID Control")
        master.geometry("1200x900")
        self.monitor: DataMonitor = DataMonitor(master)
        self.master.protocol("WM_DELETE_WINDOW", self.on_closing)

    def on_closing(self) -> None:
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            self.master.config(cursor="watch")
            self.master.focus()
            self.master.update()
            self.monitor.file_selector.stop_monitoring()
            self.master.config(cursor="")
            self.master.quit()


class AnalysisThread:
    stop_event = threading.Event()
    last_thread: threading.Thread | None = None
    previous_spectrum_files: list[str] = []

    def __init__(self, master: Tk, monitor: DataMonitor):
        self.master: Tk = master
        self.monitor: DataMonitor = monitor
        self.model_path: str = ""
        self.spectra_dir: str = ""
        self.monitor_thread: threading.Thread | None = None

    def create_widgets(self) -> None:
        row_frame: Frame = Frame(self.master)
        row_frame.pack(pady=10, fill="x")
        self.row_frame: Frame = row_frame

        self.select_model_button: Button = Button(
            row_frame,
            text="Select Model and Spectra files",
            command=self.select_files,
        )
        self.select_model_button.pack(side="left", padx=(10, 10))

        self.pump_settings_button: Button = Button(
            row_frame,
            text="Pump Settings",
            command=self.monitor.open_pump_settings,
            state="disabled",
        )
        self.pump_settings_button.pack(side="left", padx=(10, 10))

        self.concentration_dropdown: Combobox = Combobox(
            row_frame,
            textvariable=self.monitor.tracking_concentration,
            values=[],
        )
        self.concentration_dropdown.set("Select a tracking option")
        self.concentration_dropdown.pack(side="left", padx=(10, 10))

        self.pump_com_port_selection(row_frame)
        self.start_monitoring_button: Button = Button(
            row_frame, text="Start Monitoring", command=self.start_monitoring
        )
        self.start_monitoring_button.pack(side="left", padx=(10, 10))

        self.open_analysis_file: Button = Button(
            row_frame,
            text="Open Analysis file",
            command=lambda: (
                self.monitor.logger.open_data_folder()
                if self.monitor.logger
                else None
            ),
        )
        self.open_analysis_file.pack(side="left", padx=(10, 10))

        self.concentration_dropdown.config(state="disabled")
        self.start_monitoring_button.config(state="disabled")
        self.open_analysis_file.config(state="disabled")
        self.com_port_box.config(state="disabled")

    def pump_com_port_selection(self, frame: Frame) -> None:
        Label(frame, text="COM Port for pump:").pack(side="left")
        threading.Thread(
            target=self.check_com_port_dropdown, daemon=True
        ).start()
        self.com_port_var: StringVar = StringVar(value="COM3")
        self.com_port_box: Combobox = Combobox(
            frame,
            textvariable=self.com_port_var,
            values=AzuraPumpController.get_com_ports(),
        )
        self.com_port_box.pack(side="left")
        self.com_port_box.bind("<Button-1>", self.update_com_ports)
        self.update_com_ports()

    def check_com_port_dropdown(self) -> None:
        target_com_port: str | None = (
            AzuraPumpController.check_for_pump_com_port()
        )
        if target_com_port and self.com_port_var:
            self.com_port_var.set(target_com_port)
        else:
            messagebox.showerror(
                "Pump Error",
                "No pump COM port found. Please connect the pump and select the COM Port manually.",
            )

    def update_com_ports(self, event: any = None) -> None:
        current_value: str = self.com_port_var.get()
        new_values: list[str] = AzuraPumpController.get_com_ports()
        self.com_port_box["values"] = new_values
        if current_value in new_values:
            self.com_port_var.set(current_value)
        elif new_values:
            self.com_port_var.set(new_values[0])

    def select_files(self) -> None:
        model_path: str = filedialog.askopenfilename(
            title="Select a model file",
            filetypes=[("Model files", "*.pxm"), ("All files", "*.*")],
        )
        spectra_path: str = filedialog.askdirectory(
            title="Select the folder of the spectra files"
        )
        if model_path and spectra_path:
            self.concentrations: list[str] = self.monitor.analysis.initialize(
                model_path
            )
            self.monitor.tracking_concentration.set(self.concentrations[0])
            self.model_path = model_path
            self.spectra_dir = spectra_path
            concentration_header: list[str] = []
            for conc in self.concentrations:
                concentration_header.append(f"{conc}")
                concentration_header.append(f"SD {conc}")
            self.monitor.logger = DataLogger(
                spectra_path,
                "analysis_data.tsv",
                ["Time"]
                + concentration_header
                + ["Setpoint Concentration [-]", "Pump Rate [%]", "Pump State"],
            )

            self.concentration_dropdown["values"] = self.concentrations
            self.concentration_dropdown.config(state="normal")
            self.start_monitoring_button.config(state="normal")
            self.pump_settings_button.config(state="normal")
            self.com_port_box.config(state="normal")
            self.select_model_button.config(state="disabled")

    def start_monitoring(self) -> None:
        self.concentration_dropdown.config(state="disabled")
        self.start_monitoring_button.config(state="disabled")
        self.select_model_button.config(state="disabled")
        self.pump_settings_button.config(state="disabled")
        self.com_port_box.config(state="disabled")
        self.open_analysis_file.config(state="normal")
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.stop_monitoring()
        self.stop_event.clear()
        self.last_thread.join() if self.last_thread else None
        self.previous_spectrum_files.clear()
        self.monitor_thread = threading.Thread(
            target=self.monitor_loop, daemon=True
        )
        self.monitor.pump_control.connect_to_com(self.com_port_var.get())
        self.monitor.pump_control.start_pump()
        self.monitor_thread.start()

    def stop_monitoring(self) -> None:
        self.stop_event.set()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
        if self.last_thread:
            self.last_thread.join(timeout=1)
        if self.monitor.pump_control:
            self.monitor.pump_control.stop_pump()

    def monitor_loop(self) -> None:
        while not self.stop_event.is_set():
            if self.last_thread == None or not self.last_thread.is_alive():
                self.analyse_spectrum()
            self.stop_event.wait(UPDATE_RATE_SECONDS)

    def analyse_spectrum(self, get_latest: bool = False) -> None:
        spectrum = self.get_spectrum_file(get_latest)
        last_thread = threading.Thread(
            target=lambda: self.monitor.compute_analysis(spectrum), daemon=True
        )
        last_thread.start()

    def get_spectrum_file(self, get_latest: bool = False) -> str | None:
        files = sorted(
            [f for f in os.listdir(self.spectra_dir) if f.endswith(".spc")]
        )
        if len(files) == 0:
            return None

        file = files[-1]
        if get_latest:
            return os.path.join(self.spectra_dir, file)

        if file in self.previous_spectrum_files:
            return None

        self.previous_spectrum_files.append(file)
        return os.path.join(self.spectra_dir, file)


if __name__ == "__main__":
    root = Tk()
    app = MainApplication(root)
    root.iconbitmap("fav.ico")
    root.mainloop()
