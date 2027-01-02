# Fire change: which data exist? (Step B1)

Checked on 2 January 2027. Sections 1 to 5 were written before the download. Their facts come from file lists, metadata
pages and the online fire severity map, and their point densities are the values that the data owners state.
**The 19 files for squares A to D were then ordered and downloaded. Section 6 gives the measured values.**

## Short answer

- **Yes, it is possible.** NSW state forests have open plane scans from before and after the 2019–20 fires.
- **Best place: Timbillica and Yambulla state forests, south of Eden.** Scan before: March 2018. Scan after: August 2022.
- **Proposal: 4 squares of 1 km² each.** They cover all severity classes, with one mostly unburnt control square.
- **Download: about 1.27 GB** (19 files). An optional square with a scan from April 2020 adds 0.14 GB.
- **Main limit: the 2018 scan is thin**, about 1 to 2 points per m² (measured). The 2022 scan has 40 to 59.
  We can compare forest height and cover. We cannot compare single trunks, and we cannot measure trunk diameter.

## 1. Point clouds on ELVIS

ELVIS is the national website for height data ([elevation.fsdf.org.au](https://elevation.fsdf.org.au)).
"Overlap" is the area where files of both scans exist. Files at the edge can be partly empty.

### Best pairs

| Region | Before the fire | Points per m² | After the fire | Points per m² | Overlap |
|---|---|---|---|---|---|
| **Eden** | 26–28 Mar 2018 | 0.73 | 1 Aug 2022 | 10 | 297 km² |
| Eden, at the Victorian border | 26–28 Mar 2018 | 0.73 | April 2020 (see section 4) | not confirmed | about 64 km² |
| Batemans Bay | 31 Oct – 2 Nov 2016 | 1.56 | 21 Apr – 4 May 2023 | 10 | 209 km² |
| Styx River | 14–21 May 2018 | 0.42 | 8 Jul 2022 | 10 | 359 km² |

Older scans also exist: Eden 2011 and 2013 (1.6 points per m²) and Batemans Bay 2011 (1.6).
They are 7 to 9 years older than the fire, so growth and harvest would mix with the fire effect.
A scan of Eden from 18 October 2023 (10 points per m²) overlaps the 2013 scans, but not the 2018 scan.

### File details

| | Before (NSW Spatial Services) | After (NSW Natural Resources Commission) |
|---|---|---|
| File | `.laz`, 2 km × 2 km, about 30–40 MB (Eden) | `.laz`, 500 m × 500 m, about 50–95 MB here |
| Point classes | Level 3: ground was checked and corrected by hand | "Type 1 classified"; the exact classes are not explained |
| Horizontal system | GDA94, MGA zone 55 (Batemans Bay and Styx: zone 56) | GDA2020, the same zones |
| Height system | AHD (Australian sea-level height), older local geoid model | AHD, geoid model AUSGeoid2020 |
| Stated error | Eden 2011 scan: ±0.3 m height, ±0.8 m position (95 %) | 0.1 m height, 0.3 m position (1 sigma) |
| Licence | Creative Commons Attribution | Creative Commons Attribution |

GDA94 and GDA2020 differ by 1.49 m at Eden (often quoted for all of Australia: about 1.8 m). We must correct this before we compare the scans.

### How to download

1. Draw an area on the ELVIS website and select the files.
2. Enter an email address. The website asks for it, and also for your type of industry.
3. ELVIS sends a download link by email. The data are free. The limit is 15 GB for each order.

The NSW Spatial Services files do not open from their direct links without an Amazon account.
I did not test this for the 2022 files. Use the email order for all files.

## 2. Fire severity map (FESM 2019–20)

Severity tells how much of the plants the fire burnt or scorched.

| Item | Finding |
|---|---|
| Source | NSW Government with the NSW Rural Fire Service; Sentinel-2 satellite images and machine learning |
| Cell size | 10 m |
| Cover | Fires larger than 10 ha that started from July 2019 to June 2020 |
| Format | Raster files in a zip (`.img` and `.tif`), or a free online map service |
| Licence | Creative Commons Attribution |
| Map system | GDA94, NSW Lambert |

| Class | Meaning |
|---|---|
| Unburnt | No fire mapped |
| Low | Plants near the ground burnt, tree crowns did not |
| Moderate | Tree crowns partly scorched |
| High | Tree crowns fully scorched, some burnt away |
| Extreme | Tree crowns fully burnt away |

The zip download did not work on the day of the check (server error 503), so its size is not known.
We do not need it: the [online map service](https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Fire/FESM/MapServer)
gives the same classes for a small area. I used it for the shares below.

The map is itself a model result from satellite images. It is not a ground survey. I did not find its accuracy in the pages that I could open.

## 3. Proposed squares

All four squares are within 6 km of each other. One 2018 survey and one 2022 survey cover them all.
Shares are percent of the square, from the severity map.

| Square | South-west corner (km, MGA 55) | Unburnt | Low | Moderate | High | Extreme | 2022 files |
|---|---|---|---|---|---|---|---|
| **A: control** | 741, 5867 | **79** | 20 | 1 | 0 | 0 | 330 MB |
| **B: low** | 740, 5866 | 18 | **75** | 7 | 0 | 0 | 365 MB |
| **C: moderate to high** | 742, 5865 | 1 | 14 | **48** | 32 | 5 | 240 MB |
| **D: high to extreme** | 737, 5867 | 0 | 1 | 11 | **55** | 33 | 238 MB |

Together: about 1.0 km² unburnt, 1.1 low, 0.7 moderate, 0.9 high and 0.4 extreme.

| Download | Files | Size |
|---|---|---|
| 2018 scan (A and B share one file) | 3 | 98 MB |
| 2022 scan | 16 | 1,173 MB |
| **Total** | **19** | **1.27 GB** |

Why Eden and not Batemans Bay? Batemans Bay has twice the points before the fire.
But its scan is three years older than the fire, not less than two. Its best 1 km² is only 51 % unburnt.
Batemans Bay is the second choice if 0.7 points per m² is too thin.

Why not Styx River? It has squares that are 100 % unburnt, but the scan before the fire has only 0.4 points per m².

### File names

2018 (`Eden201803-LID2-C3-AHD_..._55_0002_0002.laz`): `7405866` (A, B), `7425864` (C), `7365866` (D).

2022 (`Eden2022-C1-AHD-10ppm_..._55_500m_500m.laz`):

| Square | Files | Area for the ELVIS order (west, south, east, north) |
|---|---|---|
| A | `741000-5867000`, `741000-5867500`, `741500-5867000`, `741500-5867500` | 149.7199, −37.3118, 149.7300, −37.3038 |
| B | `740000-5866000`, `740000-5866500`, `740500-5866000`, `740500-5866500` | 149.7090, −37.3211, 149.7191, −37.3130 |
| C | `742000-5865000`, `742000-5865500`, `742500-5865000`, `742500-5865500` | 149.7319, −37.3296, 149.7419, −37.3215 |
| D | `737000-5867000`, `737000-5867500`, `737500-5867000`, `737500-5867500` | 149.6748, −37.3128, 149.6849, −37.3048 |

The areas are a little smaller than the squares, so that ELVIS does not add neighbouring files. ELVIS still gives whole files.

## 4. Optional: a scan from April 2020

A Victorian scan ("Cann River", file date 13 April 2020) reaches over the border into NSW.
It is from the first months after the fire, so it contains much less regrowth than the 2022 scan.

- **Proposed square E:** south-west corner 736, 5858. Severity: 0 % unburnt, 15 low, 23 moderate, 50 high, 12 extreme.
- **Files:** `e7360n58580`, `e7360n58585`, `e7365n58580`, `e7365n58585` (111 MB) and the 2018 file `7365858` (28 MB).
- **Good use:** it shows the fire effect before most of the recovery. Squares A to D show the state about 2.5 years later.
- **No control:** this strip has almost no unburnt forest. No place has all three scans (2018, 2020 and 2022).
- **Not confirmed:** density, exact dates and licence. The official metadata page refused access. A neighbouring scan from the
  same weeks (Wingan River) states 8 points per m², GDA2020 and ground points only as a class. Check the licence before use.

## 5. What this data can and cannot show

**Can show, for cells of about 20–30 m:** forest height, share of ground covered by crowns, and how the points are spread over height.
We compare burnt cells with unburnt cells, so normal growth and scan differences are partly removed.

**Cannot show:**

- **Single trunks or trunk diameter.** The scan before the fire has too few points. The methods for the FOR-instance scans do not transfer.
- **The direct fire effect alone.** The 2022 scan is about 2.5 years after the fire. Leaves and bushes have grown back.
  The result is "fire damage plus recovery".
- **Cause.** Trees can also be missing because of harvest. A satellite picture from February 2025 shows cleared ground and a pit
  in the south-east corner of square A. Its date of clearing is not known. We must find and remove such areas.

**Must be fixed before any comparison:**

1. Move both scans to the same map system and check the heights on roads or bare ground.
2. Thin the 2022 scan to the density of 2018. If not, the new scan sees more only because it has more points.
3. Use the unburnt cells to measure how much the result changes without fire. Report only changes above that.
4. Control cells lie close together and next to burnt forest. They are not many independent samples.

## 6. Check of the downloaded files

All 19 files are present, with the expected names and sizes. Script: `src/fire/check_raw.py`. Values: `raw_check.json`.

| Square | 2018: points per m² | 2018: laser pulses per m² | 2022: points per m² | 2022: laser pulses per m² |
|---|---|---|---|---|
| A | 2.2 | 1.2 | 54 | 26 |
| B | 1.3 | 0.7 | 59 | 30 |
| C | 1.4 | 0.8 | 40 | 24 |
| D | 1.0 | 0.6 | 40 | 25 |

One laser pulse can give several points, for example one on a leaf and one on the ground.

- **The 2022 scan is 25 to 44 times denser than the 2018 scan** (points per m²). Thinning is essential.
- **The 2018 density is uneven.** Strips where two flight lines overlap have about three times more points. Square A has the most.
- **Classes:** both scans have ground, low, medium and high plants. Nobody has told us that both used the same rules, so we must
  calculate heights in the same way for both scans.
- **Dates:** the time stamps of 2022 show 1 August 2022, as stated.
- **Map system:** the files state GDA94 (2018) and GDA2020 (2022), both MGA zone 55. Step B2 found that these labels probably do not fit: see [preparation.md](preparation.md).
- **Harvest and ground heights** are also checked there.

**Still not verified**

- The accuracy of the severity map.
- The severity map shows no other fire in the years 2016–19 and 2020–23 in the area of squares A to D. Square E was not checked for this.

## Sources

- Point clouds and metadata: [ELVIS](https://elevation.fsdf.org.au);
  [NSW elevation point cloud and the 2022–23 state forest scans](https://data.nsw.gov.au) (search "LiDAR point cloud state forests")
- Fire severity: [FESM 2019–20 dataset](https://data.nsw.gov.au/data/dataset/fire-extent-and-severity-mapping-fesm-2019-20),
  [description and cell size](https://www.environment.nsw.gov.au/topics/animals-and-plants/native-vegetation/landcover-science/fire-extent-and-severity-maps),
  method paper [doi 10.1016/j.rse.2020.111702](https://doi.org/10.1016/j.rse.2020.111702) (not read)
- Neighbouring Victorian scan: [Wingan River LiDAR](https://metashare.maps.vic.gov.au/geonetwork/srv/api/records/d49fc8f5-ae80-560b-8543-0e6a0c15148f)
- State forest borders: NSW Spatial Services. Satellite picture: Esri World Imagery (only looked at, not stored in the project).
