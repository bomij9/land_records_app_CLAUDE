#!/usr/bin/env python3
"""
Parcel Research and Legal Description Visualization Tool
Supports PLSS, Metes & Bounds, and Lot/Block legal descriptions
Handles multiple input methods and county data sources
"""

import json
import re
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Any
import math


@dataclass
class Coordinate:
    """Geographic coordinate (latitude, longitude)"""
    lat: float
    lon: float
    
    def __str__(self):
        return f"({self.lat:.6f}, {self.lon:.6f})"


@dataclass
class Parcel:
    """Represents a land parcel"""
    parcel_id: str
    county: str
    state: str
    legal_description: str
    description_type: str  # 'PLSS', 'metes_bounds', 'lot_block'
    coordinates: List[Coordinate]
    address: Optional[str] = None
    owner: Optional[str] = None
    acreage: Optional[float] = None
    
    def to_dict(self):
        return {
            'parcel_id': self.parcel_id,
            'county': self.county,
            'state': self.state,
            'legal_description': self.legal_description,
            'description_type': self.description_type,
            'coordinates': [(c.lat, c.lon) for c in self.coordinates],
            'address': self.address,
            'owner': self.owner,
            'acreage': self.acreage
        }


class LegalDescriptionParser:
    """Parses various types of legal descriptions and converts to coordinates"""
    
    @staticmethod
    def parse_plss(description: str, base_meridian: str = "6th PM") -> List[Coordinate]:
        """
        Parse Public Land Survey System description
        Example: "NE 1/4 of Section 15, Township 2N, Range 3E"
        """
        # This is a simplified parser - real implementation would need
        # precise PLSS grid data for each principal meridian
        
        # Extract section, township, range
        section_match = re.search(r'Section\s+(\d+)', description, re.IGNORECASE)
        township_match = re.search(r'Township\s+(\d+)\s*([NS])', description, re.IGNORECASE)
        range_match = re.search(r'Range\s+(\d+)\s*([EW])', description, re.IGNORECASE)
        
        if not all([section_match, township_match, range_match]):
            raise ValueError("Invalid PLSS description format")
        
        section = int(section_match.group(1))
        township = int(township_match.group(1))
        township_dir = township_match.group(2).upper()
        range_num = int(range_match.group(1))
        range_dir = range_match.group(2).upper()
        
        # Simplified calculation (would need actual PLSS grid data)
        # This is just a demonstration of the concept
        base_lat = 40.0  # Example base point
        base_lon = -100.0
        
        # Approximate township/range to coordinates
        lat_offset = township * 0.1 * (1 if township_dir == 'N' else -1)
        lon_offset = range_num * 0.1 * (1 if range_dir == 'E' else -1)
        
        # Section offset (sections are 1 mile x 1 mile)
        section_lat_offset = ((section - 1) // 6) * 0.0145
        section_lon_offset = ((section - 1) % 6) * 0.0145
        
        # Calculate corner coordinates for a section
        base_coord_lat = base_lat + lat_offset + section_lat_offset
        base_coord_lon = base_lon + lon_offset + section_lon_offset
        
        # Return square coordinates (simplified - would parse quarter sections)
        return [
            Coordinate(base_coord_lat, base_coord_lon),
            Coordinate(base_coord_lat, base_coord_lon + 0.0145),
            Coordinate(base_coord_lat + 0.0145, base_coord_lon + 0.0145),
            Coordinate(base_coord_lat + 0.0145, base_coord_lon),
            Coordinate(base_coord_lat, base_coord_lon)  # Close the polygon
        ]
    
    @staticmethod
    def parse_metes_bounds(description: str, starting_point: Coordinate) -> List[Coordinate]:
        """
        Parse Metes and Bounds description
        Example: "Beginning at point X; thence N 45° E 200 feet; thence S 30° E 150 feet..."
        """
        coordinates = [starting_point]
        current_lat = starting_point.lat
        current_lon = starting_point.lon
        
        # Extract bearing and distance patterns
        # Pattern: direction (N/S) degrees (E/W) distance
        pattern = r'([NS])\s*(\d+)[°\s]+([EW])\s+(\d+(?:\.\d+)?)\s*(?:feet|ft)'
        
        matches = re.finditer(pattern, description, re.IGNORECASE)
        
        for match in matches:
            ns_dir = match.group(1).upper()
            degrees = float(match.group(2))
            ew_dir = match.group(3).upper()
            distance_ft = float(match.group(4))
            
            # Convert bearing to azimuth (0° = North, clockwise)
            if ns_dir == 'N' and ew_dir == 'E':
                azimuth = degrees
            elif ns_dir == 'S' and ew_dir == 'E':
                azimuth = 180 - degrees
            elif ns_dir == 'S' and ew_dir == 'W':
                azimuth = 180 + degrees
            else:  # N and W
                azimuth = 360 - degrees
            
            # Convert to radians
            azimuth_rad = math.radians(azimuth)
            
            # Convert feet to approximate degrees
            # 1 degree latitude ≈ 364,000 feet
            # 1 degree longitude varies by latitude
            lat_change = (distance_ft * math.cos(azimuth_rad)) / 364000
            lon_change = (distance_ft * math.sin(azimuth_rad)) / (364000 * math.cos(math.radians(current_lat)))
            
            current_lat += lat_change
            current_lon += lon_change
            
            coordinates.append(Coordinate(current_lat, current_lon))
        
        return coordinates
    
    @staticmethod
    def parse_lot_block(description: str, subdivision_name: str) -> List[Coordinate]:
        """
        Parse Lot and Block description
        Example: "Lot 5, Block 12, Oak Grove Subdivision"
        """
        # Extract lot and block numbers
        lot_match = re.search(r'Lot\s+(\d+)', description, re.IGNORECASE)
        block_match = re.search(r'Block\s+(\d+)', description, re.IGNORECASE)
        
        if not lot_match:
            raise ValueError("Invalid Lot/Block description format")
        
        lot_num = int(lot_match.group(1))
        block_num = int(block_match.group(1)) if block_match else 1
        
        # This would normally query a plat map database
        # For demonstration, we'll create a synthetic lot
        base_lat = 40.0 + (block_num * 0.001)
        base_lon = -100.0 + (lot_num * 0.0005)
        
        # Typical residential lot (approximately 50' x 120')
        lot_width_deg = 0.00014  # ~50 feet
        lot_depth_deg = 0.00033  # ~120 feet
        
        return [
            Coordinate(base_lat, base_lon),
            Coordinate(base_lat, base_lon + lot_width_deg),
            Coordinate(base_lat + lot_depth_deg, base_lon + lot_width_deg),
            Coordinate(base_lat + lot_depth_deg, base_lon),
            Coordinate(base_lat, base_lon)
        ]


class CountyDataSource:
    """Base class for county data sources"""
    
    def __init__(self, county: str, state: str):
        self.county = county
        self.state = state
    
    def fetch_parcel_data(self, parcel_id: str) -> Dict[str, Any]:
        """Fetch parcel data from county system"""
        raise NotImplementedError
    
    def search_by_address(self, address: str) -> List[str]:
        """Search for parcel IDs by address"""
        raise NotImplementedError


class MockCountyDataSource(CountyDataSource):
    """Mock data source for demonstration"""
    
    def fetch_parcel_data(self, parcel_id: str) -> Dict[str, Any]:
        """Returns mock parcel data"""
        return {
            'parcel_id': parcel_id,
            'county': self.county,
            'state': self.state,
            'legal_description': 'NE 1/4 of Section 15, Township 2N, Range 3E',
            'description_type': 'PLSS',
            'address': '123 Main St',
            'owner': 'John Doe',
            'acreage': 40.0
        }
    
    def search_by_address(self, address: str) -> List[str]:
        return [f"PARCEL-{hash(address) % 10000:04d}"]


class ParcelResearchTool:
    """Main tool for researching and visualizing parcels"""
    
    def __init__(self):
        self.parser = LegalDescriptionParser()
        self.data_sources = {}
    
    def register_data_source(self, county: str, state: str, source: CountyDataSource):
        """Register a data source for a specific county"""
        key = f"{state}_{county}".upper()
        self.data_sources[key] = source
    
    def get_data_source(self, county: str, state: str) -> CountyDataSource:
        """Get data source for county, or create mock source"""
        key = f"{state}_{county}".upper()
        if key not in self.data_sources:
            # Use mock source if no specific source registered
            self.data_sources[key] = MockCountyDataSource(county, state)
        return self.data_sources[key]
    
    def research_parcel(self, parcel_id: str, county: str, state: str) -> Parcel:
        """Research a parcel and return complete information with coordinates"""
        source = self.get_data_source(county, state)
        data = source.fetch_parcel_data(parcel_id)
        
        # Parse legal description to coordinates
        desc_type = data['description_type']
        legal_desc = data['legal_description']
        
        if desc_type == 'PLSS':
            coordinates = self.parser.parse_plss(legal_desc)
        elif desc_type == 'metes_bounds':
            # Would need starting point from data
            start = Coordinate(40.0, -100.0)
            coordinates = self.parser.parse_metes_bounds(legal_desc, start)
        elif desc_type == 'lot_block':
            coordinates = self.parser.parse_lot_block(legal_desc, "Subdivision")
        else:
            raise ValueError(f"Unknown description type: {desc_type}")
        
        return Parcel(
            parcel_id=data['parcel_id'],
            county=data['county'],
            state=data['state'],
            legal_description=legal_desc,
            description_type=desc_type,
            coordinates=coordinates,
            address=data.get('address'),
            owner=data.get('owner'),
            acreage=data.get('acreage')
        )
    
    def research_by_address(self, address: str, county: str, state: str) -> List[Parcel]:
        """Research parcels by address"""
        source = self.get_data_source(county, state)
        parcel_ids = source.search_by_address(address)
        return [self.research_parcel(pid, county, state) for pid in parcel_ids]
    
    def batch_research(self, parcel_list: List[Tuple[str, str, str]]) -> List[Parcel]:
        """
        Batch process multiple parcels
        parcel_list: List of (parcel_id, county, state) tuples
        """
        results = []
        for parcel_id, county, state in parcel_list:
            try:
                parcel = self.research_parcel(parcel_id, county, state)
                results.append(parcel)
            except Exception as e:
                print(f"Error processing {parcel_id}: {e}")
        return results
    
    def export_to_geojson(self, parcels: List[Parcel], filename: str):
        """Export parcels to GeoJSON format for mapping"""
        features = []
        for parcel in parcels:
            coordinates = [[[c.lon, c.lat] for c in parcel.coordinates]]
            
            feature = {
                "type": "Feature",
                "properties": {
                    "parcel_id": parcel.parcel_id,
                    "county": parcel.county,
                    "state": parcel.state,
                    "legal_description": parcel.legal_description,
                    "description_type": parcel.description_type,
                    "address": parcel.address,
                    "owner": parcel.owner,
                    "acreage": parcel.acreage
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": coordinates
                }
            }
            features.append(feature)
        
        geojson = {
            "type": "FeatureCollection",
            "features": features
        }
        
        with open(filename, 'w') as f:
            json.dump(geojson, f, indent=2)
        
        print(f"Exported {len(parcels)} parcels to {filename}")
    
    def generate_svg_map(self, parcels: List[Parcel], filename: str, width: int = 800, height: int = 600):
        """Generate an SVG visualization of the parcels"""
        if not parcels:
            return
        
        # Find bounding box
        all_lats = [c.lat for p in parcels for c in p.coordinates]
        all_lons = [c.lon for p in parcels for c in p.coordinates]
        
        min_lat, max_lat = min(all_lats), max(all_lats)
        min_lon, max_lon = min(all_lons), max(all_lons)
        
        # Add padding
        lat_range = max_lat - min_lat
        lon_range = max_lon - min_lon
        padding = 0.1
        min_lat -= lat_range * padding
        max_lat += lat_range * padding
        min_lon -= lon_range * padding
        max_lon += lon_range * padding
        
        lat_range = max_lat - min_lat
        lon_range = max_lon - min_lon
        
        def to_svg_coords(coord: Coordinate) -> Tuple[float, float]:
            """Convert lat/lon to SVG coordinates"""
            x = ((coord.lon - min_lon) / lon_range) * width
            y = height - ((coord.lat - min_lat) / lat_range) * height
            return x, y
        
        # Generate SVG
        svg_parts = [
            f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect width="{width}" height="{height}" fill="#f0f0f0"/>',
            '<g id="parcels">'
        ]
        
        colors = ['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7', '#dfe6e9']
        
        for idx, parcel in enumerate(parcels):
            points = ' '.join([f"{x},{y}" for x, y in [to_svg_coords(c) for c in parcel.coordinates]])
            color = colors[idx % len(colors)]
            
            svg_parts.append(f'  <polygon points="{points}" fill="{color}" '
                           f'fill-opacity="0.5" stroke="#2d3436" stroke-width="2"/>')
            
            # Add label at centroid
            if len(parcel.coordinates) > 2:
                centroid_lat = sum(c.lat for c in parcel.coordinates[:-1]) / (len(parcel.coordinates) - 1)
                centroid_lon = sum(c.lon for c in parcel.coordinates[:-1]) / (len(parcel.coordinates) - 1)
                cx, cy = to_svg_coords(Coordinate(centroid_lat, centroid_lon))
                
                svg_parts.append(f'  <text x="{cx}" y="{cy}" text-anchor="middle" '
                               f'font-size="12" font-family="Arial" fill="#2d3436">'
                               f'{parcel.parcel_id}</text>')
        
        svg_parts.append('</g>')
        svg_parts.append('</svg>')
        
        with open(filename, 'w') as f:
            f.write('\n'.join(svg_parts))
        
        print(f"Generated SVG map: {filename}")
    
    def export_to_pnezd_csv(self, parcels: List[Parcel], filename: str, 
                           include_monuments: bool = True,
                           coordinate_system: str = "NAD83",
                           zone: Optional[str] = None):
        """
        Export parcels to CSV in PNEZD format (Point Number, Northing, Easting, Elevation, Description)
        
        Args:
            parcels: List of parcels to export
            filename: Output CSV filename
            include_monuments: Include PLS monument points
            coordinate_system: Coordinate system (NAD83, NAD27, WGS84, etc.)
            zone: UTM or State Plane zone (e.g., "16N" for UTM, "IL_East" for State Plane)
        
        PNEZD Format:
            P - Point Number (unique identifier)
            N - Northing (Y coordinate in State Plane or UTM)
            E - Easting (X coordinate in State Plane or UTM)
            Z - Elevation (height above datum)
            D - Description (point type/name)
        """
        import csv
        
        points = []
        point_counter = 1
        
        for parcel in parcels:
            # Determine zone if not provided
            if zone is None:
                # Auto-detect UTM zone from longitude
                zone = self._get_utm_zone(parcel.coordinates[0].lon)
            
            # Extract PLSS monuments if applicable
            if include_monuments and parcel.description_type == 'PLSS':
                monuments = self._extract_plss_monuments(parcel)
                for monument in monuments:
                    n, e = self._latlon_to_state_plane(monument['lat'], monument['lon'], zone)
                    points.append({
                        'Point': f"MON{point_counter}",
                        'Northing': f"{n:.3f}",
                        'Easting': f"{e:.3f}",
                        'Elevation': monument.get('elevation', '0.000'),
                        'Description': monument['description']
                    })
                    point_counter += 1
            
            # Add property corners
            for idx, coord in enumerate(parcel.coordinates):
                # Skip the closing point (duplicate of first point)
                if idx == len(parcel.coordinates) - 1 and idx > 0:
                    if (coord.lat == parcel.coordinates[0].lat and 
                        coord.lon == parcel.coordinates[0].lon):
                        continue
                
                # Convert lat/lon to State Plane or UTM
                northing, easting = self._latlon_to_state_plane(coord.lat, coord.lon, zone)
                
                # Determine corner description
                corner_name = self._get_corner_name(idx, len(parcel.coordinates) - 1)
                
                points.append({
                    'Point': f"P{point_counter}",
                    'Northing': f"{northing:.3f}",
                    'Easting': f"{easting:.3f}",
                    'Elevation': '0.000',  # Would need elevation data
                    'Description': f"{parcel.parcel_id} - {corner_name}"
                })
                point_counter += 1
        
        # Write CSV
        with open(filename, 'w', newline='') as csvfile:
            fieldnames = ['Point', 'Northing', 'Easting', 'Elevation', 'Description']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            # Add metadata as comments
            csvfile.write(f"# Coordinate System: {coordinate_system}\n")
            csvfile.write(f"# Zone: {zone}\n")
            csvfile.write(f"# Units: US Survey Feet\n")
            csvfile.write(f"# Datum: NAD83 (2011)\n")
            
            for point in points:
                writer.writerow(point)
        
        print(f"Exported {len(points)} points to {filename} in PNEZD format")
        print(f"  Coordinate System: {coordinate_system}, Zone: {zone}")
    
    def _get_utm_zone(self, longitude: float) -> str:
        """Determine UTM zone from longitude"""
        zone_num = int((longitude + 180) / 6) + 1
        return f"{zone_num}N"
    
    def _latlon_to_state_plane(self, lat: float, lon: float, zone: str) -> Tuple[float, float]:
        """
        Convert lat/lon to State Plane coordinates
        This is a simplified conversion - real implementation would use pyproj
        
        Returns: (northing, easting) in US Survey Feet
        """
        # This is a placeholder calculation
        # Real implementation would use proper projection libraries like pyproj
        
        # Approximate conversion (assumes UTM-like projection)
        # 1 degree latitude ≈ 364,000 feet
        # 1 degree longitude varies by latitude
        
        # Reference point for the zone (simplified)
        ref_lat = 40.0
        ref_lon = -100.0
        
        # Calculate offsets in feet
        northing = (lat - ref_lat) * 364000
        easting = (lon - ref_lon) * 364000 * math.cos(math.radians(lat))
        
        # Add false northing/easting to ensure positive coordinates
        northing += 500000
        easting += 500000
        
        return (northing, easting)
    
    def _extract_plss_monuments(self, parcel: Parcel) -> List[Dict[str, Any]]:
        """
        Extract PLS monument locations from PLSS description
        Monuments include section corners, quarter corners, etc.
        """
        monuments = []
        
        # Parse PLSS description to identify monuments
        section_match = re.search(r'Section\s+(\d+)', parcel.legal_description, re.IGNORECASE)
        township_match = re.search(r'Township\s+(\d+)\s*([NS])', parcel.legal_description, re.IGNORECASE)
        range_match = re.search(r'Range\s+(\d+)\s*([EW])', parcel.legal_description, re.IGNORECASE)
        
        if section_match and township_match and range_match:
            section = section_match.group(1)
            township = f"{township_match.group(1)}{township_match.group(2)}"
            range_num = f"{range_match.group(1)}{range_match.group(2)}"
            
            # Add section corners (simplified - would use actual monument database)
            corners = ['NE', 'NW', 'SE', 'SW']
            for i, corner in enumerate(corners):
                # Use parcel coordinates as approximation
                if i < len(parcel.coordinates):
                    coord = parcel.coordinates[i]
                    monuments.append({
                        'lat': coord.lat,
                        'lon': coord.lon,
                        'elevation': '0.000',
                        'description': f"Sec {section} {corner} Cor, T{township}, R{range_num}",
                        'type': 'section_corner'
                    })
            
            # Add quarter corners if mentioned in description
            if 'NE 1/4' in parcel.legal_description or 'NE¼' in parcel.legal_description:
                monuments.append({
                    'lat': parcel.coordinates[0].lat,
                    'lon': parcel.coordinates[0].lon,
                    'elevation': '0.000',
                    'description': f"Sec {section} NE 1/4 Cor, T{township}, R{range_num}",
                    'type': 'quarter_corner'
                })
        
        return monuments
    
    def _get_corner_name(self, index: int, total_corners: int) -> str:
        """Generate descriptive name for property corner based on position"""
        if total_corners == 4:
            corner_names = ['NE Corner', 'SE Corner', 'SW Corner', 'NW Corner']
            return corner_names[index % 4]
        else:
            # For irregular parcels
            return f"Corner {index + 1}"


def main():
    """Example usage"""
    print("Parcel Research and Legal Description Tool")
    print("=" * 50)
    
    # Initialize tool
    tool = ParcelResearchTool()
    
    # Example 1: Single parcel research
    print("\n1. Researching single parcel...")
    parcel = tool.research_parcel("PARCEL-001", "Cook", "IL")
    print(f"   Parcel: {parcel.parcel_id}")
    print(f"   Legal: {parcel.legal_description}")
    print(f"   Coordinates: {len(parcel.coordinates)} points")
    for i, coord in enumerate(parcel.coordinates[:3]):
        print(f"      Point {i+1}: {coord}")
    
    # Example 2: Search by address
    print("\n2. Searching by address...")
    parcels = tool.research_by_address("123 Main St", "Cook", "IL")
    print(f"   Found {len(parcels)} parcel(s)")
    
    # Example 3: Batch processing
    print("\n3. Batch processing...")
    batch_list = [
        ("PARCEL-001", "Cook", "IL"),
        ("PARCEL-002", "Cook", "IL"),
        ("PARCEL-003", "Cook", "IL"),
    ]
    batch_results = tool.batch_research(batch_list)
    print(f"   Processed {len(batch_results)} parcels")
    
    # Example 4: Export to GeoJSON
    print("\n4. Exporting to GeoJSON...")
    tool.export_to_geojson(batch_results, "/home/claude/parcels.geojson")
    
    # Example 5: Generate SVG map
    print("\n5. Generating SVG map...")
    tool.generate_svg_map(batch_results, "/home/claude/parcels_map.svg")
    
    print("\n" + "=" * 50)
    print("Demo complete! Check the generated files.")
    print("\nTo use with real data:")
    print("1. Implement CountyDataSource subclasses for specific counties")
    print("2. Add API credentials/endpoints for county systems")
    print("3. Enhance legal description parsing with real PLSS grid data")
    print("4. Integrate with mapping libraries (folium, leaflet, etc.)")


if __name__ == "__main__":
    main()
