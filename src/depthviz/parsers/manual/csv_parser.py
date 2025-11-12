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
                csvfile.seek(0)  # Reset file pointer after checking
            
                reader = csv.DictReader(csvfile)
            
                # Check required headers exist
                if not all(header in reader.fieldnames for header in ['time', 'depth']):
                    raise DiveLogCsvInvalidHeaderError("CSV file must contain 'time' and 'depth' headers")
            
                time_data = []
                depth_data = []
            
                for row in reader:
                    try:
                        time = float(row['time'])
                    except ValueError:
                        raise InvalidTimeValueError(f"Invalid time value: {row['time']}")
                
                    try:
                        depth = float(row['depth'])
                    except ValueError:
                        raise InvalidDepthValueError(f"Invalid depth value: {row['depth']}")
                
                    time_data.append(time)
                    depth_data.append(depth)
            
                self.__time_data = time_data
                self.__depth_data = depth_data
            
        except FileNotFoundError:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}")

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
