#!/usr/bin/env python3
"""Locations of the vertical datum grids used by :mod:`coastalmodeling_vdatum.vdatum`.

Each constant may be a URL (fetched by PROJ when ``online=True``), a bare file
name resolved by PROJ (e.g. from the PROJ CDN or ``PROJ_DATA``), or a local
path. For offline use, overwrite the constants with local paths before calling
:func:`coastalmodeling_vdatum.vdatum.convert`.

Reference frames of the grids:

- ``NAVD88_G2018``: GEOID18, NAD83(2011) epoch 2010.0.
- ``XGEOID20B``: xGEOID20B, ITRF2014.
- ``XGEOID25``: xGEOID25, ITRF2020 epoch 2020.0.
- ``SGEOID2022``: SGEOID2022 v1a, ITRF2020 epoch 2020.0.
- Tidal and Great Lakes grids (NWLDatum 4.7.0): ITRF2020 epoch 2020.0.
"""

S3_ARCHIVE = "https://noaa-nos-stofs2d-pds.s3.amazonaws.com/_archive/coastalmodeling-vdatum/"
_NWLDATUM_SUFFIX = "-ITRF2020_2020.0_nwldatum_4.7.0_20240621_3.tif"

NAVD88_G2018 = "us_noaa_g2018u0.tif"
XGEOID20B = S3_ARCHIVE + "xGEOID20B.tif"
XGEOID25 = S3_ARCHIVE + "xGEOID25.tif"
SGEOID2022 = S3_ARCHIVE + "us_noaa_sgeoid2022v1a.tif"

MLLW_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_MLLW" + _NWLDATUM_SUFFIX
MLW_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_MLW" + _NWLDATUM_SUFFIX
MHHW_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_MHHW" + _NWLDATUM_SUFFIX
MHW_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_MHW" + _NWLDATUM_SUFFIX
LMSL_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_LMSL" + _NWLDATUM_SUFFIX
IGLD85_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_IGLD85" + _NWLDATUM_SUFFIX
LWD_ITRF2020_2020 = S3_ARCHIVE + "us_noaa_nos_LWD" + _NWLDATUM_SUFFIX
