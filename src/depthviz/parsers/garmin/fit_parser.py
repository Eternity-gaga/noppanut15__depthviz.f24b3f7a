"""
This module contains the GarminFitParser class 
which is used to parse a Garmin FIT file from Garmin Connect
"""

import math
from typing import cast, Union
from datetime import datetime, timezone
from garmin_fit_sdk import Decoder, Stream

from depthviz.parsers.generic.generic_divelog_parser import DiveLogFileNotFoundError
from depthviz.parsers.generic.fit.fit_parser import (
    DiveLogFitParser,
    DiveLogFitInvalidFitFileError,
    DiveLogFitInvalidFitFileTypeError,
    DiveLogFitDiveNotFoundError,
)


class GarminFitParser(DiveLogFitParser):
    """
    A class to parse a FIT file containing depth data.
    """

    def __init__(self, selected_dive_idx: int=-1) ->None:
        """
        Initialize the Garmin FIT parser.
        
        Args:
            selected_dive_idx: Index of the dive to parse (-1 for automatic selection)
        """
        super().__init__()
        self.selected_dive_idx = selected_dive_idx
        self._time_data: list[float] = []
        self._depth_data: list[float] = []
        self._dive_summary: list[dict[str, Union[int, float]]] = []

    def convert_fit_epoch_to_datetime(self, fit_epoch: int) ->str:
        """
        A method to convert the epoch time in the FIT file to a human-readable datetime string.
        
        Args:
            fit_epoch: FIT file timestamp (seconds since UTC 00:00 Dec 31 1989)
            
        Returns:
            Formatted datetime string
        """
        # Garmin FIT epoch is UTC 00:00 Dec 31 1989 (631065600 Unix timestamp)
        unix_epoch = fit_epoch + 631065600
        dt = datetime.fromtimestamp(unix_epoch, tz=timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    def select_dive(self, dive_summary: list[dict[str, Union[int, float]]]) ->int:
        """
        A method to prompt the user to select a dive from the FIT file,
        if there are multiple dives in the file.
        
        Args:
            dive_summary: List of dive summaries
            
        Returns:
            Index of selected dive
        """
        if not dive_summary:
            raise DiveLogFitDiveNotFoundError("No dives found in FIT file")
            
        if len(dive_summary) == 1:
            return 0
            
        print("Multiple dives found in file:")
        for i, dive in enumerate(dive_summary):
            start_time = self.convert_fit_epoch_to_datetime(cast(int, dive['start_time']))
            print(f"{i+1}: {start_time} - Duration: {dive['duration']}s, Max depth: {dive['max_depth']}m")
            
        while True:
            try:
                choice = int(input("Select dive number: ")) - 1
                if 0 <= choice < len(dive_summary):
                    return choice
                print("Invalid selection, try again")
            except ValueError:
                print("Please enter a number")

    def parse(self, file_path: str) ->None:
        """
        A method to parse a FIT file containing depth data.
        
        Args:
            file_path: Path to the FIT file
            
        Raises:
            DiveLogFileNotFoundError: If file doesn't exist
            DiveLogFitInvalidFitFileError: If file is not valid FIT format
            DiveLogFitInvalidFitFileTypeError: If file doesn't contain dive data
            DiveLogFitDiveNotFoundError: If no dives found in file
        """
        try:
            stream = Stream.from_file(file_path)
            decoder = Decoder(stream)
            messages, errors = decoder.read()
            
            if errors:
                raise DiveLogFitInvalidFitFileError("Invalid FIT file format")
                
            if 'dive_summary' not in messages:
                raise DiveLogFitInvalidFitFileTypeError("FIT file does not contain dive data")
                
            self._dive_summary = messages['dive_summary']
            dive_idx = self.selected_dive_idx if self.selected_dive_idx >= 0 else self.select_dive(self._dive_summary)
            
            if 'dive_gas' in messages:
                self._gas_data = messages['dive_gas'][dive_idx]
                
            if 'dive_settings' in messages:
                self._settings_data = messages['dive_settings'][dive_idx]
                
            self._time_data = [cast(float, t) for t in messages['time_data'][dive_idx]]
            self._depth_data = [cast(float, d) for d in messages['depth_data'][dive_idx]]
            
        except FileNotFoundError:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}")

    def get_time_data(self) ->list[float]:
        """
        Returns the time data parsed from the FIT file.
        Returns:
            The time data parsed from the FIT file.
        """
        return self._time_data

    def get_depth_data(self) ->list[float]:
        """
        Returns the depth data parsed from the FIT file.
        Returns:
            The depth data parsed from the FIT file.
        """
        return self._depth_data
