"""Offline tests for vertical datum conversions, using synthetic grids (no network)."""
import itertools
import os

import numpy
import pytest

from coastalmodeling_vdatum import _geoid_tr, _path, vdatum
from tests.conftest import LAT, LON, write_gtx

ALL_PAIRS = list(itertools.permutations(vdatum.DATUMS, 2))


def _is_tidal_great_lakes(vfrom, vto):
    pair = {vfrom, vto}
    return bool(pair & vdatum.TIDAL_DATUMS) and bool(pair & vdatum.GREAT_LAKES_DATUMS)


SUPPORTED_PAIRS = [p for p in ALL_PAIRS if not _is_tidal_great_lakes(*p)]
UNSUPPORTED_PAIRS = [p for p in ALL_PAIRS if _is_tidal_great_lakes(*p)]


# ---------------------------------------------------------------- inputs()

@pytest.mark.parametrize("vfrom, vto", SUPPORTED_PAIRS)
def test_inputs_selects_grids_and_frame_transform(vfrom, vto):
    h_g, g_g, g_h = vdatum.inputs(vfrom, vto)
    grid_from, frame_from = vdatum.DATUM_GRIDS[vfrom]
    grid_to, frame_to = vdatum.DATUM_GRIDS[vto]
    assert h_g == getattr(_path, grid_from)
    assert g_h == getattr(_path, grid_to)
    if frame_from == frame_to:
        assert g_g is None
    else:
        assert g_g == vdatum.FRAME_TRANSFORMS[(frame_from, frame_to)]


@pytest.mark.parametrize("vfrom, vto, expected", [
    ("xgeoid20b", "mllw", _geoid_tr.ITRF2014_to_ITRF2020),
    ("mllw", "xgeoid20b", _geoid_tr.ITRF2020_to_ITRF2014),
    ("navd88", "lmsl", _geoid_tr.NAD832011_2010_to_ITRF2020_2020),
    ("lmsl", "navd88", _geoid_tr.ITRF2020_2020_to_NAD832011_2010),
    ("navd88", "xgeoid20b", _geoid_tr.NAD832011_to_ITRF2014),
    ("xgeoid20b", "navd88", _geoid_tr.ITRF2014_to_NAD832011),
    ("navd88", "xgeoid25", _geoid_tr.NAD832011_2010_to_ITRF2020_2020),
    ("xgeoid25", "xgeoid20b", _geoid_tr.ITRF2020_to_ITRF2014),
    ("sgeoid2022", "navd88", _geoid_tr.ITRF2020_2020_to_NAD832011_2010),
    ("xgeoid25", "mllw", None),
    ("sgeoid2022", "lmsl", None),
    ("xgeoid25", "sgeoid2022", None),
    ("igld85", "lwd", None),
    ("mhhw", "mllw", None),
])
def test_inputs_known_frame_transforms(vfrom, vto, expected):
    assert vdatum.inputs(vfrom, vto)[1] == expected


def test_inputs_uses_overridden_paths(monkeypatch):
    monkeypatch.setattr(_path, "XGEOID25", "/local/xGEOID25.tif")
    assert vdatum.inputs("xgeoid25", "lmsl")[0] == "/local/xGEOID25.tif"


@pytest.mark.parametrize("vfrom, vto", UNSUPPORTED_PAIRS)
def test_tidal_great_lakes_pairs_raise(vfrom, vto):
    with pytest.raises(ValueError, match="no overlap"):
        vdatum.inputs(vfrom, vto)
    with pytest.raises(ValueError, match="no overlap"):
        vdatum.convert(vfrom, vto, LAT, LON, 0.0)


@pytest.mark.parametrize("vfrom, vto", [
    ("bogus", "mllw"), ("mllw", "bogus"), ("bogus", "bogus"), ("MLLW", "lmsl"), (None, "lmsl"),
])
def test_invalid_datums_raise(vfrom, vto):
    with pytest.raises(ValueError, match="not a valid"):
        vdatum.convert(vfrom, vto, LAT, LON, 0.0)
    with pytest.raises(ValueError, match="not a valid"):
        vdatum.inputs(vfrom, vto)


# ---------------------------------------------------------------- convert()

@pytest.mark.parametrize("datum", vdatum.DATUMS)
def test_identity_returns_inputs(datum):
    z = numpy.array([1.0, 2.0])
    lat, lon, zout = vdatum.convert(datum, datum, [LAT, LAT], [LON, LON], z)
    assert lat == [LAT, LAT] and lon == [LON, LON] and zout is z


@pytest.mark.parametrize("vfrom, vto", [
    p for p in SUPPORTED_PAIRS if vdatum.DATUM_GRIDS[p[0]][1] == vdatum.DATUM_GRIDS[p[1]][1]
])
def test_same_frame_is_grid_difference(synthetic_grids, vfrom, vto):
    z = 1.5
    clat, clon, cz = vdatum.convert(vfrom, vto, LAT, LON, z, online=False)
    expected = z + synthetic_grids[vfrom] - synthetic_grids[vto]
    assert cz == pytest.approx(expected, abs=1e-6)
    assert clat == pytest.approx(LAT) and clon == pytest.approx(LON)


@pytest.mark.parametrize("vfrom, vto", SUPPORTED_PAIRS)
def test_round_trip(synthetic_grids, vfrom, vto):  # pylint: disable=unused-argument
    z = numpy.array([-10.0, 0.0, 3.25])
    lat, lon = numpy.full(3, LAT), numpy.full(3, LON)
    clat, clon, cz = vdatum.convert(vfrom, vto, lat, lon, z, online=False)
    blat, blon, bz = vdatum.convert(vto, vfrom, clat, clon, cz, online=False)
    numpy.testing.assert_allclose(bz, z, atol=1e-4)
    numpy.testing.assert_allclose(blat, lat, atol=1e-7)
    numpy.testing.assert_allclose(blon, lon, atol=1e-7)


@pytest.mark.parametrize("vfrom, vto, low, high", [
    # NAD83(2011) ellipsoid heights are ~1.2-1.3 m above ITRF ones in the Gulf of Mexico
    ("navd88", "mllw", -1.5, -1.0),
    ("navd88", "xgeoid20b", -1.5, -1.0),
    ("navd88", "xgeoid25", -1.5, -1.0),
    ("mllw", "navd88", 1.0, 1.5),
    # ITRF2014 <-> ITRF2020 only differ by millimetres
    ("xgeoid20b", "mllw", -0.01, 0.01),
    ("xgeoid25", "xgeoid20b", -0.01, 0.01),
])
def test_frame_transform_magnitude(zero_grids, vfrom, vto, low, high):  # pylint: disable=unused-argument
    _, _, cz = vdatum.convert(vfrom, vto, LAT, LON, 0.0, online=False)
    assert low < cz < high


def test_frame_transforms_are_consistent(zero_grids):  # pylint: disable=unused-argument
    """NAD83 -> ITRF2014 -> ITRF2020 must agree with NAD83 -> ITRF2020."""
    _, _, direct = vdatum.convert("navd88", "xgeoid25", LAT, LON, 0.0, online=False)
    _, _, step1 = vdatum.convert("navd88", "xgeoid20b", LAT, LON, 0.0, online=False)
    _, _, step2 = vdatum.convert("xgeoid20b", "xgeoid25", LAT, LON, step1, online=False)
    assert direct == pytest.approx(step2, abs=0.01)


def test_list_inputs(synthetic_grids):
    _, _, cz = vdatum.convert("lmsl", "mllw", [LAT, LAT], [LON, LON], [0.0, 1.0], online=False)
    expected = synthetic_grids["lmsl"] - synthetic_grids["mllw"]
    numpy.testing.assert_allclose(cz, [expected, 1.0 + expected], atol=1e-6)


@pytest.mark.parametrize("lat, lon, z", [
    (LAT, LON, 0.0),
    ([LAT, LAT], [LON, LON], [0.0, 1.0]),
    (numpy.array([LAT]), numpy.array([LON]), numpy.array([2.0])),
])
def test_epoch(synthetic_grids, lat, lon, z):
    _, _, with_epoch = vdatum.convert("navd88", "lmsl", lat, lon, z, epoch=2020.0, online=False)
    _, _, without = vdatum.convert("navd88", "lmsl", lat, lon, z, online=False)
    # the NAD83(2011) <-> ITRF2020 pipeline fixes its own epochs
    numpy.testing.assert_allclose(with_epoch, without, atol=1e-6)
    _, _, same_frame = vdatum.convert("lmsl", "mllw", lat, lon, z, epoch=2020.0, online=False)
    numpy.testing.assert_allclose(
        same_frame, numpy.asarray(z) + synthetic_grids["lmsl"] - synthetic_grids["mllw"], atol=1e-6)


def test_outside_grid_is_inf(synthetic_grids):  # pylint: disable=unused-argument
    _, _, cz = vdatum.convert("lmsl", "mllw", [LAT, 45.0], [LON, -70.0], [0.0, 0.0], online=False)
    assert numpy.isfinite(cz[0]) and numpy.isinf(cz[1])


@pytest.mark.parametrize("online", [True, False])
def test_online_flag_sets_network(monkeypatch, synthetic_grids, online):  # pylint: disable=unused-argument
    calls = []
    monkeypatch.setattr(vdatum.pyproj.network, "set_network_enabled",
                        lambda active: calls.append(active))  # pylint: disable=unnecessary-lambda
    vdatum.convert("lmsl", "mllw", LAT, LON, 0.0, online=online)
    assert calls == [online]


def test_pipeline_has_no_frame_step_when_same_frame(monkeypatch, synthetic_grids):  # pylint: disable=unused-argument
    pipelines = []
    real = vdatum.pyproj.Transformer.from_pipeline
    monkeypatch.setattr(vdatum.pyproj.Transformer, "from_pipeline",
                        lambda p: pipelines.append(p) or real(p))
    vdatum.convert("lmsl", "mllw", LAT, LON, 0.0, online=False)
    vdatum.convert("navd88", "mllw", LAT, LON, 0.0, online=False)
    assert "None" not in pipelines[0] and "helmert" not in pipelines[0]
    assert "helmert" in pipelines[1]


# ------------------------------------------------- real xGEOID25 grid (optional)

# Reference geoid heights, bilinearly interpolated with GDAL from the original
# NGS file gxgeoid25.20250806.tif.
XGEOID25_REFERENCE = [
    (30.197168, -87.842459, -28.7076),
    (40.60, -73.95, -33.0251),
    (37.80, -122.45, -32.2407),
    (41.70, -82.50, -35.9637),
    (61.20, -149.90, 8.1111),
    (21.30, -157.86, 15.6832),
]


@pytest.mark.skipif("CMVD_XGEOID25" not in os.environ,
                    reason="set CMVD_XGEOID25 to a local xGEOID25 grid to run")
def test_real_xgeoid25_grid(tmp_path, monkeypatch):
    """Guards against grids PROJ samples wrongly (e.g. 0-360 longitude grids)."""
    world_zero = write_gtx(tmp_path / "world_zero.gtx", 0.0, lat0=-90.0, lon0=-180.0,
                           nlat=181, nlon=361, step=1.0)
    monkeypatch.setattr(_path, "XGEOID25", os.environ["CMVD_XGEOID25"])
    monkeypatch.setattr(_path, "SGEOID2022", world_zero)
    lat, lon, ref = (numpy.array(c) for c in zip(*XGEOID25_REFERENCE))
    # sgeoid2022 (zero grid) -> xgeoid25: z = 0 + 0 - N
    _, _, cz = vdatum.convert("sgeoid2022", "xgeoid25", lat, lon, numpy.zeros_like(lat),
                              online=False)
    numpy.testing.assert_allclose(-cz, ref, atol=5e-4)
