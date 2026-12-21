#!/usr/bin/env python3
"""Helper utilities for coastal modeling workflows."""


def read_station_in(file_path: str, skip_lines: int = 2) -> tuple:
    """
    Reads the station.in file in the following format:

    1 1 1 1 1 1 1 1 1 !on (1)|off(0) flags for elev,air pressure,windx,windy,T,S,u,v,w,
    rest of tracers (expanded into subclasses of each module)
    3 !# of stations
    1 -81.871 26.648 0 !8725520
    2 -81.8075030 26.1317010 0 !8725110
    3 -81.808333 24.550833 0 !8724580

    and returns a list for each variable: index, lon, lat, z, and station name

    Parameters
    ----------
    file_path : str
        Path to the station.in file
    skip_lines : int
        Number of lines that will be skiped when reading the file.
        default = 2

    Returns
    -------
    tuple of lists
        Returns 5 lists: index,longitude,latitude,elevation,station

    Raises
    ------
    ValueError
        If a station line cannot be parsed.

    Notes
    -----
    - Fields may be separated by any whitespace (spaces or tabs).
    - The station name is the text after the ``!``, stripped of whitespace;
      it is an empty string if there is no ``!`` comment.
    """

    index, longitude, latitude, elevation, station = [], [], [], [], []
    with open(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    for n, line in enumerate(lines[skip_lines:], start=skip_lines + 1):
        if not line.strip():
            continue
        values, _, comment = line.partition('!')
        fields = values.split()
        try:
            index.append(int(fields[0]))
            longitude.append(float(fields[1]))
            latitude.append(float(fields[2]))
            elevation.append(float(fields[3]))
        except (IndexError, ValueError) as exc:
            raise ValueError(f"Please review your station.in. "
                             f"Failed to parse line {n}") from exc
        station.append(comment.strip())

    return index, longitude, latitude, elevation, station
