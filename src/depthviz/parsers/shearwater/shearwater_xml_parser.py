"""
This module contains the ShearwaterXmlParser class 
which is used to parse a XML file from the Shearwater Cloud.
===============================================================================

Depth is not measured directly. Dive computers measure pressure, and convert this to depth 
based on an assumed density of water. Water density varies by type. 

The weight of salts dissolved in saltwater make it heavier than freshwater. 

If two dive computers are using different densities of water, 
then their displayed depths will differ.

The water type can be adjusted on the Shearwater Dive Computer. 

In the System Setup->Mode Setup menu, the Salinity setting can be set to Fresh, EN13319, or Salt.

The EN13319 (European CE standard for dive computers) value is between fresh and salt 
and is the default value. 
The EN13319 value corresponds to a 10m increase in depth for pressure increase of 1 bar.

The density value used for each setting is:

Fresh Water = 1000kg/m³
EN13319 = 1020 kg/m³
Salt Water = 1030 kg/m³

Reference: https://shearwater.com/pages/perdix-support
"""

import xml.etree.ElementTree as ET

from depthviz.parsers.generic.generic_divelog_parser import (
    DiveLogFileNotFoundError,
    InvalidTimeValueError,
    InvalidDepthValueError,
)

from depthviz.parsers.generic.xml.xml_parser import (
    DiveLogXmlParser,
    DiveLogXmlParserError,
    DiveLogXmlInvalidRootElementError,
    DiveLogXmlInvalidElementError,
    DiveLogXmlFileContentUnreadableError,
)

# Constants related to the hydrostatic pressure calculation
WATER_DENSITY_FRESH = 1000
WATER_DENSITY_EN13319 = 1019.7  # To be precise to the EN13319 standard
WATER_DENSITY_SALT = 1030
GRAVITY = 9.80665


class InvalidSurfacePressureValueError(DiveLogXmlParserError):
    """Exception raised for invalid surface pressure values."""


class ShearwaterXmlParser(DiveLogXmlParser):
    def __init__(self, salinity: str='en13319') -> None:
        super().__init__()
        self.__time_data = []
        self.__depth_data = []
        self.__start_surface_pressure = 0.0
        
        salinity = salinity.lower()
        if salinity == "fresh":
            self.__water_density = WATER_DENSITY_FRESH
        elif salinity == "en13319":
            self.__water_density = WATER_DENSITY_EN13319
        elif salinity == "salt":
            self.__water_density = WATER_DENSITY_SALT
        else:
            raise ValueError(f"Invalid salinity setting: {salinity}")

    def __get_dive_log(self, file_path: str) -> ET.Element:
        try:
            tree = ET.parse(file_path)
        except FileNotFoundError:
            raise DiveLogFileNotFoundError(f"File not found: {file_path}")
        except ET.ParseError:
            raise DiveLogXmlFileContentUnreadableError(f"File content unreadable: {file_path}")
        
        root = tree.getroot()
        if root.tag != 'dive':
            raise DiveLogXmlInvalidRootElementError(f"Expected root element 'dive', got '{root.tag}'")
        return root

    def __get_dive_log_records(self, dive_log: ET.Element) -> ET.Element:
        records = dive_log.find('records')
        if records is None:
            raise DiveLogXmlInvalidElementError("Could not find 'records' element")
        return records

    def __set_start_surface_pressure(self, dive_log: ET.Element) -> None:
        surface_pressure = dive_log.find('surfacepressure')
        if surface_pressure is None:
            raise DiveLogXmlInvalidElementError("Could not find 'surfacepressure' element")
        
        try:
            self.__start_surface_pressure = float(surface_pressure.text)
        except (ValueError, TypeError):
            raise InvalidSurfacePressureValueError(
                f"Invalid surface pressure value: {surface_pressure.text}"
            )

    def __find_depth_meter(self, mbar_pressure: float, water_density: float) -> float:
        # Convert millibars to Pascals (1 mbar = 100 Pa)
        pascals = mbar_pressure * 100
        # Calculate depth using hydrostatic pressure formula: P = ρgh
        # Where P is pressure, ρ is density, g is gravity, h is depth
        depth = pascals / (water_density * GRAVITY)
        return depth

    def __get_current_time(self, dive_log_record: ET.Element) -> float:
        time = dive_log_record.find('time')
        if time is None:
            raise DiveLogXmlInvalidElementError("Could not find 'time' element in record")
        
        try:
            return float(time.text)
        except (ValueError, TypeError):
            raise InvalidTimeValueError(f"Invalid time value: {time.text}")

    def __get_current_depth(self, dive_log_record: ET.Element) -> float:
        pressure = dive_log_record.find('pressure')
        if pressure is None:
            raise DiveLogXmlInvalidElementError("Could not find 'pressure' element in record")
        
        try:
            mbar_pressure = float(pressure.text)
            return self.__find_depth_meter(mbar_pressure - self.__start_surface_pressure, 
                                         self.__water_density)
        except (ValueError, TypeError):
            raise InvalidDepthValueError(f"Invalid pressure value: {pressure.text}")

    def parse(self, file_path: str) -> None:
        self.__time_data = []
        self.__depth_data = []
        
        dive_log = self.__get_dive_log(file_path)
        self.__set_start_surface_pressure(dive_log)
        records = self.__get_dive_log_records(dive_log)
        
        for record in records.findall('record'):
            try:
                time = self.__get_current_time(record)
                depth = self.__get_current_depth(record)
                self.__time_data.append(time)
                self.__depth_data.append(depth)
            except (DiveLogXmlInvalidElementError, 
                   InvalidTimeValueError, 
                   InvalidDepthValueError):
                continue

    def get_time_data(self) -> list[float]:
        return self.__time_data

    def get_depth_data(self) -> list[float]:
        return self.__depth_data
