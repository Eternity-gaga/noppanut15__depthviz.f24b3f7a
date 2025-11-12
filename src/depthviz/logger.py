"""
This module contains the progress bar logger class for the DepthViz application.
"""

from proglog import TqdmProgressBarLogger


class DepthVizProgessBarLogger(TqdmProgressBarLogger):
    """
    Class to handle the progress bar logger for the DepthViz application,
    inheriting from TqdmProgressBarLogger.
    """

    def __init__(self, description: str, unit: str, color: str, ncols: int=70
        ) ->None:
        """Initialize the progress bar logger with custom settings"""
        super().__init__()
        self.description = description
        self.unit = unit
        self.color = color
        self.ncols = ncols

    def new_tqdm_bar(self, bar: str) ->None:
        """Create a new tqdm bar, possibly replacing an existing one."""
        self.bars[bar] = self.tqdm(
            bar=bar,
            desc=self.description,
            unit=self.unit,
            bar_format=f'{{l_bar}}{{bar}}| {{n_fmt}}/{self.unit}',
            ncols=self.ncols,
            colour=self.color
        )
