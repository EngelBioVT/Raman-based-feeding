from datetime import datetime  # For handling date and time objects
import json  # For reading and writing JSON configuration files
import os  # For file system operations like checking if files exist

from typing import (
    TypedDict,
)  # For providing type hints for dictionary structures

# Default path where the configuration file should be located
default_config_file_path = "./config.json"


class FallbackConfig(TypedDict):
    """
    TypedDict class that defines the structure and types for the configuration dictionary.
    This provides type checking and code completion in compatible IDEs.

    Attributes:
        dll_path (str): Path to the PEAXACT DLL file
        max_pump_rate (float): Maximum allowed pump rate in appropriate units
    """

    dll_path: str
    max_pump_rate: float


# Default configuration values to use when no config file exists
# or when the config file is invalid/corrupted
fallback_config: FallbackConfig = {
    "dll_path": (
        "C:/Program Files/S-PACT/PEAXACT 5/AppServer/NET4.5/PeaxactAppServer.dll"
    ),  # Default installation path for the PEAXACT DLL
    "max_pump_rate": 20.0,  # Default maximum pump rate (units: likely ml/min)
}


def open_config(
    config_file_path: str = default_config_file_path,
) -> FallbackConfig:
    """
    Opens and reads the configuration file, creating it with default values if it doesn't exist.

    Args:
        config_file_path (str): Path to the configuration file to load
                                (defaults to the value in default_config_file_path)

    Returns:
        FallbackConfig: Dictionary containing configuration values

    Note:
        - If the config file doesn't exist, creates one with fallback values
        - Silently assumes the JSON structure matches the FallbackConfig type
        - Doesn't handle JSON parsing errors (these would be caught by the caller)
    """
    # Check if the configuration file exists, if not, create it
    if not os.path.exists(config_file_path):
        with open(config_file_path, "w") as config_file:
            json.dump(
                fallback_config, config_file, indent=4
            )  # Write with pretty formatting
        print(f"Created fallback config file at {config_file_path}")
    else:
        print(f"Config file already exists at {config_file_path}")

    # Try to load and parse the configuration file
    with open(config_file_path, "r") as config_file:
        config = json.load(
            config_file
        )  # Parse the JSON into a Python dictionary
    return config


def date_to_str(date: datetime) -> str:
    """
    Converts a datetime object to a standardized string format.

    Args:
        date (datetime): The datetime object to format

    Returns:
        str: Formatted date string in "YYYY-MM-DD HH:MM:SS" format

    Note:
        This provides a consistent date formatting across the application
    """
    return date.strftime("%Y-%m-%d %H:%M:%S")
