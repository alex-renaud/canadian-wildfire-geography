"""Spatial exposure primitives for normalized Canadian geographic inputs."""
import geopandas as gpd
import numpy as np

CANADA_ALBERS = "+proj=aea +lat_1=50 +lat_2=70 +lat_0=40 +lon_0=-96 +datum=NAD83 +units=m +no_defs"


def project_polygons(frame: gpd.GeoDataFrame, key: str) -> gpd.GeoDataFrame:
    """Validate polygon identifiers and geometry before equal-area projection."""
    if frame.crs is None or key not in frame or frame[key].isna().any() or frame[key].duplicated().any():
        raise ValueError('Missing CRS or invalid polygon identifiers')
    if frame.geometry.isna().any() or frame.geometry.is_empty.any() or not frame.geometry.is_valid.all() or not frame.geom_type.isin(['Polygon', 'MultiPolygon']).all():
        raise ValueError('Expected valid, nonempty polygon geometry')
    result = frame.to_crs(CANADA_ALBERS)
    if not np.isfinite(result.area).all() or (result.area <= 0).any() or not result.geometry.is_valid.all():
        raise ValueError('Invalid projected polygon area or geometry')
    return result


def exposure_fraction(communities: gpd.GeoDataFrame, fires: gpd.GeoDataFrame, community_key: str, fire_key: str) -> gpd.GeoDataFrame:
    """Measure unique burned footprint, not summed overlapping fire areas."""
    areas = project_polygons(communities, community_key)
    burned = project_polygons(fires, fire_key)
    footprint = burned.geometry.union_all()
    result = areas.copy()
    result['area_km2'] = areas.area / 1e6
    result['burned_km2'] = areas.geometry.intersection(footprint).area / 1e6
    result['burned_fraction'] = (result['burned_km2'] / result['area_km2']).clip(0, 1)
    return result
