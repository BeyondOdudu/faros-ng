"""Nigeria country pack: area of interest geometry.

Author: Oduduabasi Uwah (FAROS-NG)
"""
# Niger Delta screening box (lon_min, lat_min, lon_max, lat_max), WGS84.
# Covers onshore delta, shallow water and the deepwater belt out to ~3.0 N.
NIGER_DELTA_BBOX = (3.5, 3.0, 9.0, 6.6)

# Rough land/sea split for coverage reporting only (not a legal boundary):
# the delta coastline sits near 4.3-4.6 N; we use the World Bank onshore/offshore
# label for sites and a simple coastal latitude for raster coverage summaries.
COASTAL_LAT_SPLIT = 4.45
