# Global storage registry

[Open the observatory](https://petroscope-cushing.kulraj-1343.chatgpt.site) · [Registry](monitoring/registry.json) · [Satellite observations](monitoring/hubs)

| Area | Footprints | Oil or crude oil tag |
|---|---:|---:|
| Cushing | 242 | 2 |
| Houston Ship Channel | 92 | 65 |
| Rotterdam | 60 | 22 |
| Fujairah | 173 | 173 |
| Singapore | 174 | 14 |
| Total | 741 | 276 |

These are selected areas within each hub. A tag describes a mapped use. Actual contents and volume are unknown. The legacy Cushing study remains separate for compatibility. Its 19 sites overlap the broader area and are never added to the total.

## Provenance

Registry database © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), distributed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Download the complete derived registry above. Each entry contains a way ID, center longitude and latitude, approximate radius in meters and content tag. A question mark indicates no content or substance tag. We used closed storage_tank ways with at least eight segments, bounding dimensions of at least 34 m and a short/long axis ratio of at least 0.9. Excluded explicit non-oil uses. Geometry is approximate and mapping may be incomplete. Keep ID order stable within each hub. Rebuild the matching history if changing the registry.

Contains modified Copernicus Sentinel data (2026) from Microsoft Planetary Computer. World outlines from Natural Earth, public domain. Detail basemap from Esri World Imagery, acquired separately and potentially older.

## Collection

Run python hubs.py from the project root. The daily action checks recent Sentinel-2 L2A scenes. It chooses a covering tile per date, prioritizes lower tile cloud cover, and uses the local classification mask to retain classes 4 and 5. A circular footprint needs at least five usable visual pixels and 80% valid coverage. A scene needs at least 10% of the hub's tanks to pass. Each hub retains up to 14 dates and the newest JPEG. Initial collection used a tile cloud threshold of 75%, with a second pass over recent Singapore scenes. Routine checks inspect up to six new candidate dates including cloudy tiles to find local clear patches. Failed requests can leave older imagery in place. Check acquisition dates.

Each row stores UTC acquisition date, STAC item ID and mean visual RGB intensities in registry order. Null means insufficient valid pixels. Changes can reflect clouds, shadows, solar angle or alignment. These are optical observations only. They do not establish fill levels or alter the US price and inventory forecasts. The dashboard ships a fallback copy and requests the newest files from main.
