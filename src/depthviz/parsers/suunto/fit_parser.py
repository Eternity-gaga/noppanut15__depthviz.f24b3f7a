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

    def __init__(self, selected_dive_idx: int=-1) ->None:
        """Initialize the parser with optional dive index selection"""
        super().__init__()
        self.selected_dive_idx = selected_dive_idx
        self.time_data: list[float] = []
        self.depth_data: list[float] = []
        self.__reset_dive_state()

    def __reset_dive_state(self) ->None:
        """Reset internal dive state variables"""
        self.current_dive_start_time: float = 0.0
        self.current_dive_end_time: float = 0.0
        self.current_dive_max_depth: float = 0.0
        self.in_dive: bool = False

    def convert_fit_epoch_to_datetime(self, fit_epoch: int) ->str:
        """Convert FIT epoch time to ISO format datetime string"""
        return datetime.fromtimestamp(fit_epoch + 631065600, timezone.utc).isoformat()

    def select_dive(self, dive_summary: list[dict[str, Union[int, float, object]]]) ->int:
        """Prompt user to select a dive if multiple exist"""
        if len(dive_summary) == 1:
            return 0
        if self.selected_dive_idx >= 0 and self.selected_dive_idx < len(dive_summary):
            return self.selected_dive_idx
        
        print("Multiple dives found in file:")
        for i, dive in enumerate(dive_summary):
            print(f"{i+1}. Start: {dive['start_time']}, Max Depth: {dive['max_depth']}m")
        
        while True:
            try:
                choice = int(input("Select dive number: ")) - 1
                if 0 <= choice < len(dive_summary):
                    return choice
                print("Invalid selection")
            except ValueError:
                print("Please enter a number")

    def parse(self, file_path: str) ->None:
        """Parse the FIT file and extract dive data"""
        messages = self.__read_fit_file(file_path)
        self.__validate_fit_file(messages, file_path)
        dive_summary = self.__extract_dive_logs(messages)
        if not dive_summary:
            raise DiveLogFitDiveNotFoundError(f"No valid dives found in {file_path}")
        selected_idx = self.select_dive(dive_summary)
        self.__parse_selected_dive([dive_summary[selected_idx]])

    def __read_fit_file(self, file_path: str) ->dict[str, Any]:
        """Read and decode FIT file using Garmin SDK"""
        try:
            stream = Stream.from_file(file_path)
            decoder = Decoder(stream)
            messages, errors = decoder.read()
            if errors:
                raise DiveLogFitInvalidFitFileError(f"Error reading FIT file: {errors}")
            return messages
        except Exception as e:
            raise DiveLogFileNotFoundError(f"Error reading file {file_path}: {str(e)}")

    def __validate_fit_file(self, messages: dict[str, Any], file_path: str) ->None:
        """Validate FIT file is from Suunto and contains dive data"""
        if 'file_id' not in messages:
            raise DiveLogFitInvalidFitFileError(f"Invalid FIT file: {file_path}")
        
        file_id = messages['file_id'][0]
        if file_id.get('type') != 'dive':
            raise DiveLogFitInvalidFitFileTypeError(f"File is not a dive FIT file: {file_path}")
        
        if file_id.get('manufacturer') != 'suunto':
            raise DiveLogFitInvalidFitFileError(f"File is not from Suunto: {file_path}")

    def __extract_dive_logs(self, messages: dict[str, Any]) ->list[dict[str, Union[int, float, object]]]:
        """Extract dive logs from FIT messages"""
        dive_summaries = []
        
        if 'dive_summary' in messages:
            for summary in messages['dive_summary']:
                if summary.get('max_depth', 0) >= LOWEST_MAX_DEPTH:
                    dive_summaries.append({
                        'start_time': self.convert_fit_epoch_to_datetime(summary['timestamp']),
                        'max_depth': summary['max_depth'],
                        'data': summary
                    })
        
        return dive_summaries

    def __parse_selected_dive(self, dive_summary: list[dict[str, Any]]) ->None:
        """Parse the selected dive's time and depth data"""
        self.time_data = []
        self.depth_data = []
        
        for dive in dive_summary:
            if 'dive_gas' in dive['data']:
                # Process dive gas information if needed
                pass
            
            # Add time and depth data points
            if 'time_data' in dive['data'] and 'depth_data' in dive['data']:
                self.time_data = dive['data']['time_data']
                self.depth_data = dive['data']['depth_data']

    def get_time_data(self) ->list[float]:
        """Get parsed time data"""
        return self.time_data

    def get_depth_data(self) ->list[float]:
        """Get parsed depth data"""
        return self.depth_data
