from datetime import datetime  # For handling date and time objects
import os  # For file system operations like path joining and directory creation


class DataLogger:
    """
    A class that handles writing data to tab-separated CSV files.

    This class provides functionality to:
    - Create a CSV file with predefined headers
    - Write rows of data to the file
    - Ensure the target directory exists
    - Access the data file using the system's default application

    The CSV is created with tab-separation ('\t') rather than commas,
    which can be useful for scientific data that might contain commas.
    """

    def __init__(self, directory_path: str, filename: str, headers: list[str]):
        """
        Initialize the DataLogger with a directory path, filename, and headers.

        Args:
            directory_path: Path to the directory where the CSV will be created
            filename: Name of the CSV file to write to
            headers: List of column headers for the CSV

        Note:
            - Creates the directory if it doesn't exist
            - Creates a new file and writes headers immediately
            - Overwrites any existing file with the same name
        """
        self.file_path = os.path.join(
            directory_path, filename
        )  # Combine dir and filename
        self.headers = headers  # Store headers for validation when writing data

        # Ensure the directory exists, creating it if necessary
        os.makedirs(directory_path, exist_ok=True)

        # Write headers to the file, overwriting any existing file
        with open(self.file_path, "w", newline="") as file:
            file.write(
                "\t".join(headers) + "\n"
            )  # Tab-delimited headers with newline

    def write(self, row: list[datetime | str | float]):
        """
        Write a single row of data to the CSV file.

        Args:
            row: List of values to write as a row, must match headers length
                 Values can be datetime objects, strings or floats

        Returns:
            None

        Note:
            - Validates that the data length matches the headers length
            - Automatically converts all values to strings
            - Appends to the existing file
            - Values are tab-separated
        """
        # Validate that the number of values matches the number of headers
        if len(row) != len(self.headers):
            print(
                f"Data length ({len(row)}) does not match headers length ({len(self.headers) - 1})"
            )
            return  # Exit the method without writing if lengths don't match

        # Append the data to the file
        with open(self.file_path, "a", newline="") as file:
            # Convert all values to strings and join with tabs
            file.write("\t".join(map(str, row)) + "\n")

    def open_data_folder(self):
        """
        Opens the data file using the system's default application.

        This provides a convenient way for users to access the data file
        directly from the application.

        Note:
            Uses os.startfile which is Windows-specific. For cross-platform
            compatibility, this would need modification.
        """
        # Open the file using the default associated application
        os.startfile(self.file_path, "open")
