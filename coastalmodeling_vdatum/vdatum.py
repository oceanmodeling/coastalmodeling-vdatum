"""
This module provides functions for converting vertical datums.

Every conversion is a single PROJ pipeline:

1. ``vgridshift`` with the source datum grid (multiplier +1): source datum
   height -> ellipsoidal height in the source grid's reference frame.
2. An optional Helmert transformation between reference frames
   (see :mod:`coastalmodeling_vdatum._geoid_tr`).
3. ``vgridshift`` with the target datum grid (multiplier -1): ellipsoidal
   height in the target grid's reference frame -> target datum height.
"""
from typing import Union
import logging

import pyproj
import numpy as np

from coastalmodeling_vdatum import _geoid_tr, _path

_logger = logging.getLogger(__name__)

NAD83_2011 = "NAD83(2011)"
ITRF2014 = "ITRF2014"
ITRF2020 = "ITRF2020"

#: Supported datum -> (name of the grid constant in ``_path``, grid reference frame).
#: The grid is looked up in ``_path`` at call time, so overriding ``_path``
#: constants (e.g. for offline use) takes effect immediately.
DATUM_GRIDS = {
    "xgeoid20b": ("XGEOID20B", ITRF2014),
    "xgeoid25": ("XGEOID25", ITRF2020),
    "sgeoid2022": ("SGEOID2022", ITRF2020),
    "navd88": ("NAVD88_G2018", NAD83_2011),
    "mllw": ("MLLW_ITRF2020_2020", ITRF2020),
    "mlw": ("MLW_ITRF2020_2020", ITRF2020),
    "mhhw": ("MHHW_ITRF2020_2020", ITRF2020),
    "mhw": ("MHW_ITRF2020_2020", ITRF2020),
    "lmsl": ("LMSL_ITRF2020_2020", ITRF2020),
    "igld85": ("IGLD85_ITRF2020_2020", ITRF2020),
    "lwd": ("LWD_ITRF2020_2020", ITRF2020),
}

#: All supported vertical datums.
DATUMS = tuple(DATUM_GRIDS)

#: Tidal datums. Their grids do not overlap with the Great Lakes datums.
TIDAL_DATUMS = frozenset({"mllw", "mlw", "mhhw", "mhw", "lmsl"})

#: Great Lakes datums. Their grids do not overlap with the tidal datums.
GREAT_LAKES_DATUMS = frozenset({"igld85", "lwd"})

#: (source frame, target frame) -> PROJ pipeline steps of the Helmert transformation.
FRAME_TRANSFORMS = {
    (ITRF2014, ITRF2020): _geoid_tr.ITRF2014_to_ITRF2020,
    (ITRF2020, ITRF2014): _geoid_tr.ITRF2020_to_ITRF2014,
    (NAD83_2011, ITRF2020): _geoid_tr.NAD832011_2010_to_ITRF2020_2020,
    (ITRF2020, NAD83_2011): _geoid_tr.ITRF2020_2020_to_NAD832011_2010,
    (NAD83_2011, ITRF2014): _geoid_tr.NAD832011_to_ITRF2014,
    (ITRF2014, NAD83_2011): _geoid_tr.ITRF2014_to_NAD832011,
}

_DATUMS_TEXT = ", ".join(f"'{d}'" for d in DATUMS)


def _check_datum(name, role):
    if name not in DATUM_GRIDS:
        raise ValueError(f"{name!r} is not a valid {role} vertical datum. "
                         f"Please use one of the following: {_DATUMS_TEXT}")


def build_pipe(lat, lon, z, h_g, g_g, g_h, online,  # pylint: disable=too-many-arguments,too-many-positional-arguments
               epoch=None):
    """
    Builds and executes a pyproj pipeline for vertical datum transformation.

    This is a low-level function that constructs a PROJ pipeline string
    and uses it to transform coordinates.

    Parameters
    ----------
    lat : array_like
        Input latitudes.
    lon : array_like
        Input longitudes.
    z : array_like
        Input vertical values.
    h_g : str
        Path or URL to the height-to-geoid grid.
    g_g : str or None
        PROJ pipeline steps for the geoid-to-geoid (reference frame)
        transformation, or None if both grids share the same frame.
    g_h : str
        Path or URL to the geoid-to-height grid.
    online : bool
        If True, enables network access for pyproj; if False, disables it.
    epoch : float, optional
        Epoch for time-dependent transformations, by default None.

    Returns
    -------
    tuple
        A tuple containing the transformed latitudes, longitudes, and
        vertical values.
    """

    pipeline = "\n".join([
        "+proj=pipeline",
        "  +step +proj=axisswap +order=2,1",
        "  +step +proj=unitconvert +xy_in=deg +z_in=m +xy_out=rad +z_out=m",
        f"  +step +proj=vgridshift +grids={h_g} +multiplier=1",
        *([f"  {g_g}"] if g_g else []),
        f"  +step +proj=vgridshift +grids={g_h} +multiplier=-1",
        "  +step +proj=unitconvert +xy_in=rad +z_in=m +xy_out=deg +z_out=m",
        "  +step +proj=axisswap +order=2,1",
    ])

    pyproj.network.set_network_enabled(active=bool(online))

    transform = pyproj.Transformer.from_pipeline(pipeline).transform
    if epoch is None:
        return transform(lat, lon, z)

    if np.ndim(lat) == 0:
        t = float(epoch)
    else:
        t = np.full(np.shape(lat), epoch, dtype=float)
    clat, clon, cz, _ = transform(lat, lon, z, t)
    return clat, clon, cz


def inputs(vd_from, vd_to):
    """
    Selects the appropriate transformation grids and pipelines.

    Based on the source and target vertical datums, this function
    returns the paths to the required grid files and the geoid-to-geoid
    transformation pipeline string.

    Parameters
    ----------
    vd_from : str
        Source vertical datum.
    vd_to : str
        Target vertical datum.

    Returns
    -------
    tuple
        A tuple containing the height-to-geoid grid, the geoid-to-geoid
        pipeline (None if both grids share the same reference frame), and
        the geoid-to-height grid.

    Raises
    ------
    ValueError
        If a datum is not supported, or if a tidal datum is paired with a
        Great Lakes datum (their grids do not overlap).
    """
    _check_datum(vd_from, "source")
    _check_datum(vd_to, "target")

    if ({vd_from, vd_to} & TIDAL_DATUMS) and ({vd_from, vd_to} & GREAT_LAKES_DATUMS):
        raise ValueError(f"Conversion from {vd_from!r} to {vd_to!r} is not possible: "
                         "there is no overlap between the Great Lakes and the tidal datums.")

    grid_from, frame_from = DATUM_GRIDS[vd_from]
    grid_to, frame_to = DATUM_GRIDS[vd_to]

    h_g = getattr(_path, grid_from)
    g_g = None if frame_from == frame_to else FRAME_TRANSFORMS[(frame_from, frame_to)]
    g_h = getattr(_path, grid_to)

    return h_g, g_g, g_h


def convert(vd_from: str,  # pylint: disable=too-many-arguments,too-many-positional-arguments
            vd_to: str,
            lat: Union[int, float, list, np.ndarray],
            lon: Union[int, float, list, np.ndarray],
            z: Union[int, float, list, np.ndarray],
            epoch: float = None,
            online: bool = True) -> tuple:
    """Converts vertical datum.

    This is the main function for converting between vertical datums.
    It supports 'xgeoid20b', 'xgeoid25', 'sgeoid2022', 'navd88', 'mllw',
    'mlw', 'mhhw', 'mhw', 'lmsl', 'igld85', and 'lwd'.

    Parameters
    ----------
    vd_from : str
        Source vertical datum. One of: 'xgeoid20b', 'xgeoid25',
        'sgeoid2022', 'navd88', 'mllw', 'mlw', 'mhhw', 'mhw', 'lmsl',
        'igld85', 'lwd'.
    vd_to : str
        Target vertical datum. Same options as `vd_from`.
    lat : array_like
        Input latitudes.
    lon : array_like
        Input longitudes.
    z : array_like
        Input vertical values (positive up).
    epoch : float, optional
        Epoch for time-dependent transformations, by default None.
    online : bool, optional
        If True (default), enables network access for pyproj to fetch
        grid files. If False, disables it: grid files must be available
        locally (see `coastalmodeling_vdatum._path`).

    Returns
    -------
    tuple
        A tuple containing the transformed latitudes, longitudes, and
        vertical values, in that order.

    Raises
    ------
    ValueError
        If `vd_from` or `vd_to` are not valid datums, or if the conversion
        pairs a tidal datum with a Great Lakes datum.

    Notes
    -----
    - The size of lat, lon, and z must match.
    - Points outside the vertical datum conversion domain will be
      returned as `inf`.
    """
    _check_datum(vd_from, "source")
    _check_datum(vd_to, "target")

    if vd_from == vd_to:
        _logger.info("Identity datum conversion from %s to %s requested. "
                     "Returning input values.", vd_from, vd_to)
        return lat, lon, z

    h_g, g_g, g_h = inputs(vd_from, vd_to)
    return build_pipe(lat, lon, z, h_g, g_g, g_h, online, epoch=epoch)
