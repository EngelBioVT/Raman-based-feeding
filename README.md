# Glucose Monitor with PID Control

## Overview

This Python application combines a graphical user interface (GUI) with Raman spectroscopy data analysis for glucose monitoring, employing a Proportional-Integral-Derivative (PID) controller for managing pump rates to control glucose levels.

## Table of Contents
1. [Overview](#overview)
2. [Setup](#setup)
3. [Dependencies](#dependencies)
4. [Usage](#usage)
5. [Code Structure](#code-structure)
6. [Classes](#classes)
7. [Running the Application](#running-the-application)

## Setup

### Prerequisites
- Python 3.x (compiled with 3.12)
- Tkinter (usually comes with Python on Windows)
- Matplotlib
- numpy (for matplotlib)
- A .NET runtime environment is required because the code uses `clr` to reference a .NET assembly for Raman analysis.
    - This is installed by the `PEAXACT` environment when the appserver is installed. The appserver dll needs to be accessible, defaults to "C:/Program Files/S-PACT/PEAXACT 5/AppServer/NET4.5/PeaxactAppServer.dll"

### Installation

1. Install Python Packages:
    ```sh
    pip install matplotlib numpy pythonnet
    ```
    - The `pythonnet` package installs `clr`, which is used to integrate the appserver functionalities.

2. .NET Assembly: Ensure that `PeaxactAppServer.dll` is accessible at the specified path in the code, or adjust the path accordingly.

3. Directory Setup: Create or locate directories for model files and spectral data files (.spc files).

## Dependencies
- Tkinter: For GUI creation.
- Matplotlib: For plotting data.
- PEAXACT AppServer: For Raman spectroscopy analysis (`PeaxactAppServer.dll`).

## Usage

1. Launch the Application: Run the script to start the GUI.

2. File Selection:
    - Click on "Select Model and Spectra files" to choose:
        - A `.pxm` model file for Raman analysis.
        - A directory containing `.spc` spectral data files.

3. Setting Parameters:
    - Adjust the target glucose level and PID parameters (P, I, D) in the GUI, then press 'Enter' or click 'Set' to apply the changes.
    - Set the feed pump settings, including the maximum pump rate.

4. Monitoring:
    - The application will automatically begin monitoring glucose levels from the selected spectral files, updating the display every 60 seconds.

5. Visualization: 
    - The latest glucose value, last update time, and calculated pump rate are displayed.
    - A dual-axis plot shows glucose levels and pump rate over time.

## Code Structure

- `PIDController`: Manages the PID algorithm for glucose control.
- `DataMonitor`: Handles UI, data visualization, and interaction with `RamanAnalysis`.
- `MainApplication`: Ties the GUI together.
- `FileSelector`: Manages file selection and monitoring process.
- `RamanAnalysis`: Interfaces with the Raman spectroscopy software for analysis.

## Classes

### `PIDController`
- Implements PID control logic to adjust pump rate based on glucose level.

### `DataMonitor`
- Manages the GUI state, updates the plot, and interfaces with `RamanAnalysis` for glucose readings.

### `MainApplication`
- Creates and manages the main Tkinter window.

### `FileSelector`
- Handles file and directory selection, manages the monitoring loop, and ensures files are processed in order.

### `RamanAnalysis`
- Wrapper for the PEAXACT Raman analysis system, processes .spc files to extract glucose concentration.

## Running the Application

- Simply execute the Python script:
    ```sh
    python glucose_monitor.py
    ```
- Follow the prompts in the GUI to select files and start monitoring.
- Adjust the feed pump settings as needed, including setting the maximum pump rate.



## Building .exe
    `pyinstaller --icon=fav.ico glucose_monitor.py`
