"""
This module contains the ApnealizerCsvParser class 
which is used to parse a CSV file from the Apnealizer software.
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


class ApnealizerCsvParser(DiveLogCsvParser):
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
            DiveLogFileNotFoundError: If file doesn't exist
            EmptyFileError: If file is empty
            DiveLogCsvInvalidHeaderError: If CSV headers are invalid
            InvalidTimeValueError: If time values are invalid
            InvalidDepthValueError: If depth values are invalid
        """
        try:
            with open(file_path, 'r') as csvfile:
                reader = csv.reader(csvfile)
                headers = next(reader, None)
                
                if not headers:
                    raise EmptyFileError("File is empty")
                
                # Check for expected headers (assuming time and depth columns)
                if len(headers) < 2 or "time" not in headers[0].lower() or "depth" not in headers[1].lower():
                    raise DiveLogCsvInvalidHeaderError("Invalid CSV headers")
                
                self._time_data = []
                self._depth_data = []
                
                for row in reader:
                    if len(row) < 2:
                        continue
                    
                    try:
                        time = float(row[0])
                        depth = float(row[1])
                    except ValueError as e:
                        if 'time' in str(e).lower():
                            raise InvalidTimeValueError(f"Invalid time value: {row[0]}")
                        else:
                            raise InvalidDepthValueError(f"Invalid depth value: {row[1]}")
                    
                    self._time_data.append(time)
                    self._depth_data.append(depth)
                    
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
