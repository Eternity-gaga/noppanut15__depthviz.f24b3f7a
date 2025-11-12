"""
This module contains the ManualCsvParser class 
which is used to parse a CSV file from the user's manual input.
"""

import csv
from depthviz.parsers.generic.generic_divelog_parser import (
    DiveLogFileNotFoundError,
    InvalidTimeValueError,
    InvalidDepthValueError,
    EmptyFileError,
)

from depthviz.parsers.generic.csv.csv_parser import (
    DiveLogCsvParser,
    DiveLogCsvInvalidHeaderError,
)


class ManualCsvParser(DiveLogCsvParser):
    """
    A class to parse a CSV file containing depth data.
    """

    def __init__(self) -> None:
        """Initialize the parser with empty data lists"""
        self._time_data = []
        self._depth_data = []

    def parse(self, file_path: str) -> None:
        """
        Parses a CSV file containing depth data.
        Args:
            file_path: Path to the CSV file containing depth data.
        Raises:
            DiveLogFileNotFoundError: If the file doesn't exist
            EmptyFileError: If the file is empty
            DiveLogCsvInvalidHeaderError: If headers are invalid
            InvalidTimeValueError: If time values are invalid
            InvalidDepthValueError: If depth values are invalid
        """
        try:
            with open(file_path, 'r') as csvfile:
                # Check if file is empty
                if not csvfile.read(1):
                    raise EmptyFileError("The CSV file is empty")
                csvfile.seek(0)  # Reset file pointer
                
                reader = csv.DictReader(csvfile)
                
                # Check required headers
                if not all(col in reader.fieldnames for col in ['time', 'depth']):
                    raise DiveLogCsvInvalidHeaderError("CSV must contain 'time' and 'depth' columns")
                
                # Parse and validate data
                time_data = []
                depth_data = []
                for row in reader:
                    try:
                        time = float(row['time'])
                        depth = float(row['depth'])
                    except ValueError as e:
                        if 'time' in str(e):
                            raise InvalidTimeValueError(f"Invalid time value: {row['time']}")
                        else:
                            raise InvalidDepthValueError(f"Invalid depth value: {row['depth']}")
                    
                    time_data.append(time)
                    depth_data.append(depth)
                
                self._time_data = time_data
                self._depth_data = depth_data
                
        except FileNotFoundError:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}")

    def get_time_data(self) -> list[float]:
        """
        Returns the time data parsed from the CSV file.
        Returns:
            The time data parsed from the CSV file.
        """
        return self._time_data

    def get_depth_data(self) -> list[float]:
        """
        Returns the depth data parsed from the CSV file.
        Returns:
            The depth data parsed from the CSV file.
        """
        return self._depth_data
