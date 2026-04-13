"""
Vigilant — GPS Rest Stop Finder
Finds nearby rest stops, gas stations, and parking areas.
Supports Google Maps Places API and free OpenStreetMap Overpass API.
"""

import requests
import config


class RestStopFinder:
    """
    Finds nearby rest stops using available APIs.

    Priority:
    1. Google Maps Places API (if API key provided)
    2. OpenStreetMap Overpass API (free fallback)
    """

    def __init__(self):
        self.google_api_key = config.GOOGLE_MAPS_API_KEY
        self.search_radius_km = config.REST_STOP_SEARCH_RADIUS_KM
        self.use_google = bool(self.google_api_key)

    def find_nearby(self, latitude, longitude, max_results=5):
        """
        Find nearby rest stops.

        Args:
            latitude: float
            longitude: float
            max_results: maximum number of results

        Returns:
            list of dicts with:
                - 'name': str
                - 'type': str (rest_area, gas_station, parking)
                - 'lat': float
                - 'lon': float
                - 'distance_km': float (approximate)
                - 'address': str (if available)
        """
        if self.use_google:
            return self._search_google(latitude, longitude, max_results)
        else:
            return self._search_overpass(latitude, longitude, max_results)

    def _search_google(self, lat, lon, max_results):
        """Search using Google Maps Places API."""
        results = []
        radius_m = self.search_radius_km * 1000

        for place_type in ['gas_station', 'rest_stop', 'parking']:
            url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
            params = {
                'location': f"{lat},{lon}",
                'radius': radius_m,
                'type': place_type,
                'key': self.google_api_key,
            }

            try:
                response = requests.get(url, params=params, timeout=10)
                data = response.json()

                for place in data.get('results', [])[:max_results]:
                    loc = place['geometry']['location']
                    dist = self._haversine(lat, lon, loc['lat'], loc['lng'])
                    results.append({
                        'name': place.get('name', 'Unknown'),
                        'type': place_type,
                        'lat': loc['lat'],
                        'lon': loc['lng'],
                        'distance_km': round(dist, 1),
                        'address': place.get('vicinity', ''),
                    })
            except Exception:
                continue

        # Sort by distance
        results.sort(key=lambda x: x['distance_km'])
        return results[:max_results]

    def _search_overpass(self, lat, lon, max_results):
        """Search using free OpenStreetMap Overpass API."""
        radius_m = self.search_radius_km * 1000
        query = f"""
        [out:json][timeout:10];
        (
          node["amenity"="fuel"](around:{radius_m},{lat},{lon});
          node["amenity"="parking"](around:{radius_m},{lat},{lon});
          node["highway"="rest_area"](around:{radius_m},{lat},{lon});
          node["highway"="services"](around:{radius_m},{lat},{lon});
          node["tourism"="motel"](around:{radius_m},{lat},{lon});
        );
        out body {max_results};
        """

        url = "https://overpass-api.de/api/interpreter"
        try:
            response = requests.post(url, data={'data': query}, timeout=15)
            data = response.json()
        except Exception:
            return []

        results = []
        for element in data.get('elements', []):
            tags = element.get('tags', {})
            el_lat = element.get('lat', 0)
            el_lon = element.get('lon', 0)
            dist = self._haversine(lat, lon, el_lat, el_lon)

            # Determine type
            amenity = tags.get('amenity', '')
            highway = tags.get('highway', '')
            if amenity == 'fuel':
                stop_type = 'gas_station'
            elif amenity == 'parking':
                stop_type = 'parking'
            else:
                stop_type = 'rest_area'

            results.append({
                'name': tags.get('name', f'{stop_type.replace("_", " ").title()}'),
                'type': stop_type,
                'lat': el_lat,
                'lon': el_lon,
                'distance_km': round(dist, 1),
                'address': tags.get('addr:street', ''),
            })

        results.sort(key=lambda x: x['distance_km'])
        return results[:max_results]

    @staticmethod
    def _haversine(lat1, lon1, lat2, lon2):
        """Calculate distance between two coordinates in kilometers."""
        import math
        R = 6371  # Earth's radius in km

        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))

        return R * c
