"""
This module contains the SuuntoFitParser class 
which is used to parse a Suunto FIT file from Suunto App
"""

from typing import cast, Union, Any
from datetime import datetime, timezone
from garmin_fit_sdk import Decoder, Stream

from depthviz.parsers.generic.generic_divelog_parser import DiveLogFileNotFoundError
from depthviz.parsers.generic.fit.fit_parser import (
    DiveLogFitParser,
    DiveLogFitInvalidFitFileError,
    DiveLogFitInvalidFitFileTypeError,
    DiveLogFitDiveNotFoundError,
)

# Constants
CUT_OFF_DEPTH = 1.5  # The depth which the dive is considered to have started or ended
LOWEST_MAX_DEPTH = 3  # The minimum depth for a dive to be considered valid


class SuuntoFitParser(DiveLogFitParser):
    """
    A class to parse a FIT file containing depth data.
    """

    def __init__(self, selected_dive_idx: int = -1) -> None:
        self.__time_data: list[float] = []
        self.__depth_data: list[float] = []

        # Select the dive to be parsed (in case of multiple dives in FIT file)
        self.__selected_dive_idx = selected_dive_idx

        # Internal variables for extracting dive logs
        self.__current_dive: dict[str, Any] = {}
        self.__descended: bool = False
        self.__ascended: bool = False

    def __reset_dive_state(self) -> None:
        """
        A method to reset the internal state of the dive extraction process.
        This is used to reset the state when a new dive is detected.
        """
        self.__current_dive = {}
        self.__descended = False
        self.__ascended = False

    def convert_fit_epoch_to_datetime(self, fit_epoch: int) -> str:
        """
        A method to convert the epoch time in the FIT file to a human-readable datetime string.
        """
        epoch = fit_epoch + 631065600
        return datetime.fromtimestamp(epoch, timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S (GMT)"
        )

    def select_dive(
        self, dive_summary: list[dict[str, Union[int, float, object]]]
    ) -> int:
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

    def parse(self, file_path: str) -> None:
        """
        A method to parse a Suunto FIT file containing depth data.
        """
        messages = self.__read_fit_file(file_path)
        self.__validate_fit_file(messages, file_path)
        dive_summary = self.__extract_dive_logs(messages)
        self.__parse_selected_dive(dive_summary)

    def __read_fit_file(self, file_path: str) -> dict[str, Any]:
        """
        A method to read the FIT file and extract the messages from it.
        """
        try:
            stream = Stream.from_file(file_path)
            decoder = Decoder(stream)
            messages, errors = decoder.read(convert_datetimes_to_dates=False)
            if errors:
                raise errors[0]
            return cast(dict[str, Any], messages)
        except RuntimeError as e:
            raise DiveLogFitInvalidFitFileError(f"Invalid FIT file: {file_path}") from e
        except FileNotFoundError as e:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}") from e

    def __validate_fit_file(self, messages: dict[str, Any], file_path: str) -> None:
        """
        A method to validate the FIT file by checking the FIT type and manufacturer.
        """
        try:
            file_id_mesgs = messages.get("file_id_mesgs", [])
            file_type = file_id_mesgs[0].get("type")
            manufacturer = file_id_mesgs[0].get("manufacturer")
        except (TypeError, IndexError) as e:
            raise DiveLogFitInvalidFitFileError(
                f"Invalid FIT file: {file_path}, cannot identify FIT type and manufacturer."
            ) from e

        if file_type != "activity":
            raise DiveLogFitInvalidFitFileTypeError(
                f"Invalid FIT file type: You must import 'activity', not '{file_type}'"
            )

        if manufacturer != "suunto":
            raise DiveLogFitInvalidFitFileTypeError(
                f"Invalid FIT file: You must import Suunto Dive Computer data, not '{manufacturer}'"
            )

    def __extract_dive_logs(self, messages: dict[str, Any]) ->list[dict[str,
        Union[int, float, object]]]:
        """
        A method to extract the dive logs from the records in the FIT file.
        """
        dive_summaries: list[dict[str, Union[int, float, object]]] = []
        records = messages.get("record_mesgs", [])
    
        for record in records:
            depth = record.get("depth", 0.0)
            timestamp = record.get("timestamp")
        
            # Check if we've descended below cut-off depth
            if not self.__descended and depth > CUT_OFF_DEPTH:
                self.__descended = True
                self.__current_dive["start_time"] = timestamp
                self.__current_dive["raw_data"] = [record]
                self.__current_dive["max_depth"] = depth
        
            # If we're in a dive
            elif self.__descended and not self.__ascended:
                self.__current_dive["raw_data"].append(record)
                if depth > self.__current_dive["max_depth"]:
                    self.__current_dive["max_depth"] = depth
            
                # Check if we've ascended back above cut-off depth
                if depth < CUT_OFF_DEPTH:
                    self.__ascended = True
        
            # If we've completed a dive
            elif self.__descended and self.__ascended:
                # Only add the dive if it meets minimum depth requirements
                if self.__current_dive["max_depth"] >= LOWEST_MAX_DEPTH:
                    # Calculate bottom time (last timestamp - start timestamp)
                    self.__current_dive["bottom_time"] = (
                        self.__current_dive["raw_data"][-1]["timestamp"] - 
                        self.__current_dive["start_time"]
                    )
                    dive_summaries.append(self.__current_dive)
            
                self.__reset_dive_state()
    
        # Handle case where dive is still in progress at end of records
        if self.__descended and not self.__ascended and self.__current_dive.get("max_depth", 0) >= LOWEST_MAX_DEPTH:
            self.__current_dive["bottom_time"] = (
                self.__current_dive["raw_data"][-1]["timestamp"] - 
                self.__current_dive["start_time"]
            )
            dive_summaries.append(self.__current_dive)
            self.__reset_dive_state()
    
        if not dive_summaries:
            raise DiveLogFitDiveNotFoundError("No valid dives found in the FIT file")
    
        return dive_summaries

    def __parse_selected_dive(self, dive_summary: list[dict[str, Any]]) -> None:
        """
        A method to parse the selected dive from the dive summary
        and save them as time and depth data.
        """
        # A prompt to select the dive if there are multiple dives in the FIT file
        if self.__selected_dive_idx == -1:
            self.__selected_dive_idx = self.select_dive(dive_summary)

        # Parse the depth data for the selected dive
        records = dive_summary[self.__selected_dive_idx].get("raw_data", [])
        first_timestamp = None
        for record in records:
            timestamp = record.get("timestamp")
            if first_timestamp is None:
                first_timestamp = timestamp
            time = float(timestamp - first_timestamp)
            depth = record.get("depth")
            self.__time_data.append(time)
            self.__depth_data.append(depth)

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
