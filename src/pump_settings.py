from tkinter import (
    Button,
    Entry,
    Label,
    Tk,
    Toplevel,
    messagebox,
)  # Import Tkinter UI components
from typing import (
    Callable,
    TypedDict,
)  # Import typing tools for type annotations


class PumpSettings(TypedDict):
    """
    TypedDict class defining the structure of pump settings data.

    This provides type checking and ensures consistency in the settings format.

    Attributes:
        m: Slope coefficient for the pump flow rate equation (mL/h/%)
        b: Y-intercept for the pump flow rate equation (mL/h)
        volume: Reactor volume in liters (L)
        feed_concentrations: Dictionary mapping substrate names to their concentrations
    """

    m: float  # Slope (conversion factor from % to mL/h)
    b: float  # Y-intercept (base flow rate in mL/h)
    volume: float  # Reactor volume in liters
    feed_concentrations: dict[str, float]  # Substrate concentrations in feed


class PumpSettingsWindow:
    """
    Creates a dialog window for editing pump settings.

    This class creates a Toplevel window with input fields for:
    - Pump calibration parameters (m and b)
    - Reactor volume
    - Feed concentrations for each substrate

    When settings are saved, they are passed to a callback function.
    """

    def __init__(
        self,
        parent: Tk,
        concentrations: list[str],
        callback: Callable[[PumpSettings], None],
    ):
        """
        Initialize the pump settings window.

        Args:
            parent: The parent Tkinter window
            concentrations: List of substrate names to show concentration inputs for
            callback: Function to call when settings are saved, receives PumpSettings dict
        """
        # Create a new top-level window
        self.window: Toplevel = Toplevel(parent)
        self.window.title("Pump Settings")
        self.callback = callback  # Store the callback function
        self.concentrations = concentrations  # Store the list of concentrations

        # Create input field for pump calibration slope parameter (m)
        Label(self.window, text="m value pump [mL/h/%]:").grid(
            row=0, column=0, padx=5, pady=5
        )
        self.m_entry: Entry = Entry(self.window)
        self.m_entry.grid(row=0, column=1, padx=5, pady=5)
        self.m_entry.insert(0, "1.0")  # Default value for m

        # Create input field for pump calibration y-intercept parameter (b)
        Label(self.window, text="b value pump [mL/h]:").grid(
            row=0, column=2, padx=5, pady=5
        )
        self.b_entry: Entry = Entry(self.window)
        self.b_entry.grid(row=0, column=3, padx=5, pady=5)
        self.b_entry.insert(0, "0.0")  # Default value for b

        # Create input field for reactor volume
        Label(self.window, text="Reactor Volume [L]:").grid(
            row=2, column=0, padx=5, pady=5
        )
        self.volume_entry: Entry = Entry(self.window)
        self.volume_entry.grid(row=2, column=1, padx=5, pady=5)
        self.volume_entry.insert(0, "1.0")  # Default volume is 1.0 L

        # Create input fields for each substrate concentration in the feed
        self.feed_concs: dict[str, Entry] = (
            {}
        )  # Dictionary to store input widgets
        for i, conc in enumerate(concentrations):
            # Create label for this concentration
            Label(self.window, text=f"Feed Conc {conc}:").grid(
                row=i + 3, column=0, padx=5, pady=5
            )
            # Create entry field for this concentration
            entry: Entry = Entry(self.window)
            entry.grid(row=i + 3, column=1, padx=5, pady=5)
            entry.insert(0, "0.0")  # Default concentration is 0.0
            # Store the entry widget in the dictionary
            self.feed_concs[conc] = entry

        # Add a Save button at the bottom
        Button(self.window, text="Save", command=self.save_settings).grid(
            row=len(concentrations) + 3, column=0, columnspan=2, pady=10
        )

    def save_settings(self) -> None:
        """
        Collect settings from input fields and pass to callback function.

        This method:
        1. Attempts to convert all inputs to appropriate numeric types
        2. Creates a PumpSettings dictionary with the values
        3. Passes the settings to the callback function
        4. Closes the settings window

        If any conversion fails (invalid input), shows an error message.
        """
        try:
            # Create a settings dictionary from all input fields
            settings: PumpSettings = {
                "m": float(self.m_entry.get()),  # Convert m to float
                "b": float(self.b_entry.get()),  # Convert b to float
                "volume": float(
                    self.volume_entry.get()
                ),  # Convert volume to float
                # Create a dictionary of feed concentrations
                "feed_concentrations": {
                    conc: float(
                        entry.get()
                    )  # Convert each concentration to float
                    for conc, entry in self.feed_concs.items()
                },
            }
            # Call the provided callback with the collected settings
            self.callback(settings)
            # Close the settings window
            self.window.destroy()
        except ValueError:
            # Show error message if any conversion fails
            messagebox.showerror("Error", "Please enter valid numbers")
