import json  # For reading/writing configuration files
import os  # For file system operations like checking if files exist
import tkinter as tk  # GUI toolkit for creating dialog windows
from tkinter import (
    messagebox,
    filedialog,
)  # Dialog components for user interaction

import clr  # Python for .NET - allows Python to interact with .NET assemblies

# Import custom constants and utility functions from local module
from .constants import default_config_file_path, fallback_config, open_config


class PeaxactInitializer:
    """
    A class responsible for initializing the PEAXACT module from a DLL.
    Handles configuration loading, DLL verification, and error recovery.
    """

    # Class variables for configuration
    fallback_config = (
        fallback_config  # Default configuration to use if primary config fails
    )
    config_file_path = (
        default_config_file_path  # Path to the configuration file
    )

    @staticmethod
    def show_error_message(title, message):
        """
        Displays an error message dialog to the user.

        Args:
            title (str): The title of the error dialog
            message (str): The detailed error message to display

        Note: Creates a hidden tkinter root window to show the message box,
        then destroys it afterward to prevent lingering windows.
        """
        root = tk.Tk()  # Create a temporary root window
        root.withdraw()  # Hide the main window as we only need the dialog
        messagebox.showerror(title, message)  # Display the error message
        root.destroy()  # Clean up the root window

    @classmethod
    def select_new_dll(cls):
        """
        Opens a file dialog allowing the user to select a new DLL file.

        Returns:
            str or None: Path to the selected DLL file, or None if cancelled

        Note: Creates a hidden tkinter root window for the file dialog,
        then destroys it afterward.
        """
        root = tk.Tk()  # Create a temporary root window
        root.withdraw()  # Hide the main window
        new_dll_path = filedialog.askopenfilename(
            filetypes=[
                ("DLL files", "*.dll")
            ]  # Restrict file selection to .dll files
        )
        root.destroy()  # Clean up the root window
        return (
            new_dll_path  # Return the selected path (empty string if cancelled)
        )

    @classmethod
    def initialize(cls):
        """
        Main initialization method that attempts to load the PEAXACT module from a DLL.

        Returns:
            module: The imported PEAXACT module if successful

        Raises:
            RuntimeError: If the user cancels DLL selection when needed
            Various exceptions: If initialization fails after all recovery attempts

        This method implements several fallback mechanisms:
        1. Try loading from configured DLL path
        2. If DLL not found, prompt user to select a new DLL
        3. If config file is corrupt, use fallback configuration
        """
        try:
            # Attempt to load configuration from file
            config = open_config(cls.config_file_path)

            # Get DLL path from config, falling back to default if not specified
            dll_path = config.get("dll_path", cls.fallback_config["dll_path"])

            # Verify the DLL file actually exists
            if not os.path.exists(dll_path):
                raise FileNotFoundError(f"DLL not found at {dll_path}")

            # Load the .NET assembly using Python for .NET (pythonnet/clr)
            clr.AddReference(dll_path)

            # Import the PEAXACT module from the S_PACT namespace
            import S_PACT.PEAXACT as PEAXACT

            return PEAXACT  # Return the successfully imported module

        except FileNotFoundError as fnf_error:
            # Handle case where DLL file is missing
            cls.show_error_message(
                "DLL File Not Found",
                f"The appserver DLL file from PEAXACT (PeaxactAppServer.dll) was not found at {dll_path}. Please select a new DLL file.",
            )

            # Prompt user to select a replacement DLL file
            new_dll_path = cls.select_new_dll()

            # If user selected a new DLL (didn't cancel the dialog)
            if new_dll_path:
                # Update the configuration with the new DLL path
                with open(cls.config_file_path, "w") as config_file:
                    config["dll_path"] = new_dll_path
                    json.dump(
                        config, config_file, indent=4
                    )  # Pretty-print the JSON

                # Recursively try initialization again with the new path
                return cls.initialize()
            else:
                # User cancelled the file selection dialog
                raise RuntimeError("No DLL file selected for retry.")

        except json.JSONDecodeError:
            # Handle case where config file exists but contains invalid JSON
            print(
                "Error decoding JSON from config file, using fallback configuration."
            )
            config = (
                cls.fallback_config
            )  # Use the default configuration instead

            # Recursively try initialization again with fallback config
            return cls.initialize()

        except Exception as e:
            # Catch any other errors that might occur during initialization
            error_message = (
                f"Failed to add reference or import module. Error: {str(e)}\n\n"
                f"Please check if the DLL path in config.json is correct and that "
                f"you have the necessary permissions."
            )
            cls.show_error_message("CLR or Import Error", error_message)
            raise  # Re-raise the exception after showing the error message


# Main execution block
try:
    # Attempt to initialize the PEAXACT module
    PEAXACT = PeaxactInitializer.initialize()
    print("PEAXACT module successfully initialized.")
    # At this point, the PEAXACT module is ready to use

except Exception as e:
    # Catch any uncaught exceptions from the initialization process
    print(f"Initialization failed: {e}")
    # Application will likely not function correctly if initialization fails
