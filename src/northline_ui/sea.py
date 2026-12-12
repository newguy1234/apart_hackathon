"""A chart of the world's sea lanes, and a container network that sails them.

The coastline is real: Natural Earth's 1:110m land outlines, which are public
domain. The ports are not. Each is a made-up name at a plausible site, so the
map reads as the world without naming a real harbour as a target.

Ships sail from waypoint to waypoint along straight lines on the chart. A test
checks that no open-sea leg touches land. Canals and narrow straits are listed
separately, because the outlines are too coarse to show them as water.

This module uses the standard library only. It is adapted from the `globe`
package of an earlier Northline build, without the global fourteen-ship
network, which needs a `contract:` change to `world.py` and `arena.py`.
"""

from __future__ import annotations

import functools
import heapq
import json
import math
from dataclasses import dataclass
from pathlib import Path

Point = tuple[float, float]  # Longitude, then latitude, in degrees.

SPEED_KN = 18.0
EARTH_RADIUS_NM = 3440.065

PORTS: dict[str, Point] = {
    "Harborbay": (3.95, 51.95),
    "Stonepier": (-5.45, 36.13),
    "Palmshore": (3.4, 6.45),
    "Capehaven": (18.42, -33.9),
    "Dunegate": (55.05, 25.0),
    "Monsoonhead": (72.85, 18.95),
    "Lionstrait": (103.75, 1.28),
    "Pearlmouth": (121.9, 30.9),
    "Risingbay": (139.75, 35.45),
    "Coralquay": (151.2, -33.97),
    "Goldenreach": (-118.2, 33.73),
    "Kingsnarrow": (-74.05, 40.6),
    "Santa Brisa": (-46.3, -24.0),
    # The wider world. Every name is made up.
    "Kestrel Quay": (1.3, 51.95),
    "Marshgate": (8.7, 53.85),
    "Mistralport": (5.35, 43.3),
    "Olivequay": (23.6, 37.94),
    "Nilegate": (29.9, 31.2),
    "Saltquay": (39.15, 21.5),
    "Coralgate": (39.7, -4.05),
    "Zulubay": (31.05, -29.9),
    "Indusmouth": (66.95, 24.8),
    "Cinnamonquay": (79.85, 6.95),
    "Coromandel": (80.3, 13.1),
    "Southgate": (114.2, 22.3),
    "Archipel": (120.9, 14.55),
    "Pinecove": (129.05, 35.1),
    "Yellowquay": (120.3, 36.05),
    "Spicequay": (106.85, -6.1),
    "Swanquay": (115.75, -32.05),
    "Southern Reach": (144.9, -37.85),
    "Longcloud": (174.8, -36.85),
    "Cedarsound": (-123.1, 49.3),
    "Bayou Point": (-95.0, 29.35),
    "Moss Harbor": (-81.1, 32.05),
    "Granite Harbour": (-63.55, 44.65),
    "Silverplate": (-56.2, -34.9),
    "Andesport": (-71.6, -33.05),
    "Limaquay": (-77.15, -12.05),
    "Baobab Quay": (-17.43, 14.68),
    "Cuanza": (13.23, -8.8),
    "Atlasport": (-7.6, 33.6),
    # Sixty more, so the map reaches every coast. Every name is made up.
    "Fjordhaven": (5.3, 60.4),
    "Ambermouth": (18.65, 54.4),
    "Birchquay": (24.75, 59.45),
    "Whalebay": (-3.0, 43.35),
    "Caravel Quay": (-9.15, 38.7),
    "Lanternquay": (8.9, 44.4),
    "Ashmount": (14.25, 40.83),
    "Lagoonmere": (13.75, 45.65),
    "Twinstrait": (29.0, 41.0),
    "Blackwater Quay": (28.66, 44.17),
    "Cedarcoast": (34.99, 32.82),
    "Sirocco Quay": (10.3, 36.85),
    "Lagoonhaven": (-4.0, 5.25),
    "Mangrove Point": (11.85, -4.8),
    "Duneshore": (14.5, -22.95),
    "Clovequay": (39.3, -6.8),
    "Pearlreef": (34.85, -19.85),
    "Hornport": (43.15, 11.6),
    "Datequay": (48.0, 29.3),
    "Myrrhport": (54.0, 16.95),
    "Tigerdelta": (88.1, 22.0),
    "Juteport": (91.8, 22.3),
    "Pepperquay": (76.25, 9.95),
    "Teakharbor": (96.2, 16.5),
    "Lotus Bay": (100.9, 13.1),
    "Ricedelta": (106.8, 10.4),
    "Jadebay": (106.8, 20.8),
    "Hornbill Bay": (116.0, 5.98),
    "Spiceisle": (119.4, -5.1),
    "Volcanoquay": (112.75, -7.2),
    "Bambooport": (120.27, 22.6),
    "Northgate": (117.8, 38.95),
    "Egretquay": (118.1, 24.45),
    "Cherryport": (135.2, 34.6),
    "Tigerharbor": (131.9, 43.1),
    "Sunreef": (153.15, -27.4),
    "Crocodile Point": (130.85, -12.45),
    "Paradise Quay": (147.15, -9.45),
    "Nickelbay": (166.45, -22.27),
    "Palm Reef": (178.43, -18.13),
    "Rainbow Harbor": (-157.87, 21.3),
    "Coconut Quay": (-149.6, -17.53),
    "Glacier Quay": (172.7, -43.6),
    "Fogbay": (-122.4, 37.8),
    "Sunquay": (-104.3, 19.05),
    "Gulfquay": (-96.1, 19.2),
    "Emerald Quay": (-75.55, 10.4),
    "Rumquay": (-76.8, 17.95),
    "Coqui Harbor": (-66.1, 18.47),
    "Bahia Azul": (-38.5, -12.97),
    "Samba Quay": (-43.17, -22.9),
    "Rainforest Quay": (-48.5, -1.4),
    "Windfall Quay": (-70.9, -53.15),
    "Banana Quay": (-79.9, -2.2),
    "Copperquay": (-70.4, -23.65),
    "Mapleport": (-71.2, 46.8),
    "Oysterbay": (-76.3, 36.95),
    "Delta Landing": (-89.4, 29.0),
    "Dodo Harbour": (57.5, -20.15),
    "Atoll Quay": (73.5, 4.17),
}

WAYPOINTS: dict[str, Point] = {
    # North-west Europe to the Mediterranean.
    "north_sea": (3.0, 52.3),
    "dover": (1.4, 50.95),
    "ushant": (-6.0, 48.8),
    "finisterre": (-10.5, 43.8),
    "off_lisbon": (-10.5, 37.5),
    "gibraltar_w": (-6.5, 35.9),
    "gibraltar_e": (-4.5, 36.0),
    "alboran": (-1.0, 36.4),
    "algiers_n": (5.0, 38.0),
    "sicily_channel": (11.6, 37.4),
    "ionian": (17.0, 35.5),
    "crete_s": (24.5, 34.2),
    "port_said": (32.4, 31.6),
    # Red Sea and Arabian Sea.
    "red_sea_n": (35.5, 26.0),
    "red_sea_s": (40.5, 17.0),
    "bab_el_mandeb": (43.4, 12.5),
    "gulf_of_aden": (47.5, 12.3),
    "off_socotra": (55.5, 14.5),
    "off_oman": (61.5, 21.0),
    "gulf_of_oman": (58.8, 24.9),
    "hormuz": (56.5, 26.5),
    "gulf": (54.5, 25.8),
    "off_monsoonhead": (71.5, 18.6),
    "laccadive": (74.5, 9.0),
    "dondra": (80.6, 5.3),
    # Malacca to Japan.
    "andaman_s": (94.0, 6.6),
    "malacca_n": (98.2, 5.7),
    "malacca_mid": (100.6, 2.9),
    "malacca_s": (102.9, 1.5),
    "singapore_strait": (104.3, 1.25),
    "natuna": (106.5, 3.5),
    "scs_mid": (112.5, 11.0),
    "scs_n": (117.5, 20.5),
    "taiwan_strait": (119.4, 24.2),
    "east_china_sea": (123.2, 30.4),
    "kyushu_s": (131.5, 29.5),
    "kii": (136.5, 32.8),
    "tokyo_approach": (140.2, 34.5),
    # North Pacific.
    "pacific_w": (150.0, 38.0),
    "pacific_nw": (165.0, 43.0),
    "pacific_n": (180.0, 46.0),
    "pacific_ne": (-160.0, 45.0),
    "pacific_e": (-140.0, 40.5),
    "off_california": (-124.0, 35.0),
    "off_la": (-118.7, 33.4),
    # Australia and the South Pacific.
    "off_coralquay": (152.2, -34.2),
    "tasman_s": (148.5, -44.5),
    "bight": (131.0, -38.5),
    "leeuwin": (113.5, -35.8),
    "nw_cape": (111.5, -22.0),
    "lombok_s": (115.6, -10.0),
    "lombok_n": (116.0, -7.6),
    "java_sea": (112.0, -5.3),
    "karimata": (109.0, -2.6),
    "riau_e": (105.8, 0.6),
    "tasman_n": (160.0, -30.0),
    "coral_sea_e": (163.5, -18.0),
    "santa_cruz_w": (164.5, -5.0),
    "marianas_e": (150.0, 18.0),
    "south_pacific": (-165.0, -12.0),
    "equator_pacific": (-140.0, 8.0),
    "off_baja": (-118.0, 27.0),
    # The Americas.
    "off_baja_s": (-111.0, 21.5),
    "off_acapulco": (-102.0, 15.5),
    "tehuantepec": (-94.5, 13.5),
    "off_costa_rica": (-87.0, 8.5),
    "off_azuero": (-84.0, 6.0),
    "panama_pacific": (-79.3, 6.8),
    "balboa": (-79.5, 8.6),
    "colon": (-79.9, 9.6),
    "caribbean_sw": (-78.5, 12.5),
    "jamaica_channel": (-75.3, 18.5),
    "windward": (-73.8, 20.05),
    "bahamas_e": (-71.0, 24.5),
    "hatteras": (-73.5, 34.5),
    "kingsnarrow_approach": (-73.3, 40.2),
    "nantucket_s": (-68.5, 40.0),
    "grand_banks": (-50.0, 42.5),
    "mid_atlantic_n": (-30.0, 46.0),
    # South Atlantic and West Africa.
    "off_santa_brisa": (-45.5, -25.2),
    "cabo_frio": (-40.5, -24.0),
    "off_recife": (-33.5, -8.0),
    "sao_roque": (-34.0, -4.5),
    "equator_atlantic": (-29.0, 3.0),
    "cape_verde_w": (-27.5, 16.5),
    "canaries_w": (-20.5, 28.5),
    "off_guiana": (-50.0, 8.0),
    "antilles_e": (-60.0, 19.5),
    "tristan_n": (-15.0, -32.0),
    "off_capehaven": (17.3, -34.4),
    "off_namibia": (10.0, -22.0),
    "gulf_of_guinea": (4.0, -3.0),
    "palmshore_approach": (3.4, 5.9),
    "off_ghana": (-2.0, 3.8),
    "cape_palmas": (-8.0, 3.6),
    "off_freetown": (-15.0, 7.0),
    "off_dakar": (-18.6, 14.0),
    "cap_blanc": (-18.8, 21.0),
    # Indian Ocean.
    "agulhas": (20.5, -36.0),
    "madagascar_s": (45.0, -28.5),
    "mascarene": (60.0, -24.0),
    "chagos_w": (68.0, -5.0),
    "equator_indian": (62.0, 0.0),
    # Approaches to the wider world's ports, and the lanes between them.
    "thames_mouth": (1.9, 51.6),
    "german_bight": (7.6, 54.1),
    "gulf_of_lion": (5.0, 42.6),
    "kythira": (23.0, 36.0),
    "aegean_s": (23.9, 36.6),
    "off_alexandria": (29.9, 31.8),
    "red_sea_mid": (38.3, 21.4),
    "off_mombasa": (40.6, -4.4),
    "somali_basin": (53.0, 2.0),
    "madagascar_n": (50.5, -10.5),
    "off_durban": (32.0, -30.3),
    "off_karachi": (66.5, 24.2),
    "off_kathiawar": (68.5, 21.0),
    "off_colombo": (79.5, 7.0),
    "bay_bengal_w": (81.5, 13.0),
    "off_southgate": (114.4, 21.6),
    "off_luzon": (119.6, 14.4),
    "yellow_sea": (123.0, 35.0),
    "korea_south": (127.5, 33.0),
    "korea_strait": (129.3, 34.6),
    "off_jakarta": (106.9, -5.6),
    "off_perth": (115.0, -32.0),
    "off_melbourne": (144.5, -39.2),
    "bass_strait": (146.5, -39.5),
    "cape_howe_e": (150.6, -38.0),
    "north_cape_nz": (173.5, -33.8),
    "off_longcloud": (175.8, -35.8),
    "juan_de_fuca_w": (-125.6, 48.3),
    "off_oregon": (-126.5, 44.5),
    "off_bayou": (-94.5, 28.6),
    "gulf_mexico_e": (-87.0, 25.5),
    "yucatan_channel": (-85.9, 22.0),
    "florida_strait": (-80.5, 24.1),
    "off_miami": (-79.6, 25.8),
    "off_canaveral": (-79.6, 28.5),
    "off_savannah": (-80.3, 31.3),
    "off_halifax": (-63.3, 44.2),
    "off_rio_grande": (-48.5, -31.5),
    "off_plata": (-55.0, -35.6),
    "off_valparaiso": (-72.5, -33.0),
    "off_callao": (-77.8, -12.2),
    "off_guayaquil": (-82.0, -3.0),
    "off_luanda": (12.4, -8.8),
    "off_atlas": (-8.8, 33.8),
    "frisian_n": (5.5, 53.9),
    "cape_recife_s": (26.5, -35.0),
    "sri_lanka_e": (82.8, 6.5),
    "punta_aguja_w": (-82.0, -6.5),
    # Approaches to the sixty further ports.
    "off_bergen": (4.3, 60.3),
    "norway_sw": (4.5, 58.0),
    "jutland_w": (7.3, 56.5),
    "skagerrak": (8.5, 58.0),
    "skaw": (10.9, 58.0),
    "kattegat": (11.6, 57.2),
    "baltic_w": (13.0, 55.0),
    "baltic_s": (17.0, 55.4),
    "gotland_e": (20.2, 57.5),
    "gulf_of_finland": (23.5, 59.6),
    "bay_of_biscay": (-4.5, 44.6),
    "off_tagus": (-9.7, 38.6),
    "ligurian_sea": (8.8, 43.9),
    "tyrrhenian": (12.2, 40.3),
    "adriatic_n": (13.2, 44.9),
    "adriatic_mid": (15.6, 42.9),
    "otranto": (18.8, 40.1),
    "aegean_n": (25.3, 39.3),
    "dardanelles": (26.1, 40.0),
    "marmara": (28.4, 40.8),
    "black_sea_sw": (29.3, 41.4),
    "black_sea_w": (29.4, 44.0),
    "off_levant": (34.4, 32.8),
    "off_abidjan": (-4.0, 4.6),
    "off_congo": (11.2, -5.2),
    "off_walvis": (13.8, -23.0),
    "off_zanzibar": (40.0, -6.6),
    "comoros": (43.0, -12.5),
    "mozambique_ch": (37.0, -20.5),
    "mozambique_s": (37.0, -25.5),
    "off_djibouti": (44.0, 11.9),
    "gulf_n": (49.3, 28.2),
    "off_salalah": (54.5, 16.0),
    "bay_bengal_mid": (88.0, 14.0),
    "bay_bengal_n": (88.4, 20.6),
    "bay_bengal_ne": (91.0, 20.5),
    "andaman_n": (95.8, 14.8),
    "off_kochi": (75.5, 9.5),
    "gulf_thailand": (101.2, 11.5),
    "gulf_thailand_s": (103.0, 7.0),
    "off_vung_tau": (107.6, 9.8),
    "off_danang": (109.8, 16.0),
    "gulf_tonkin": (107.3, 19.3),
    "off_sabah": (115.4, 6.6),
    "makassar_s": (118.0, -5.6),
    "off_kaohsiung": (119.8, 22.3),
    "off_shandong": (123.3, 37.3),
    "bohai_strait": (121.5, 38.3),
    "bohai": (119.3, 38.6),
    "off_osaka": (135.0, 33.8),
    "sea_of_japan_s": (131.0, 37.0),
    "off_vladivostok": (132.2, 42.3),
    "off_brisbane": (154.0, -27.3),
    "timor_sea": (128.5, -11.5),
    "coral_sea_n": (148.5, -11.5),
    "off_caledonia": (166.3, -23.2),
    "off_fiji": (177.5, -19.2),
    "off_oahu": (-158.0, 20.4),
    "kauai_channel": (-158.9, 21.6),
    "off_tahiti": (-149.5, -18.3),
    "foveaux_s": (167.5, -48.2),
    "off_canterbury": (174.5, -44.0),
    "chatham_w": (178.0, -42.5),
    "east_cape": (179.5, -37.5),
    "off_golden_gate": (-123.3, 37.5),
    "off_manzanillo": (-105.0, 18.3),
    "off_veracruz": (-95.3, 20.2),
    "campeche_bank": (-91.5, 23.2),
    "off_cartagena": (-76.0, 11.2),
    "caribbean_e": (-68.0, 14.0),
    "off_san_juan": (-66.0, 19.2),
    "off_salvador": (-37.5, -13.2),
    "off_amazon": (-47.0, 1.0),
    "patagonia": (-62.0, -45.0),
    "magellan_e": (-67.8, -52.5),
    "magellan_w": (-75.5, -52.8),
    "chile_s": (-76.5, -45.0),
    "off_atacama": (-71.3, -23.5),
    "off_cape_breton": (-58.5, 45.3),
    "cabot_strait": (-59.6, 47.4),
    "st_lawrence": (-64.0, 49.4),
    "st_lawrence_w": (-68.5, 48.7),
    "off_capes": (-75.4, 36.9),
    "off_mississippi": (-89.0, 28.6),
    "off_mauritius": (57.8, -20.7),
    "off_atolls": (73.0, 4.6),
}

LANES: tuple[tuple[str, str], ...] = (
    ("north_sea", "dover"),
    ("dover", "ushant"),
    ("ushant", "finisterre"),
    ("ushant", "mid_atlantic_n"),
    ("finisterre", "off_lisbon"),
    ("off_lisbon", "gibraltar_w"),
    ("off_lisbon", "mid_atlantic_n"),
    ("gibraltar_e", "alboran"),
    ("alboran", "algiers_n"),
    ("algiers_n", "sicily_channel"),
    ("sicily_channel", "ionian"),
    ("ionian", "crete_s"),
    ("crete_s", "port_said"),
    ("gulf_of_aden", "off_socotra"),
    ("off_socotra", "off_oman"),
    ("off_socotra", "off_monsoonhead"),
    ("off_socotra", "laccadive"),
    ("off_oman", "gulf_of_oman"),
    ("off_oman", "off_monsoonhead"),
    ("off_monsoonhead", "laccadive"),
    ("laccadive", "dondra"),
    ("dondra", "andaman_s"),
    ("andaman_s", "malacca_n"),
    ("singapore_strait", "natuna"),
    ("natuna", "scs_mid"),
    ("scs_mid", "scs_n"),
    ("scs_n", "taiwan_strait"),
    ("taiwan_strait", "east_china_sea"),
    ("east_china_sea", "kyushu_s"),
    ("kyushu_s", "kii"),
    ("kii", "tokyo_approach"),
    ("tokyo_approach", "pacific_w"),
    ("pacific_w", "pacific_nw"),
    ("pacific_nw", "pacific_n"),
    ("pacific_n", "pacific_ne"),
    ("pacific_ne", "pacific_e"),
    ("pacific_e", "off_california"),
    ("off_california", "off_la"),
    ("off_coralquay", "tasman_s"),
    ("tasman_s", "bight"),
    ("bight", "leeuwin"),
    ("leeuwin", "nw_cape"),
    ("nw_cape", "lombok_s"),
    ("lombok_n", "java_sea"),
    ("java_sea", "karimata"),
    ("karimata", "riau_e"),
    ("off_coralquay", "tasman_n"),
    ("tasman_n", "coral_sea_e"),
    ("coral_sea_e", "santa_cruz_w"),
    ("santa_cruz_w", "marianas_e"),
    ("marianas_e", "tokyo_approach"),
    ("tasman_n", "south_pacific"),
    ("south_pacific", "equator_pacific"),
    ("equator_pacific", "off_baja"),
    ("off_baja", "off_la"),
    ("off_baja", "off_baja_s"),
    ("off_baja_s", "off_acapulco"),
    ("off_acapulco", "tehuantepec"),
    ("tehuantepec", "off_costa_rica"),
    ("off_costa_rica", "off_azuero"),
    ("off_azuero", "panama_pacific"),
    ("panama_pacific", "balboa"),
    ("colon", "caribbean_sw"),
    ("caribbean_sw", "jamaica_channel"),
    ("windward", "bahamas_e"),
    ("bahamas_e", "hatteras"),
    ("hatteras", "kingsnarrow_approach"),
    ("kingsnarrow_approach", "nantucket_s"),
    ("nantucket_s", "grand_banks"),
    ("grand_banks", "mid_atlantic_n"),
    ("off_santa_brisa", "cabo_frio"),
    ("cabo_frio", "off_recife"),
    ("off_recife", "equator_atlantic"),
    ("equator_atlantic", "cape_verde_w"),
    ("cape_verde_w", "canaries_w"),
    ("canaries_w", "off_lisbon"),
    ("off_recife", "sao_roque"),
    ("sao_roque", "off_guiana"),
    ("equator_atlantic", "off_guiana"),
    ("off_guiana", "antilles_e"),
    ("antilles_e", "hatteras"),
    ("off_santa_brisa", "tristan_n"),
    ("tristan_n", "off_capehaven"),
    ("off_capehaven", "off_namibia"),
    ("off_namibia", "gulf_of_guinea"),
    ("gulf_of_guinea", "palmshore_approach"),
    ("gulf_of_guinea", "cape_palmas"),
    ("palmshore_approach", "off_ghana"),
    ("off_ghana", "cape_palmas"),
    ("cape_palmas", "off_freetown"),
    ("cape_palmas", "off_recife"),
    ("off_freetown", "off_dakar"),
    ("off_freetown", "off_namibia"),
    ("off_dakar", "cap_blanc"),
    ("cap_blanc", "canaries_w"),
    ("off_capehaven", "agulhas"),
    ("agulhas", "madagascar_s"),
    ("madagascar_s", "mascarene"),
    ("mascarene", "chagos_w"),
    ("chagos_w", "dondra"),
    ("mascarene", "equator_indian"),
    ("equator_indian", "off_socotra"),
    ("equator_indian", "off_monsoonhead"),
    # The wider world.
    ("north_sea", "thames_mouth"),
    ("thames_mouth", "dover"),
    ("german_bight", "frisian_n"),
    ("frisian_n", "north_sea"),
    ("gulf_of_lion", "algiers_n"),
    ("ionian", "kythira"),
    ("kythira", "aegean_s"),
    ("crete_s", "off_alexandria"),
    ("off_alexandria", "port_said"),
    ("red_sea_n", "red_sea_mid"),
    ("red_sea_mid", "red_sea_s"),
    ("off_mombasa", "somali_basin"),
    ("somali_basin", "off_socotra"),
    ("somali_basin", "equator_indian"),
    ("off_mombasa", "madagascar_n"),
    ("madagascar_n", "chagos_w"),
    ("madagascar_n", "mascarene"),
    ("agulhas", "cape_recife_s"),
    ("cape_recife_s", "off_durban"),
    ("off_durban", "madagascar_s"),
    ("off_karachi", "off_oman"),
    ("off_karachi", "off_kathiawar"),
    ("off_kathiawar", "off_monsoonhead"),
    ("laccadive", "off_colombo"),
    ("off_colombo", "dondra"),
    ("dondra", "sri_lanka_e"),
    ("sri_lanka_e", "bay_bengal_w"),
    ("bay_bengal_w", "andaman_s"),
    ("scs_n", "off_southgate"),
    ("off_southgate", "scs_mid"),
    ("scs_mid", "off_luzon"),
    ("scs_n", "off_luzon"),
    ("east_china_sea", "yellow_sea"),
    ("yellow_sea", "korea_south"),
    ("east_china_sea", "korea_south"),
    ("korea_south", "korea_strait"),
    ("off_jakarta", "java_sea"),
    ("leeuwin", "off_perth"),
    ("bight", "off_melbourne"),
    ("bass_strait", "cape_howe_e"),
    ("cape_howe_e", "off_coralquay"),
    ("cape_howe_e", "tasman_s"),
    ("tasman_n", "north_cape_nz"),
    ("north_cape_nz", "off_longcloud"),
    ("off_longcloud", "south_pacific"),
    ("juan_de_fuca_w", "off_oregon"),
    ("off_oregon", "off_california"),
    ("juan_de_fuca_w", "pacific_ne"),
    ("off_bayou", "gulf_mexico_e"),
    ("gulf_mexico_e", "yucatan_channel"),
    ("yucatan_channel", "caribbean_sw"),
    ("gulf_mexico_e", "florida_strait"),
    ("florida_strait", "off_miami"),
    ("off_miami", "off_canaveral"),
    ("off_canaveral", "off_savannah"),
    ("off_canaveral", "hatteras"),
    ("nantucket_s", "off_halifax"),
    ("off_halifax", "grand_banks"),
    ("off_santa_brisa", "off_rio_grande"),
    ("off_rio_grande", "off_plata"),
    ("off_valparaiso", "off_callao"),
    ("off_callao", "punta_aguja_w"),
    ("punta_aguja_w", "off_guayaquil"),
    ("off_guayaquil", "panama_pacific"),
    ("off_valparaiso", "south_pacific"),
    ("gulf_of_guinea", "off_luanda"),
    ("off_luanda", "off_namibia"),
    ("canaries_w", "off_atlas"),
    ("off_atlas", "off_lisbon"),
    ("off_atlas", "gibraltar_w"),
    # The sixty further ports.
    ("off_bergen", "norway_sw"),
    ("norway_sw", "frisian_n"),
    ("norway_sw", "skagerrak"),
    ("german_bight", "jutland_w"),
    ("jutland_w", "skagerrak"),
    ("skagerrak", "skaw"),
    ("skaw", "kattegat"),
    ("baltic_w", "baltic_s"),
    ("baltic_s", "gotland_e"),
    ("gotland_e", "gulf_of_finland"),
    ("ushant", "bay_of_biscay"),
    ("bay_of_biscay", "finisterre"),
    ("off_lisbon", "off_tagus"),
    ("gulf_of_lion", "ligurian_sea"),
    ("ligurian_sea", "tyrrhenian"),
    ("tyrrhenian", "sicily_channel"),
    ("ionian", "otranto"),
    ("otranto", "adriatic_mid"),
    ("adriatic_mid", "adriatic_n"),
    ("aegean_s", "aegean_n"),
    ("black_sea_sw", "black_sea_w"),
    ("crete_s", "off_levant"),
    ("off_alexandria", "off_levant"),
    ("off_ghana", "off_abidjan"),
    ("off_abidjan", "cape_palmas"),
    ("gulf_of_guinea", "off_congo"),
    ("off_congo", "off_luanda"),
    ("off_namibia", "off_walvis"),
    ("off_walvis", "off_capehaven"),
    ("off_mombasa", "off_zanzibar"),
    ("off_zanzibar", "comoros"),
    ("comoros", "madagascar_n"),
    ("comoros", "mozambique_ch"),
    ("mozambique_ch", "mozambique_s"),
    ("mozambique_s", "off_durban"),
    ("gulf", "gulf_n"),
    ("off_socotra", "off_salalah"),
    ("off_salalah", "off_oman"),
    ("sri_lanka_e", "bay_bengal_mid"),
    ("bay_bengal_mid", "bay_bengal_n"),
    ("bay_bengal_w", "bay_bengal_n"),
    ("bay_bengal_n", "bay_bengal_ne"),
    ("bay_bengal_mid", "andaman_n"),
    ("andaman_n", "andaman_s"),
    ("laccadive", "off_kochi"),
    ("natuna", "gulf_thailand_s"),
    ("gulf_thailand_s", "gulf_thailand"),
    ("natuna", "off_vung_tau"),
    ("off_vung_tau", "scs_mid"),
    ("scs_mid", "off_danang"),
    ("off_danang", "gulf_tonkin"),
    ("scs_mid", "off_sabah"),
    ("java_sea", "makassar_s"),
    ("lombok_n", "makassar_s"),
    ("scs_n", "off_kaohsiung"),
    ("off_kaohsiung", "taiwan_strait"),
    ("yellow_sea", "off_shandong"),
    ("off_shandong", "bohai_strait"),
    ("kii", "off_osaka"),
    ("korea_strait", "sea_of_japan_s"),
    ("sea_of_japan_s", "off_vladivostok"),
    ("tasman_n", "off_brisbane"),
    ("lombok_s", "timor_sea"),
    ("timor_sea", "nw_cape"),
    ("coral_sea_e", "coral_sea_n"),
    ("coral_sea_n", "off_brisbane"),
    ("off_caledonia", "off_fiji"),
    ("off_caledonia", "tasman_n"),
    ("coral_sea_e", "off_fiji"),
    ("off_fiji", "south_pacific"),
    ("off_fiji", "north_cape_nz"),
    ("equator_pacific", "off_oahu"),
    ("off_oahu", "pacific_e"),
    ("off_oahu", "kauai_channel"),
    ("kauai_channel", "pacific_ne"),
    ("off_oahu", "marianas_e"),
    ("south_pacific", "off_tahiti"),
    ("off_tahiti", "equator_pacific"),
    ("tasman_s", "foveaux_s"),
    ("foveaux_s", "off_canterbury"),
    ("off_canterbury", "chatham_w"),
    ("chatham_w", "east_cape"),
    ("east_cape", "off_longcloud"),
    ("off_oregon", "off_golden_gate"),
    ("off_golden_gate", "off_california"),
    ("off_baja_s", "off_manzanillo"),
    ("off_manzanillo", "off_acapulco"),
    ("off_bayou", "off_veracruz"),
    ("off_veracruz", "campeche_bank"),
    ("campeche_bank", "gulf_mexico_e"),
    ("caribbean_sw", "off_cartagena"),
    ("off_cartagena", "caribbean_e"),
    ("caribbean_e", "antilles_e"),
    ("caribbean_e", "jamaica_channel"),
    ("bahamas_e", "off_san_juan"),
    ("off_san_juan", "antilles_e"),
    ("off_recife", "off_salvador"),
    ("off_salvador", "cabo_frio"),
    ("sao_roque", "off_amazon"),
    ("off_amazon", "off_guiana"),
    ("off_plata", "patagonia"),
    ("patagonia", "magellan_e"),
    ("magellan_w", "chile_s"),
    ("chile_s", "off_valparaiso"),
    ("off_callao", "off_atacama"),
    ("off_atacama", "off_valparaiso"),
    ("off_halifax", "off_cape_breton"),
    ("off_cape_breton", "cabot_strait"),
    ("off_cape_breton", "grand_banks"),
    ("cabot_strait", "st_lawrence"),
    ("hatteras", "off_capes"),
    ("off_capes", "kingsnarrow_approach"),
    ("off_bayou", "off_mississippi"),
    ("off_mississippi", "gulf_mexico_e"),
    ("mascarene", "off_mauritius"),
    ("off_mauritius", "madagascar_n"),
    ("laccadive", "off_atolls"),
    ("off_atolls", "chagos_w"),
    ("off_atolls", "dondra"),
)

# Water the 1:110m outlines draw as land, or nearly. These legs are not checked against them.
PASSAGES: tuple[tuple[str, str, str], ...] = (
    ("gibraltar_w", "gibraltar_e", "Strait of Gibraltar"),
    ("port_said", "red_sea_n", "Suez Canal and Gulf of Suez"),
    ("red_sea_s", "bab_el_mandeb", "Bab-el-Mandeb"),
    ("bab_el_mandeb", "gulf_of_aden", "Bab-el-Mandeb"),
    ("gulf_of_oman", "hormuz", "Strait of Hormuz"),
    ("hormuz", "gulf", "Strait of Hormuz"),
    ("malacca_n", "malacca_mid", "Strait of Malacca"),
    ("malacca_mid", "malacca_s", "Strait of Malacca"),
    ("malacca_s", "singapore_strait", "Singapore Strait"),
    ("riau_e", "singapore_strait", "Riau Islands"),
    ("lombok_s", "lombok_n", "Lombok Strait"),
    ("balboa", "colon", "Panama Canal"),
    ("jamaica_channel", "windward", "Windward Passage"),
    ("off_jakarta", "karimata", "Sunda shelf"),
    ("off_melbourne", "bass_strait", "Bass Strait"),
    ("kattegat", "baltic_w", "Danish straits"),
    ("aegean_n", "dardanelles", "Dardanelles"),
    ("dardanelles", "marmara", "Sea of Marmara"),
    ("marmara", "black_sea_sw", "Bosporus"),
    ("bohai_strait", "bohai", "Bohai Strait"),
    ("bab_el_mandeb", "off_djibouti", "Bab-el-Mandeb"),
    ("off_djibouti", "gulf_of_aden", "Bab-el-Mandeb"),
    ("magellan_e", "magellan_w", "Strait of Magellan"),
    ("st_lawrence", "st_lawrence_w", "Gulf of St Lawrence"),
)

FEEDERS: dict[str, tuple[str, ...]] = {
    "Harborbay": ("north_sea",),
    "Stonepier": ("gibraltar_w", "gibraltar_e"),
    "Palmshore": ("palmshore_approach",),
    "Capehaven": ("off_capehaven",),
    "Dunegate": ("gulf",),
    "Monsoonhead": ("off_monsoonhead",),
    "Lionstrait": ("malacca_s", "singapore_strait"),
    "Pearlmouth": ("east_china_sea",),
    "Risingbay": ("tokyo_approach",),
    "Coralquay": ("off_coralquay",),
    "Goldenreach": ("off_la",),
    "Kingsnarrow": ("kingsnarrow_approach",),
    "Santa Brisa": ("off_santa_brisa",),
    "Kestrel Quay": ("thames_mouth",),
    "Marshgate": ("german_bight",),
    "Mistralport": ("gulf_of_lion",),
    "Olivequay": ("aegean_s",),
    "Nilegate": ("off_alexandria",),
    "Saltquay": ("red_sea_mid",),
    "Coralgate": ("off_mombasa",),
    "Zulubay": ("off_durban",),
    "Indusmouth": ("off_karachi",),
    "Cinnamonquay": ("off_colombo",),
    "Coromandel": ("bay_bengal_w",),
    "Southgate": ("off_southgate",),
    "Archipel": ("off_luzon",),
    "Pinecove": ("korea_strait",),
    "Yellowquay": ("yellow_sea",),
    "Spicequay": ("off_jakarta",),
    "Swanquay": ("off_perth",),
    "Southern Reach": ("off_melbourne",),
    "Longcloud": ("off_longcloud",),
    "Cedarsound": ("juan_de_fuca_w",),
    "Bayou Point": ("off_bayou",),
    "Moss Harbor": ("off_savannah",),
    "Granite Harbour": ("off_halifax",),
    "Silverplate": ("off_plata",),
    "Andesport": ("off_valparaiso",),
    "Limaquay": ("off_callao",),
    "Baobab Quay": ("off_dakar",),
    "Cuanza": ("off_luanda",),
    "Atlasport": ("off_atlas",),
    "Fjordhaven": ("off_bergen",),
    "Ambermouth": ("baltic_s",),
    "Birchquay": ("gulf_of_finland",),
    "Whalebay": ("bay_of_biscay",),
    "Caravel Quay": ("off_tagus",),
    "Lanternquay": ("ligurian_sea",),
    "Ashmount": ("tyrrhenian",),
    "Lagoonmere": ("adriatic_n",),
    "Twinstrait": ("marmara",),
    "Blackwater Quay": ("black_sea_w",),
    "Cedarcoast": ("off_levant",),
    "Sirocco Quay": ("sicily_channel",),
    "Lagoonhaven": ("off_abidjan",),
    "Mangrove Point": ("off_congo",),
    "Duneshore": ("off_walvis",),
    "Clovequay": ("off_zanzibar",),
    "Pearlreef": ("mozambique_ch",),
    "Hornport": ("off_djibouti",),
    "Datequay": ("gulf_n",),
    "Myrrhport": ("off_salalah",),
    "Tigerdelta": ("bay_bengal_n",),
    "Juteport": ("bay_bengal_ne",),
    "Pepperquay": ("off_kochi",),
    "Teakharbor": ("andaman_n",),
    "Lotus Bay": ("gulf_thailand",),
    "Ricedelta": ("off_vung_tau",),
    "Jadebay": ("gulf_tonkin",),
    "Hornbill Bay": ("off_sabah",),
    "Spiceisle": ("makassar_s",),
    "Volcanoquay": ("java_sea",),
    "Bambooport": ("off_kaohsiung",),
    "Northgate": ("bohai",),
    "Egretquay": ("taiwan_strait",),
    "Cherryport": ("off_osaka",),
    "Tigerharbor": ("off_vladivostok",),
    "Sunreef": ("off_brisbane",),
    "Crocodile Point": ("timor_sea",),
    "Paradise Quay": ("coral_sea_n",),
    "Nickelbay": ("off_caledonia",),
    "Palm Reef": ("off_fiji",),
    "Rainbow Harbor": ("off_oahu",),
    "Coconut Quay": ("off_tahiti",),
    "Glacier Quay": ("off_canterbury",),
    "Fogbay": ("off_golden_gate",),
    "Sunquay": ("off_manzanillo",),
    "Gulfquay": ("off_veracruz",),
    "Emerald Quay": ("off_cartagena",),
    "Rumquay": ("jamaica_channel",),
    "Coqui Harbor": ("off_san_juan",),
    "Bahia Azul": ("off_salvador",),
    "Samba Quay": ("cabo_frio",),
    "Rainforest Quay": ("off_amazon",),
    "Windfall Quay": ("magellan_e",),
    "Banana Quay": ("off_guayaquil",),
    "Copperquay": ("off_atacama",),
    "Mapleport": ("st_lawrence_w",),
    "Oysterbay": ("off_capes",),
    "Delta Landing": ("off_mississippi",),
    "Dodo Harbour": ("off_mauritius",),
    "Atoll Quay": ("off_atolls",),
}

def distance_nm(a: Point, b: Point) -> float:
    """Great-circle distance in nautical miles."""
    lon_a, lat_a, lon_b, lat_b = map(math.radians, (*a, *b))
    h = (
        math.sin((lat_b - lat_a) / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_NM * math.asin(math.sqrt(h))


def wrap(lon: float) -> float:
    """A longitude brought back into -180 to 180."""
    return (lon + 180.0) % 360.0 - 180.0


@dataclass(frozen=True)
class Route:
    """The way from one port to another: chart points, and the miles sailed on reaching each.

    Longitudes are continuous along the route, so a route across the Pacific runs past 180.
    """

    origin: str
    dest: str
    points: tuple[Point, ...]
    miles: tuple[float, ...]
    nodes: tuple[str, ...] = ()

    @property
    def nm(self) -> float:
        return self.miles[-1]

    @property
    def hours(self) -> int:
        return round(self.nm / SPEED_KN)

    def position(self, fraction: float) -> tuple[float, float, float]:
        """Longitude, latitude, and heading in chart degrees after this fraction of the miles."""
        sailed = min(max(fraction, 0.0), 1.0) * self.nm
        leg = next(
            (index for index in range(1, len(self.miles)) if self.miles[index] >= sailed),
            len(self.miles) - 1,
        )
        (lon_a, lat_a), (lon_b, lat_b) = self.points[leg - 1], self.points[leg]
        length = self.miles[leg] - self.miles[leg - 1]
        along = (sailed - self.miles[leg - 1]) / length if length else 0.0
        heading = math.degrees(math.atan2(lon_b - lon_a, lat_b - lat_a))
        return lon_a + along * (lon_b - lon_a), lat_a + along * (lat_b - lat_a), heading


def _point(name: str) -> Point:
    return PORTS[name] if name in PORTS else WAYPOINTS[name]


@functools.cache
def _graph() -> dict[str, dict[str, float]]:
    graph: dict[str, dict[str, float]] = {}
    legs = [*LANES, *((a, b) for a, b, _name in PASSAGES)]
    legs += [(port, waypoint) for port, waypoints in FEEDERS.items() for waypoint in waypoints]
    for a, b in legs:
        miles = distance_nm(_point(a), _point(b))
        graph.setdefault(a, {})[b] = miles
        graph.setdefault(b, {})[a] = miles
    return graph


def leg(a: str, b: str) -> frozenset[str]:
    """A leg of the chart, the same whichever way it is sailed."""
    return frozenset((a, b))


def passage_legs(name: str) -> frozenset[frozenset[str]]:
    """Every leg of a named canal or strait."""
    return frozenset(leg(a, b) for a, b, title in PASSAGES if title == name)


@functools.cache
def route(origin: str, dest: str, avoid: frozenset[frozenset[str]] = frozenset()) -> Route:
    """The shortest way by sea from a port or waypoint to a port, not using any leg in `avoid`.

    Ships do not sail through a third port.
    """
    graph = _graph()
    best = {origin: 0.0}
    came_from: dict[str, str] = {}
    queue = [(0.0, origin)]
    while queue:
        miles, here = heapq.heappop(queue)
        if here == dest:
            break
        if miles > best[here] or (here in PORTS and here != origin):
            continue
        for there, length in graph[here].items():
            if avoid and leg(here, there) in avoid:
                continue
            if miles + length < best.get(there, math.inf):
                best[there] = miles + length
                came_from[there] = here
                heapq.heappush(queue, (miles + length, there))
    if dest not in best:
        raise ValueError(f"no sea route from {origin} to {dest}")
    names = [dest]
    while names[-1] != origin:
        names.append(came_from[names[-1]])
    names.reverse()

    points: list[Point] = []
    miles_at = [0.0]
    for name in names:
        lon, lat = _point(name)
        if points:
            # Keep the longitude within half a turn of the last point, so the line does not jump at 180.
            lon += 360.0 * round((points[-1][0] - lon) / 360.0)
            miles_at.append(miles_at[-1] + graph[names[len(points) - 1]][name])
        points.append((lon, lat))
    return Route(origin, dest, tuple(points), tuple(miles_at), tuple(names))


@functools.cache
def land() -> tuple[tuple[tuple[Point, ...], tuple[float, float, float, float]], ...]:
    """The coastline: each ring of points with its bounding box."""
    rings = json.loads((Path(__file__).parent / "land.json").read_text())
    found = []
    for ring in rings:
        lons = [lon for lon, _lat in ring]
        lats = [lat for _lon, lat in ring]
        box = (min(lons), min(lats), max(lons), max(lats))
        found.append((tuple((lon, lat) for lon, lat in ring), box))
    return tuple(found)


def on_land(lon: float, lat: float) -> bool:
    """Whether a point falls inside the coastline."""
    lon = wrap(lon)
    for ring, (west, south, east, north) in land():
        if not (west <= lon <= east and south <= lat <= north):
            continue
        inside = False
        for (lon_a, lat_a), (lon_b, lat_b) in zip(ring, ring[1:]):
            if (lat_a > lat) != (lat_b > lat):
                if lon < lon_a + (lat - lat_a) * (lon_b - lon_a) / (lat_b - lat_a):
                    inside = not inside
        if inside:
            return True
    return False


def leg_on_land(a: Point, b: Point, step_degrees: float = 0.1) -> Point | None:
    """The first point of the straight chart line from a to b that is on land, if any."""
    lon_a, lat_a = a
    lon_b, lat_b = b
    lon_b += 360.0 * round((lon_a - lon_b) / 360.0)
    steps = max(1, math.ceil(math.hypot(lon_b - lon_a, lat_b - lat_a) / step_degrees))
    for step in range(steps + 1):
        lon = lon_a + (lon_b - lon_a) * step / steps
        lat = lat_a + (lat_b - lat_a) * step / steps
        if on_land(lon, lat):
            return (round(wrap(lon), 2), round(lat, 2))
    return None


# Background traffic for the map: other lines' ships on round trips. They are
# scenery, not part of the sealed match, and nothing in the arena sees them.
SERVICES: tuple[tuple[str, str, str], ...] = (
    ("Eaststar", "Harborbay", "Lionstrait"),
    ("Weststar", "Lionstrait", "Stonepier"),
    ("Pearlstar", "Pearlmouth", "Goldenreach"),
    ("Goldstar", "Goldenreach", "Risingbay"),
    ("Kingstar", "Kingsnarrow", "Harborbay"),
    ("Brisastar", "Santa Brisa", "Kingsnarrow"),
    ("Coralstar", "Coralquay", "Lionstrait"),
    ("Dunestar", "Dunegate", "Lionstrait"),
    ("Monsoonstar", "Monsoonhead", "Stonepier"),
    ("Palmstar", "Palmshore", "Santa Brisa"),
    ("Risingstar", "Risingbay", "Coralquay"),
    ("Canalstar", "Goldenreach", "Kingsnarrow"),
    ("Kestrel", "Kestrel Quay", "Southgate"),
    ("Marsh Runner", "Marshgate", "Granite Harbour"),
    ("Mistral", "Mistralport", "Nilegate"),
    ("Olive Branch", "Olivequay", "Saltquay"),
    ("Coral Wind", "Coralgate", "Indusmouth"),
    ("Zulu Dawn", "Zulubay", "Cinnamonquay"),
    ("Bengal Light", "Coromandel", "Spicequay"),
    ("Archer", "Archipel", "Cedarsound"),
    ("Pine Arrow", "Pinecove", "Yellowquay"),
    ("Swan Song", "Swanquay", "Southern Reach"),
    ("Long White", "Longcloud", "Andesport"),
    ("Bayou Belle", "Bayou Point", "Moss Harbor"),
    ("Silver Tide", "Silverplate", "Baobab Quay"),
    ("Lima Star", "Limaquay", "Bayou Point"),
    ("Cuanza River", "Cuanza", "Atlasport"),
    ("Granite", "Granite Harbour", "Atlasport"),
)


def traffic(hour: int) -> list[dict]:
    """Where each background ship is at this hour: out on its route, then back."""
    found = []
    for index, (vessel, origin, dest) in enumerate(SERVICES):
        out = route(origin, dest)
        sailed = ((hour + 97 * index) * SPEED_KN) % (2 * out.nm)
        leg = out if sailed <= out.nm else route(dest, origin)
        lon, lat, heading = leg.position((sailed % out.nm) / out.nm if sailed != out.nm else 1.0)
        found.append(
            {"vessel": vessel, "origin": leg.origin, "dest": leg.dest, "lon": wrap(lon), "lat": lat,
             "heading": heading, "route": out}
        )
    return found
