"""
Raman Analysis Module

This module provides functionality to interface with the PEAXACT Raman spectroscopy system
for analyzing biochemical samples. It uses the PEAXACT AppServer DLL for operations like
initializing analyzers, loading models, and performing spectral analysis on samples.

Dependencies:
- Python 3.x
- clr (Python for .NET), isntalled with "pythonnet"
- PEAXACT AppServer (via DLL)

Author: [Dominik Engel]
Date: [23.01.2025]
Version: 1.1
"""

from tkinter import messagebox

from .appserver import PEAXACT
from typing import TypedDict

# Analyzer, AnalyzerOptions, AnalysisType, Sample
# Define keys for accessing specific analysis results


class RamanResult(TypedDict):
    concentration: float
    SD: float


class RamanAnalysis:
    """
    A class to handle Raman spectroscopy analysis using the PEAXACT system.

    This class initializes the analyzer, loads models, and processes spectral data
    to return analysis results like glucose and malate concentrations.
    """

    analyzer = None
    analysis_type = None

    def initialize(self, model_path: str):
        """
        Initialize the PEAXACT analyzer with a specified model.

        Args:
            model_path (str): Path to the model file to be loaded for analysis.

        Raises:
            Exception: If no results are available from the model preview.
        """
        # Create a new analyzer with options.
        options = PEAXACT.AnalyzerOptions()
        # license_path = filedialog.askopenfilename(title="Select a license file",
        #    filetypes=[("LIC files", "*.lic"), ("All files", "*.*")]
        # )
        options.LicenseFilePath = None  # None for autodetection
        PEAXACT.Analyzer.DefaultOptions = options
        self.analyzer = PEAXACT.Analyzer()

        # Add one or more models to the analyzer.
        self.analyzer.AddModel(model_path)
        # self.analyzer.AddModel('C:\user\model2.pxm');
        # Define the analysis type.
        self.analysis_type = PEAXACT.AnalysisType.Auto
        # Optional: Preview names of analysis results.
        results = self.analyzer.PerformAnalysisPreview(self.analysis_type)
        # "results" is a sequence of hierarchically structured objects.
        # The first level of results corresponds to components (main results).
        # Each main result may have none to multiple levels of sub-results.
        if not results:
            messagebox.showerror(
                "Initialization Error",
                "The loaded model provides no results. Please check your model file.",
            )
            self.concentrations = []
            return []
        self.concentrations = [str(result.Name) for result in results]
        return [str(result.Name) for result in results]

    def get_concentrations(self):
        return self.concentrations

    def analyze(self, file: str) -> dict[str, RamanResult]:
        """
        Create a Sample object from the given spectral file path.

        Args:
            spectrum_path (str): Path to the spectral data file.

        Returns:
            Sample: An instance of the Sample class for analysis.
        """
        # Get the sample to analyze.
        result_dict: dict[str, RamanResult] = {}

        if not self.analyzer:
            print("Analyzer not initialized.")

        # Try to analyze the sample up to 3 times.
        for attempt in range(3):
            try:
                sample = self.create_sample(file)
                results = self.analyzer.PerformAnalysis(
                    self.analysis_type, sample
                )
                break  # Exit loop if analysis is successful
            except Exception as e:
                print(f"Analysis attempt {attempt + 1} failed:", e)
            finally:
                if (
                    attempt == 2
                ):  # If it's the last attempt, return empty result_dict
                    return result_dict

        for result in results:
            concentration = round(float(result.Value), 2)
            SD = 0.0
            for child in result.Children:
                if child.Name == "Uncertainty (95%)":
                    SD = round(float(child.Value), 2)

            result_data: RamanResult = {
                "concentration": concentration,
                "SD": SD,
            }
            result_dict[result.Name] = result_data

        print("RAMAN results:", result_dict)
        return result_dict

    def create_sample(self, spectrum_path_path: str) -> PEAXACT.Sample:
        # Here a .spc file is passed for the model to analyze
        return PEAXACT.Sample(spectrum_path_path)
