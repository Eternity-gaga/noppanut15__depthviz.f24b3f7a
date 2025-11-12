"""
This module provides the command line interface for the depthviz package.
"""

import sys
import argparse
from depthviz._version import __version__
from depthviz.parsers.generic.generic_divelog_parser import (
    DiveLogParser,
    DiveLogParserError,
)
from depthviz.parsers.apnealizer.csv_parser import ApnealizerCsvParser
from depthviz.parsers.shearwater.shearwater_xml_parser import ShearwaterXmlParser
from depthviz.parsers.garmin.fit_parser import GarminFitParser
from depthviz.parsers.suunto.fit_parser import SuuntoFitParser
from depthviz.parsers.manual.csv_parser import ManualCsvParser
from depthviz.core import (
    DepthReportVideoCreator,
    DepthReportVideoCreatorError,
    DEFAULT_FONT,
)

# Banner for the command line interface
BANNER = """
     _,-._
    / \\_/ \\    d e p t h v i z
    >-(_)-<
    \\_/ \\_/    ~~~~~~~~~~~~~~~
      `-'
"""


class DepthvizApplication:
    """
    Class to handle the depthviz command line interface.
    """

    def __init__(self) -> None:
        """Initialize the application."""
        self.parser = None
        self.args = None

    def create_video(self, divelog_parser: DiveLogParser, output_path: str,
                    decimal_places: int, font: str, no_minus: bool=False, 
                    bg_color: str='black') -> int:
        """
        Create the depth overlay video.
        
        Args:
            divelog_parser: The dive log parser to use
            output_path: Path to save the video
            decimal_places: Number of decimal places to show
            font: Font to use for text
            no_minus: Whether to show negative signs
            bg_color: Background color
            
        Returns:
            Exit code (0 for success, 1 for error)
        """
        try:
            creator = DepthReportVideoCreator(
                divelog_parser=divelog_parser,
                output_path=output_path,
                decimal_places=decimal_places,
                font=font,
                no_minus=no_minus,
                bg_color=bg_color
            )
            creator.create()
            return 0
        except (DiveLogParserError, DepthReportVideoCreatorError) as e:
            print(f"Error creating video: {str(e)}", file=sys.stderr)
            return 1

    def is_user_input_valid(self, args: argparse.Namespace) -> bool:
        """
        Check if the user input is valid.
        
        Args:
            args: Parsed command line arguments
            
        Returns:
            True if input is valid, False otherwise
        """
        if not args.input_file:
            print("Error: Input file is required", file=sys.stderr)
            return False
        if not args.output_file:
            print("Error: Output file is required", file=sys.stderr)
            return False
        return True

    def main(self) -> int:
        """
        Main function for the depthviz command line interface.
        
        Returns:
            Exit code (0 for success, 1 for error)
        """
        print(BANNER)
        print(f"depthviz version {__version__}\n")

        # Set up argument parser
        parser = argparse.ArgumentParser(
            description="Create depth visualization videos from dive logs"
        )
        parser.add_argument(
            "-i", "--input-file",
            help="Input dive log file",
            required=True
        )
        parser.add_argument(
            "-o", "--output-file",
            help="Output video file",
            required=True
        )
        parser.add_argument(
            "-f", "--font",
            help=f"Font to use (default: {DEFAULT_FONT})",
            default=DEFAULT_FONT
        )
        parser.add_argument(
            "-d", "--decimal-places",
            help="Number of decimal places to show (default: 1)",
            type=int,
            default=1
        )
        parser.add_argument(
            "--no-minus",
            help="Don't show minus sign for negative values",
            action="store_true"
        )
        parser.add_argument(
            "--bg-color",
            help="Background color (default: black)",
            default="black"
        )
        parser.add_argument(
            "--format",
            help="Input file format (auto-detected if not specified)",
            choices=["auto", "apnealizer", "shearwater", "garmin", "suunto", "manual"],
            default="auto"
        )

        self.args = parser.parse_args()
        
        if not self.is_user_input_valid(self.args):
            return 1

        # Determine parser based on format or file extension
        parser = None
        try:
            if self.args.format == "apnealizer" or self.args.input_file.endswith(".csv"):
                parser = ApnealizerCsvParser(self.args.input_file)
            elif self.args.format == "shearwater" or self.args.input_file.endswith(".xml"):
                parser = ShearwaterXmlParser(self.args.input_file)
            elif self.args.format == "garmin" or self.args.input_file.endswith(".fit"):
                parser = GarminFitParser(self.args.input_file)
            elif self.args.format == "suunto" or self.args.input_file.endswith(".fit"):
                parser = SuuntoFitParser(self.args.input_file)
            elif self.args.format == "manual" or self.args.input_file.endswith(".csv"):
                parser = ManualCsvParser(self.args.input_file)
            else:
                print("Error: Could not determine file format", file=sys.stderr)
                return 1
        except DiveLogParserError as e:
            print(f"Error parsing dive log: {str(e)}", file=sys.stderr)
            return 1

        return self.create_video(
            parser,
            self.args.output_file,
            self.args.decimal_places,
            self.args.font,
            self.args.no_minus,
            self.args.bg_color
        )


def run() -> int:
    """
    Entry point for the depthviz command line interface.
    """
    app = DepthvizApplication()
    exit_code: int = app.main()
    return exit_code


if __name__ == "__main__":
    run()
