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

    def __init__(self, selected_dive_idx: int = -1) -> None:
        self.__time_data: list[float] = []
        self.__depth_data: list[float] = []
        self.__margin_start_time = 2

        # Select the dive to be parsed (in case of multiple dives in FIT file)
        self.__selected_dive_idx = selected_dive_idx

    def convert_fit_epoch_to_datetime(self, fit_epoch: int) -> str:
        """
        A method to convert the epoch time in the FIT file to a human-readable datetime string.
        """
        epoch = fit_epoch + 631065600
        return datetime.fromtimestamp(epoch, timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S (GMT)"
        )

    def select_dive(self, dive_summary: list[dict[str, Union[int, float]]]) -> int:
        """
        A method to prompt the user to select a dive from the FIT file,
        if there are multiple dives in the file.
        """
        if len(dive_summary) == 1:
            return 0
        print("Multiple dives found in the FIT file. Please select a dive to import:\n")
        for idx, dive in enumerate(dive_summary):
            start_time = self.convert_fit_epoch_to_datetime(
                cast(int, dive.get("start_time"))
            )
            print(
                f"[{idx + 1}]: Dive {idx + 1}: Start Time: {start_time}, "
                f"Max Depth: {cast(float, dive.get('max_depth')):.1f}m, "
                f"Bottom Time: {cast(float, dive.get('bottom_time')):.1f}s"
            )
        try:
            selected_dive_idx = (
                int(
                    input(
                        f"\nEnter the dive number to import [1-{len(dive_summary)}]: "
                    )
                )
                - 1
            )
            print()
        except ValueError as e:
            raise DiveLogFitDiveNotFoundError(
                f"Invalid Dive: Please enter a number between 1 and {len(dive_summary)}"
            ) from e

        if selected_dive_idx >= len(dive_summary) or selected_dive_idx < 0:
            raise DiveLogFitDiveNotFoundError(
                f"Invalid Dive: Please enter a number between 1 and {len(dive_summary)}"
            )
        return selected_dive_idx

    def parse(self, file_path: str) ->None:
        """
        A method to parse a FIT file containing depth data.
        """
        try:
            stream = Stream.from_file(file_path)
            decoder = Decoder(stream)
            messages, errors = decoder.read()
        
            if errors:
                raise DiveLogFitInvalidFitFileError("Invalid FIT file format")
            
            if 'dive_summary' not in messages:
                raise DiveLogFitInvalidFitFileTypeError("FIT file does not contain dive data")
            
            dive_summaries = messages['dive_summary']
            if not dive_summaries:
                raise DiveLogFitDiveNotFoundError("No dives found in FIT file")
            
            # Select dive if multiple exist
            if self.__selected_dive_idx == -1:
                self.__selected_dive_idx = self.select_dive(dive_summaries)
            elif self.__selected_dive_idx >= len(dive_summaries):
                raise DiveLogFitDiveNotFoundError("Selected dive index out of range")
            
            # Get dive profile data
            if 'dive_gas' not in messages or 'record' not in messages:
                raise DiveLogFitInvalidFitFileError("FIT file missing required dive data")
            
            # Extract time and depth data from records
            records = messages['record']
            self.__time_data = []
            self.__depth_data = []
        
            start_time = dive_summaries[self.__selected_dive_idx]['start_time']
        
            for record in records:
                if 'timestamp' in record and 'depth' in record:
                    time_diff = record['timestamp'] - start_time
                    if time_diff >= -self.__margin_start_time:  # Include some margin before start
                        self.__time_data.append(time_diff)
                        self.__depth_data.append(record['depth'])
                    
            if not self.__time_data:
                raise DiveLogFitDiveNotFoundError("No valid dive profile data found")
            
        except FileNotFoundError as e:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}") from e
        except Exception as e:
            raise DiveLogFitInvalidFitFileError(f"Error parsing FIT file: {str(e)}") from e

    def get_time_data(self) -> list[float]:
        """
        Returns the time data parsed from the FIT file.
        Returns:
            The time data parsed from the FIT file.
        """
        return self.__time_data

    def get_depth_data(self) -> list[float]:
        """
        Returns the depth data parsed from the FIT file.
        Returns:
            The depth data parsed from the FIT file.
        """
        return self.__depth_data
