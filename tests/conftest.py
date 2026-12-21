"""Shared fixtures: tiny synthetic vertical grids so conversions run offline."""
import struct

import pytest

from coastalmodeling_vdatum import _path, vdatum

# Synthetic grid extent (around Mobile Bay, AL)
LAT0, LON0, NLAT, NLON, STEP = 29.0, -89.0, 21, 21, 0.1

#: Constant value (m) of the synthetic grid of each datum: all distinct.
GRID_VALUES = {datum: -30.0 + 0.25 * i for i, datum in enumerate(vdatum.DATUMS)}

#: A point well inside the synthetic grids.
LAT, LON = 30.197168, -87.842459


def write_gtx(path, value, *, lat0=LAT0, lon0=LON0, nlat=NLAT, nlon=NLON, step=STEP):
    """Write a constant-valued NOAA .gtx grid (big-endian, rows from the south)."""
    header = struct.pack(">ddddii", lat0, lon0, step, step, nlat, nlon)
    data = struct.pack(f">{nlat * nlon}f", *([value] * (nlat * nlon)))
    path.write_bytes(header + data)
    return str(path)


@pytest.fixture
def synthetic_grids(tmp_path, monkeypatch):
    """Point every datum grid in ``_path`` to a constant synthetic .gtx grid."""
    for datum, (attr, _frame) in vdatum.DATUM_GRIDS.items():
        monkeypatch.setattr(_path, attr, write_gtx(tmp_path / f"{datum}.gtx", GRID_VALUES[datum]))
    return dict(GRID_VALUES)


@pytest.fixture
def zero_grids(tmp_path, monkeypatch):
    """Point every datum grid in ``_path`` to a zero-valued synthetic .gtx grid."""
    zero = write_gtx(tmp_path / "zero.gtx", 0.0)
    for attr, _frame in vdatum.DATUM_GRIDS.values():
        monkeypatch.setattr(_path, attr, zero)
    return zero
