"""
This module contains the DiveLogFitParser base class 
which is used to parse a FIT file containing depth data.
"""

from abc import abstractmethod
from depthviz.parsers.generic.generic_divelog_parser import (
    DiveLogParser,
    DiveLogParserError,
)


class DiveLogFitParserError(DiveLogParserError):
    """Base class for exceptions in this module."""


class DiveLogFitInvalidFitFileError(DiveLogFitParserError):
    """Exception raised for errors related to invalid FIT files."""


class DiveLogFitInvalidFitFileTypeError(DiveLogFitParserError):
    """Exception raised for errors related to invalid FIT file types."""


class DiveLogFitDiveNotFoundError(DiveLogFitParserError):
    """Exception raised when a dive is not found in the FIT file."""


class DiveLogFitParser(DiveLogParser):
    """
    A class to parse a FIT file containing depth data.
    """

    def parse(self, file_path: str) -> None:
        pass

    def get_time_data(self) -> list[float]:
        pass

    def get_depth_data(self) -> list[float]:
        pass
