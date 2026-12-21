"""Tests for coastalmodeling_vdatum.utils."""
import pytest

from coastalmodeling_vdatum import utils

HEADER = ("1 1 1 1 1 1 1 1 1 !on (1)|off(0) flags for elev,air pressure,windx,windy,T,S,u,v,w\n"
          "3 !# of stations\n")


def _write(tmp_path, body, header=HEADER):
    path = tmp_path / "station.in"
    path.write_text(header + body, encoding="utf-8")
    return str(path)


def test_read_station_in(tmp_path):
    path = _write(tmp_path,
                  "1 -81.871 26.648 0 !8725520\n"
                  "2\t-81.8075030   26.1317010\t0   ! 8725110 \n"
                  "\n"
                  "3 -81.808333 24.550833 -1.5\n")
    index, lon, lat, z, station = utils.read_station_in(path)
    assert index == [1, 2, 3]
    assert lon == [-81.871, -81.807503, -81.808333]
    assert lat == [26.648, 26.131701, 24.550833]
    assert z == [0.0, 0.0, -1.5]
    assert station == ["8725520", "8725110", ""]


def test_read_station_in_skip_lines(tmp_path):
    path = _write(tmp_path, "7 -80.0 25.0 0 !abc\n", header="")
    assert utils.read_station_in(path, skip_lines=0) == ([7], [-80.0], [25.0], [0.0], ["abc"])


@pytest.mark.parametrize("bad_line", ["1 -81.871 26.648 !missing z\n", "x -81.8 26.6 0 !bad idx\n"])
def test_read_station_in_bad_line(tmp_path, bad_line):
    path = _write(tmp_path, "1 -81.871 26.648 0 !ok\n" + bad_line)
    with pytest.raises(ValueError, match="Failed to parse line 4"):
        utils.read_station_in(path)
