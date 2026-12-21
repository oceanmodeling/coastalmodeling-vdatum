"""Simple tests for tidal datum conversions against vdatum online.

The 'result' in each of the tests below was taken from
    https://vdatum.noaa.gov/vdatumweb/
specifying height = 0.0 in the source datum at the specified lat,lon.

The online results are to 3 decimal places (in meters), so the tolerance
is intended to be equivalent.

These tests need network access (run ``pytest -m "not online"`` to skip them).
"""

import numpy
import pytest

from coastalmodeling_vdatum import vdatum

pytestmark = pytest.mark.online


@pytest.mark.parametrize("vfrom, vto, lat, lon, result", [
    ('lmsl', 'mlw', 30.197168, -87.842459, 0.183),
    ('lmsl', 'mllw', 30.197168, -87.842459, 0.198),
    ('lmsl', 'mhw', 30.197168, -87.842459, -0.187),
    ('lmsl', 'lmsl', 30.197168, -87.842459, 0.0)
])
def test_online_vdatum_conversion(vfrom, vto, lat, lon, result):
    tol = 0.0005 # meters
    zs = 0.0
    _, _, zd = vdatum.convert(vfrom, vto, lat, lon, zs, online=True, epoch=None)
    assert numpy.abs(zd - result) <= tol, \
        f"Converting from {vfrom} to {vto} at lat {lat}, lon{lon}; expected {result}, got {zd}"


@pytest.mark.parametrize("vfrom, vto", [
    ("navd88", "mllw"), ("xgeoid20b", "lmsl"), ("sgeoid2022", "mhhw"), ("navd88", "sgeoid2022"),
])
def test_online_round_trip(vfrom, vto):
    lat, lon, z = 30.197168, -87.842459, 1.0
    _, _, cz = vdatum.convert(vfrom, vto, lat, lon, z, online=True)
    _, _, bz = vdatum.convert(vto, vfrom, lat, lon, cz, online=True)
    assert numpy.isfinite(cz)
    assert bz == pytest.approx(z, abs=1e-4)


@pytest.mark.parametrize("vfrom, vto", [
    ("xgeoid25", "mllw"), ("navd88", "xgeoid25"), ("xgeoid25", "xgeoid20b"),
    ("xgeoid25", "sgeoid2022"),
])
def test_online_xgeoid25_round_trip(vfrom, vto):
    lat, lon, z = 30.197168, -87.842459, 1.0
    _, _, cz = vdatum.convert(vfrom, vto, lat, lon, z, online=True)
    _, _, bz = vdatum.convert(vto, vfrom, lat, lon, cz, online=True)
    assert numpy.isfinite(cz)
    assert bz == pytest.approx(z, abs=1e-4)


def test_online_xgeoid25_grid_values(monkeypatch, tmp_path):
    """The S3 xGEOID25 grid must reproduce the original NGS geoid heights."""
    from tests.conftest import write_gtx  # pylint: disable=import-outside-toplevel
    from tests.test_offline_vdatum import XGEOID25_REFERENCE  # pylint: disable=import-outside-toplevel
    from coastalmodeling_vdatum import _path  # pylint: disable=import-outside-toplevel
    world_zero = write_gtx(tmp_path / "world_zero.gtx", 0.0, lat0=-90.0, lon0=-180.0,
                           nlat=181, nlon=361, step=1.0)
    monkeypatch.setattr(_path, "SGEOID2022", world_zero)
    lat, lon, ref = (numpy.array(c) for c in zip(*XGEOID25_REFERENCE))
    _, _, cz = vdatum.convert("sgeoid2022", "xgeoid25", lat, lon, numpy.zeros_like(lat),
                              online=True)
    numpy.testing.assert_allclose(-cz, ref, atol=5e-4)
