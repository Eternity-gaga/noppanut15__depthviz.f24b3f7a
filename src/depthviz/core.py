"""
Module to create a video that reports the depth in meters from an array input.
"""

import os.path
from typing import Tuple, cast
from moviepy import TextClip, VideoClip, concatenate_videoclips
from tqdm import tqdm
from depthviz.logger import DepthVizProgessBarLogger
from depthviz.optimizer.linear_interpolation import (
    LinearInterpolationDepth,
    LinearInterpolationDepthError,
)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FONT = os.path.abspath(
    os.path.join(BASE_DIR, "assets/fonts/Open_Sans/static/OpenSans-Bold.ttf")
)


class DepthReportVideoCreatorError(Exception):
    """Base class for exceptions in this module."""


class VideoNotRenderError(DepthReportVideoCreatorError):
    """Exception raised for video not rendered errors."""


class VideoFormatError(DepthReportVideoCreatorError):
    """Exception raised for invalid video format errors."""


class DepthReportVideoCreator:
    """
    Class to create a video that reports the depth in meters from an array input.
    """

    def __init__(self, font: str=DEFAULT_FONT, fontsize: int=100, interline:
        int=-20, color: str='white', bg_color: str='black', stroke_color:
        str='black', stroke_width: int=2, align: str='center', size: Tuple[
        int, int]=(640, 360), fps: int=25):
        """Initialize the video creator with styling parameters"""
        self.font = font
        self.fontsize = fontsize
        self.interline = interline
        self.color = color
        self.bg_color = bg_color
        self.stroke_color = stroke_color
        self.stroke_width = stroke_width
        self.align = align
        self.size = size
        self.fps = fps
        self.video = None
        self.__font_validate()
        self.__bg_color_validate()

    def __clip_duration_in_seconds(self, current_pos: int, time_data: list[
        float]) ->float:
        """
        Returns the total duration of the video in seconds.

        Args:
            current_pos: The current position in the array.
            time_data: An array of time values in seconds.

        Returns:
            The total duration of the video in seconds.
        """
        if current_pos == len(time_data) - 1:
            return 0
        return time_data[current_pos + 1] - time_data[current_pos]

    def render_depth_report_video(self, time_data: list[float], depth_data:
        list[float], decimal_places: int=0, minus_sign: bool=True) ->None:
        """
        Creates a video that reports the depth in meters from an array input.

        Args:
            time_data: An array of time values in seconds.
            depth_data: An array of depth values in meters.
            decimal_places: The number of decimal places to round the depth values to.
            minus_sign: A boolean value to determine if the minus sign should be displayed.
        """
        if len(time_data) != len(depth_data):
            raise DepthReportVideoCreatorError("Time and depth arrays must be the same length")
            
        clips = []
        for i in tqdm(range(len(depth_data)), desc="Creating depth report video"):
            depth = round(depth_data[i], decimal_places)
            text = f"{'-' if minus_sign and depth < 0 else ''}{abs(depth)}m"
            clip = TextClip(
                text,
                fontsize=self.fontsize,
                color=self.color,
                font=self.font,
                stroke_color=self.stroke_color,
                stroke_width=self.stroke_width,
                size=self.size,
                bg_color=self.bg_color,
                align=self.align
            )
            duration = self.__clip_duration_in_seconds(i, time_data)
            if duration > 0:
                clip = clip.set_duration(duration)
                clips.append(clip)
        
        if not clips:
            raise VideoNotRenderError("No valid clips were created")
            
        self.video = concatenate_videoclips(clips, method="compose")

    def save(self, path: str) ->None:
        """
        Saves the video to a file.

        Args:
            path: The path to save the video (expected file format: .mp4).
        """
        if not path.lower().endswith('.mp4'):
            raise VideoFormatError("Only MP4 format is supported")
        if not self.video:
            raise VideoNotRenderError("Video has not been rendered yet")
        self.video.write_videofile(path, fps=self.fps)

    def get_video(self) ->VideoClip:
        """
        Returns the processed video.

        Returns:
            The processed video.
        """
        if not self.video:
            raise VideoNotRenderError("Video has not been rendered yet")
        return self.video

    def __font_validate(self) ->None:
        """
        Validates the font file.
        """
        if not os.path.isfile(self.font):
            raise DepthReportVideoCreatorError(f"Font file not found: {self.font}")

    def __bg_color_validate(self) ->None:
        """
        Validates the background color.
        """
        if not isinstance(self.bg_color, str):
            raise DepthReportVideoCreatorError("Background color must be a string")
