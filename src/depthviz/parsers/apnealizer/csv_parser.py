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
        self.__time_data: list[float] = []
        self.__depth_data: list[float] = []

    def parse(self, file_path: str) ->None:
        """
        Parses a CSV file containing depth data.
        Args:
            file_path: Path to the CSV file containing depth data.
        """
        try:
            with open(file_path, 'r') as csvfile:
                # Check if file is empty
                if not csvfile.read(1):
                    raise EmptyFileError("The file is empty")
                csvfile.seek(0)  # Reset file pointer
            
                reader = csv.DictReader(csvfile)
            
                # Check if required headers exist
                if 'Time' not in reader.fieldnames or 'Depth' not in reader.fieldnames:
                    raise DiveLogCsvInvalidHeaderError("CSV file is missing required headers (Time and/or Depth)")
            
                # Clear previous data
                self.__time_data = []
                self.__depth_data = []
            
                for row in reader:
                    try:
                        time = float(row['Time'])
                        depth = float(row['Depth'])
                    
                        # Validate values
                        if time < 0:
                            raise InvalidTimeValueError(f"Invalid time value: {time}")
                        if depth < 0:
                            raise InvalidDepthValueError(f"Invalid depth value: {depth}")
                    
                        self.__time_data.append(time)
                        self.__depth_data.append(depth)
                    
                    except ValueError as e:
                        raise InvalidTimeValueError(f"Invalid numeric value in row: {row}") from e
                    
        except FileNotFoundError as e:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}") from e

    def get_time_data(self) -> list[float]:
        """
        Returns the time data parsed from the CSV file.
        Returns:
            The time data parsed from the CSV file.
        """
        return self.__time_data

    def get_depth_data(self) -> list[float]:
        """
        Returns the depth data parsed from the CSV file.
        Returns:
            The depth data parsed from the CSV file.
        """
        return self.__depth_data
