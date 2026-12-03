#!/usr/bin/env python3
"""Génère les feuilles de style osm-carto.json et osm-carto-lite.json.

Les couleurs, largeurs et seuils de zoom reprennent OpenStreetMap Carto
(https://github.com/gravitystorm/openstreetmap-carto, CC0), transposés sur le
schéma Shortbread des tuiles de paris.mbtiles (zooms 0 à 14, surzoom au-delà).

    python3 osm/tools/gen_styles.py          # écrit osm/osm-carto*.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

# Échelle : un zoom MapLibre z (tuiles de 512 px) correspond au zoom z+1 des tuiles
# raster d'openstreetmap.org (256 px). Les seuils Carto « zoom >= N » sont donc
# transposés en N-1 ci-dessous pour obtenir le même rendu à la même échelle.

# Polices locales (osm/assets/fonts) : une seule police par pile, les fichiers
# PBF étant servis tels quels, sans fusion côté serveur.
REGULAR, BOLD, ITALIC = ["Noto Sans Regular"], ["Noto Sans Medium"], ["Noto Sans Italic"]

# ---------------------------------------------------------------- couleurs Carto
LAND = "#f2efe9"
WATER = "#aad3df"
WATER_TEXT = "#4d80b3"
BUILDING, BUILDING_LINE = "#d9d0c9", "#b9a99c"
PLACENAMES, PLACENAMES_LIGHT = "#222222", "#777777"
STATION, STATION_TEXT = "#7981b0", "#4958ad"
HALO = "rgba(255,255,255,0.8)"

LANDUSE = {  # kind -> (remplissage, contour)   landcover.mss
    "commercial": ("#f2dad9", "#d1b2b0"), "retail": ("#ffd6d1", "#d99c95"),
    "industrial": ("#ebdbe8", "#c6b3c3"), "railway": ("#ebdbe8", "#c6b3c3"),
    "brownfield": ("#c7c7b4", None), "greenfield": ("#c7c7b4", None),
    "farmland": ("#eef0d5", "#c7c9ae"), "farmyard": ("#f5dcba", "#d1b48c"),
    "allotments": ("#c9e1bf", None), "cemetery": ("#aacbaf", None), "grave_yard": ("#aacbaf", None),
    "orchard": ("#aedfa3", None), "vineyard": ("#aedfa3", None), "plant_nursery": ("#aedfa3", None),
    "sand": ("#f5e9c6", None),
    "forest": ("#add19e", None), "scrub": ("#c8d7ab", None),
    "grass": ("#cdebb0", None), "grassland": ("#cdebb0", None), "meadow": ("#cdebb0", None),
    "village_green": ("#cdebb0", None), "garden": ("#cdebb0", None),
    "park": ("#c8facc", None),
    "recreation_ground": ("#dffce2", None), "playground": ("#dffce2", "#88cc8c"),
}
SITES = {  # couche sites (zoom 14)
    "school": ("#ffffe5", "#e5e5a7"), "college": ("#ffffe5", "#e5e5a7"),
    "university": ("#ffffe5", "#e5e5a7"), "hospital": ("#ffffe5", "#e5e5a7"),
    "parking": ("#eeeeee", "#a07070"), "bicycle_parking": ("#eeeeee", "#a07070"),
    "construction": ("#c7c7b4", None),
}

# ---------------------------------------------------------------- routes (roads.mss)
ZOOMS = [8, 10, 12, 13, 14, 16, 18, 20]
ROADS = {  # kind: (remplissage, bordure, remplissage tunnel, largeurs aux ZOOMS, type de bordure)
    "motorway":      ("#e892a2", "#dc2a67", "#f1bcc6", [1.0, 1.8, 3.0, 5.0, 7.5, 12, 18, 40], "major"),
    "trunk":         ("#f9b29c", "#c84e2f", "#fcd8cd", [1.0, 1.8, 3.0, 5.0, 7.5, 12, 18, 40], "major"),
    "primary":       ("#fcd6a4", "#a06b00", "#fdeace", [0.8, 1.5, 3.0, 5.0, 7.5, 12, 18, 40], "major"),
    "secondary":     ("#f7fabf", "#707d05", "#fbfcdf", [0.0, 1.2, 2.5, 4.5, 7.0, 11, 17, 37], "major"),
    "tertiary":      ("#ffffff", "#8f8f8f", "#ffffff", [0.0, 0.0, 2.0, 4.0, 6.0, 10, 16, 35], "major"),
    "unclassified":  ("#ffffff", "#bbbbbb", "#ffffff", [0.0, 0.0, 0.8, 2.5, 4.0, 8, 14, 30], "minor"),
    "residential":   ("#ffffff", "#bbbbbb", "#ffffff", [0.0, 0.0, 0.8, 2.5, 4.0, 8, 14, 30], "minor"),
    "living_street": ("#ededed", "#c4c4c4", "#f6f6f6", [0.0, 0.0, 0.8, 2.5, 4.0, 8, 14, 30], "minor"),
    "pedestrian":    ("#dddde8", "#999999", "#eeeef4", [0.0, 0.0, 0.0, 2.0, 3.5, 7, 12, 26], "minor"),
    "service":       ("#ffffff", "#bbbbbb", "#ffffff", [0.0, 0.0, 0.0, 1.0, 2.0, 5,  9, 20], "minor"),
}
CASING_EXTRA = {"major": [0, 0, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0], "minor": [0, 0, 0.6, 1.0, 1.5, 2.0, 2.5, 3.5]}
LINK_FACTOR, MINOR_SERVICE_FACTOR = 0.6, 0.5
MINOR_SERVICE = ["driveway", "parking_aisle", "drive-through"]
GROUPS = {  # du dessous vers le dessus
    "service": ["service"], "pedestrian": ["pedestrian"], "living-street": ["living_street"],
    "minor": ["residential", "unclassified"], "tertiary": ["tertiary"], "secondary": ["secondary"],
    "primary": ["primary"], "trunk": ["trunk"], "motorway": ["motorway"],
}
PATHS = [  # (nom, kinds, couleur, largeurs aux PATH_ZOOMS, pointillés, zoom mini)
    ("track",     ["track"],           "#996600", [0.5, 1.0, 1.5, 2.5, 4], [3, 2], 14),
    ("footway",   ["footway", "path"], "#fa8072", [0.5, 1.0, 1.5, 2.0, 3], [1, 2], 15),
    ("bridleway", ["bridleway"],       "#008000", [0.5, 1.0, 1.5, 2.0, 3], [2, 2], 15),
    ("cycleway",  ["cycleway"],        "#0000ff", [0.5, 1.0, 1.5, 2.0, 3], [1, 2], 15),
    ("steps",     ["steps"],           "#fa8072", [1.0, 2.0, 3.0, 5.0, 8], [0.4, 0.4], 15),
]
PATH_ZOOMS = [13, 14, 16, 18, 20]
ALL_PATHS = [k for p in PATHS for k in p[1]]

# ---------------------------------------------------------------- points d'intérêt
# Catégories Carto : couleur du texte associée au préfixe de l'icône
POI_TEXT = [
    (["amenity-restaurant", "amenity-cafe", "amenity-fast_food", "amenity-bar", "amenity-pub",
      "amenity-ice_cream"], "#ae6500"),
    (["amenity-pharmacy", "amenity-hospital", "amenity-clinic", "amenity-doctors", "amenity-dentist",
      "amenity-veterinary"], "#bf0000"),
    (["tourism-hotel", "tourism-hostel", "tourism-guest_house", "amenity-bicycle_rental",
      "amenity-car_rental", "amenity-car_wash"], "#0066ff"),
    (["leisure-playground", "leisure-sports_centre"], "#0c8416"),
    (["amenity-place_of_worship"], "#000000"),
]
SHOP_TEXT, DEFAULT_TEXT = "#993399", "#734a08"

SHOPS = ["alcohol", "bakery", "beauty", "beverages", "bicycle", "butcher", "car", "chemist", "clothes",
         "computer", "convenience", "doityourself", "hardware", "dry_cleaning", "florist", "furniture",
         "garden_centre", "gift", "greengrocer", "hairdresser", "jewelry", "laundry", "mobile_phone",
         "newsagent", "optician", "outdoor", "shoes", "sports", "stationery", "toys", "travel_agency",
         "video"]

# Paliers d'apparition des icônes (zoom mini). Les mobiliers urbains et micro-POI
# (bancs, corbeilles, recyclage, bornes, boîtes aux lettres, distributeurs,
# défibrillateurs, panneaux d'information, abris, parkings vélo, fontaines,
# points d'eau, autopartage…) ne figurent volontairement dans aucun palier.
POI_TIERS_FULL = {
    14: ["amenity-hospital", "tourism-museum", "historic-castle", "historic-monument"],
    15: ["amenity-theatre", "amenity-cinema", "amenity-library", "amenity-townhall", "amenity-police",
         "amenity-place_of_worship", "amenity-courthouse", "amenity-fire_station", "amenity-marketplace",
         "shop-supermarket", "shop-department_store", "shop-mall", "tourism-viewpoint"],
    16: ["amenity-restaurant", "amenity-cafe", "amenity-fast_food", "amenity-bar", "amenity-pub",
         "amenity-ice_cream", "amenity-bank", "amenity-post_office", "amenity-pharmacy", "amenity-clinic",
         "amenity-doctors", "amenity-dentist", "amenity-veterinary", "amenity-arts_centre",
         "amenity-community_centre", "amenity-nightclub", "amenity-bicycle_rental", "amenity-car_rental",
         "amenity-car_wash", "tourism-hotel", "tourism-hostel", "tourism-guest_house", "tourism-artwork",
         "tourism-information", "tourism-picnic_site", "historic-memorial", "historic-archaeological_site",
         "leisure-playground", "leisure-sports_centre"]
        + [f"shop-{s}" for s in SHOPS if s not in ("supermarket", "department_store", "mall")],
    17: ["amenity-atm", "amenity-toilets", "shop-generic"],
}
POI_TIERS_LITE = {
    15: ["amenity-hospital", "tourism-museum", "historic-castle", "historic-monument", "amenity-townhall",
         "amenity-police", "amenity-theatre", "amenity-cinema", "amenity-library",
         "amenity-place_of_worship", "amenity-marketplace", "shop-supermarket", "shop-department_store",
         "shop-mall", "tourism-viewpoint"],
    16: ["amenity-pharmacy", "amenity-post_office", "tourism-hotel", "tourism-hostel"],
}


def get(k):
    return ["coalesce", ["get", k], ""]


# Clé d'icône calculée à partir des tags du POI : "amenity-cafe", "shop-bakery"…
POI_KEY = ["case",
           ["!=", get("amenity"), ""], ["concat", "amenity-", get("amenity")],
           ["!=", get("shop"), ""], ["concat", "shop-", get("shop")],
           ["!=", get("tourism"), ""], ["concat", "tourism-", get("tourism")],
           ["!=", get("historic"), ""], ["concat", "historic-", get("historic")],
           ["!=", get("leisure"), ""], ["concat", "leisure-", get("leisure")],
           ""]


def interp(stops, base=1.2):
    e = ["interpolate", ["exponential", base], ["zoom"]]
    for z, v in stops:
        e += [z, v]
    return e


def linear(stops):
    e = ["interpolate", ["linear"], ["zoom"]]
    for z, v in stops:
        e += [z, v]
    return e


def step(first, stops):
    e = ["step", ["zoom"], first]
    for z, v in stops:
        e += [z, v]
    return e


def layer(id, type, source_layer=None, minzoom=None, maxzoom=None, filter=None, layout=None, paint=None):
    l = {"id": id, "type": type}
    if source_layer:
        l["source"] = "osm"
        l["source-layer"] = source_layer
    if minzoom is not None:
        l["minzoom"] = minzoom
    if maxzoom is not None:
        l["maxzoom"] = maxzoom
    if filter is not None:
        l["filter"] = filter
    if layout:
        l["layout"] = layout
    if paint:
        l["paint"] = paint
    return l


def kind_is(*kinds):
    if len(kinds) == 1:
        return ["==", ["get", "kind"], kinds[0]]
    return ["in", ["get", "kind"], ["literal", list(kinds)]]


def not_tb():
    return [["!=", ["get", "tunnel"], True], ["!=", ["get", "bridge"], True]]


# ======================================================================= générateur
class Style:
    def __init__(self, lite):
        self.lite = lite

    # ------------------------------------------------------------- surfaces
    def landuse(self):
        L = []
        L.append(layer("landuse-residential", "fill", "land", 10, filter=kind_is("residential"),
                       paint={"fill-color": step("#d0d0d0", [(11, "#dddddd"), (12, "#e0dfdf")]),
                              "fill-opacity": 0.6 if self.lite else 1}))
        urban = ["commercial", "retail", "industrial", "railway", "brownfield", "greenfield", "farmland",
                 "farmyard", "allotments", "cemetery", "grave_yard", "orchard", "vineyard", "plant_nursery",
                 "sand"]
        L.append(layer("landuse", "fill", "land", 10, filter=kind_is(*urban),
                       paint={"fill-color": self.match_kind({k: LANDUSE[k][0] for k in urban}),
                              "fill-opacity": 0.7 if self.lite else 1}))
        nature = ["forest", "scrub", "grass", "grassland", "meadow", "village_green", "garden"]
        L.append(layer("landcover", "fill", "land", 8, filter=kind_is(*nature),
                       paint={"fill-color": self.match_kind({k: LANDUSE[k][0] for k in nature})}))
        L.append(layer("park", "fill", "land", 8, filter=kind_is("park"),
                       paint={"fill-color": LANDUSE["park"][0]}))
        L.append(layer("leisure", "fill", "land", 11, filter=kind_is("recreation_ground", "playground"),
                       paint={"fill-color": LANDUSE["playground"][0]}))
        # contours fins (Carto : à partir de z16, 0.5 px)
        if not self.lite:
            outl = {k: v[1] for k, v in LANDUSE.items() if v[1]}
            outl["residential"] = "#b9b9b9"
            L.append(layer("landuse-outline", "line", "land", 15, filter=kind_is(*outl),
                           paint={"line-color": self.match_kind(outl), "line-width": 0.5}))
        return L

    def sites(self):
        fills = {k: v[0] for k, v in SITES.items()}
        L = [layer("sites", "fill", "sites", 14, filter=kind_is(*SITES),
                   paint={"fill-color": self.match_kind(fills)})]
        outl = {k: v[1] for k, v in SITES.items() if v[1]}
        L.append(layer("sites-outline", "line", "sites", 15, filter=kind_is(*outl),
                       paint={"line-color": self.match_kind(outl), "line-width": 0.6}))
        return L

    @staticmethod
    def match_kind(colors, default="rgba(0,0,0,0)"):
        e = ["match", ["get", "kind"]]
        for k, c in colors.items():
            e += [k, c]
        return e + [default]

    def water(self):
        width = interp([(z, ["match", ["get", "kind"], "river", r, "canal", c, s]) for z, r, c, s in [
            (8, 0.7, 0.7, 0), (10, 1.5, 1.5, 0), (12, 2.3, 3.2, 0.8), (13, 3, 4.2, 1.4), (14, 4.5, 6.3, 2),
            (16, 8, 11, 3), (18, 12, 17, 4), (20, 24, 34, 8)]])
        return [
            layer("water", "fill", "water_polygons", filter=["!=", ["get", "kind"], "dock"],
                  paint={"fill-color": WATER}),
            layer("ocean", "fill", "ocean", paint={"fill-color": WATER}),
            layer("waterway-tunnel", "line", "water_lines", 13, filter=["==", ["get", "tunnel"], True],
                  layout={"line-cap": "butt"},
                  paint={"line-color": WATER, "line-width": width, "line-dasharray": [4, 2],
                         "line-opacity": 0.8}),
            layer("waterway-tunnel-fill", "line", "water_lines", 13, filter=["==", ["get", "tunnel"], True],
                  paint={"line-color": "#f3f7f7",
                         "line-width": interp([(13, 1.5), (14, 2.5), (16, 5), (18, 8), (20, 16)])}),
            layer("waterway", "line", "water_lines", 8, filter=["!=", ["get", "tunnel"], True],
                  layout={"line-cap": "round", "line-join": "round"},
                  paint={"line-color": WATER, "line-width": width}),
            layer("dam-area", "fill", "dam_polygons", 12, paint={"fill-color": "#adadad"}),
            layer("dam-line", "line", "dam_lines", 12,
                  paint={"line-color": "#444444", "line-width": interp([(12, 1), (16, 3), (20, 8)])}),
        ]

    def built(self):
        L = [
            layer("pier-area", "fill", "pier_polygons", 12, paint={"fill-color": LAND}),
            layer("pier-line", "line", "pier_lines", 12,
                  paint={"line-color": LAND, "line-width": interp([(12, 1.5), (13, 3), (15, 7), (18, 14)])}),
            layer("bridge-area", "fill", "bridges", 12, paint={"fill-color": "#b8b8b8"}),
            layer("building", "fill", "buildings", 13,
                  paint={"fill-color": "#e3ddd7" if self.lite else BUILDING,
                         "fill-outline-color": "#d3c8bf" if self.lite else BUILDING_LINE,
                         "fill-opacity": linear([(13, 0.5), (14, 0.9 if self.lite else 1)])}),
        ]
        return L

    # ------------------------------------------------------------- routes
    @staticmethod
    def road_filter(kinds, structure):
        f = ["all", kind_is(*kinds)]
        if structure == "tunnel":
            f.append(["==", ["get", "tunnel"], True])
        elif structure == "bridge":
            f.append(["==", ["get", "bridge"], True])
        else:
            f += not_tb()
        return f

    @staticmethod
    def road_width(kind, casing, bridge=False):
        r = ROADS[kind]
        e = ["interpolate", ["exponential", 1.2], ["zoom"]]
        for i, z in enumerate(ZOOMS):
            w = r[3][i]
            if w == 0 and (i + 1 == len(ZOOMS) or r[3][i + 1] == 0):
                continue
            if casing and w > 0:
                w += CASING_EXTRA[r[4]][i] + (1.0 if bridge and z >= 13 else 0)
            w = round(w, 2)
            if kind == "service":
                e += [z, ["case", ["in", ["get", "service"], ["literal", MINOR_SERVICE]],
                          round(w * MINOR_SERVICE_FACTOR, 2), w]]
            elif r[4] == "major":
                e += [z, ["case", ["==", ["get", "link"], True], round(w * LINK_FACTOR, 2), w]]
            else:
                e += [z, w]
        return e

    def roads(self, structure):
        casings, fills = [], []
        for name, kinds in GROUPS.items():
            r = ROADS[kinds[0]]
            flt = self.road_filter(kinds, structure)
            paint = {"line-color": "#000000" if structure == "bridge" else r[1],
                     "line-width": self.road_width(kinds[0], True, structure == "bridge")}
            if structure == "tunnel":
                paint["line-dasharray"] = [0.4, 0.25]
            casings.append(layer(f"{structure}-{name}-casing", "line", "streets", 12, filter=flt,
                                 layout={"line-cap": "round" if structure == "ground" else "butt",
                                         "line-join": "round"},
                                 paint=paint))
            fills.append(layer(f"{structure}-{name}", "line", "streets", filter=flt,
                               layout={"line-cap": "butt" if structure == "bridge" else "round",
                                       "line-join": "round"},
                               paint={"line-color": r[2] if structure == "tunnel" else r[0],
                                      "line-width": self.road_width(kinds[0], False)}))
        return casings, fills

    def paths(self, structure):
        # Carto masque trottoirs et bandes cyclables avant son z16 (= MapLibre z15) ;
        # Shortbread ne distinguant pas les trottoirs, tous les chemins démarrent à z15.
        shift = 1 if self.lite else 0  # navigation : chemins à partir de z16
        L = []
        if structure == "bridge":
            flt = ["all", kind_is(*ALL_PATHS), ["==", ["get", "bridge"], True]]
            L += [layer("bridge-path-casing", "line", "streets", 15 + shift, filter=flt,
                        layout={"line-cap": "butt", "line-join": "round"},
                        paint={"line-color": "#000000",
                               "line-width": interp(list(zip(PATH_ZOOMS, [0, 4, 6, 8, 11])))}),
                  layer("bridge-path-background", "line", "streets", 15 + shift, filter=flt,
                        layout={"line-cap": "butt", "line-join": "round"},
                        paint={"line-color": LAND,
                               "line-width": interp(list(zip(PATH_ZOOMS, [0, 3, 4.5, 6.5, 9])))})]
        for name, kinds, color, ws, dash, minz in PATHS:
            if structure == "tunnel":
                flt = ["all", kind_is(*kinds), ["==", ["get", "tunnel"], True]]
            elif structure == "bridge":
                flt = ["all", kind_is(*kinds), ["==", ["get", "bridge"], True]]
            else:
                flt = ["all", kind_is(*kinds), *not_tb()]
            if structure != "tunnel":
                L.append(layer(f"{structure}-path-{name}-halo", "line", "streets", minz + shift, filter=flt,
                               layout={"line-cap": "round", "line-join": "round"},
                               paint={"line-color": "#ffffff", "line-opacity": 0.4,
                                      "line-width": interp([(z, w + 2) for z, w in zip(PATH_ZOOMS, ws)])}))
            L.append(layer(f"{structure}-path-{name}", "line", "streets", minz + shift, filter=flt,
                           layout={"line-join": "round"},
                           paint={"line-color": color, "line-width": interp(list(zip(PATH_ZOOMS, ws))),
                                  "line-dasharray": dash,
                                  **({"line-opacity": 0.5} if structure == "tunnel" else {})}))
        return L

    # ------------------------------------------------------------- voies ferrées (railways.mss)
    def rail(self, structure):
        main = ["all", kind_is("rail"), ["!", ["in", ["coalesce", ["get", "service"], ""],
                                               ["literal", ["yard", "siding", "spur", "crossover"]]]]]
        minor = ["all", kind_is("rail"), ["in", ["coalesce", ["get", "service"], ""],
                                          ["literal", ["yard", "siding", "spur", "crossover"]]]]
        if structure == "tunnel":
            tun = ["==", ["get", "tunnel"], True]
            L = [layer("tunnel-rail", "line", "streets", 13,
                       filter=["all", kind_is("rail", "funicular"), tun],
                       paint={"line-color": "#999999", "line-dasharray": [5, 3],
                              "line-width": interp([(13, 1.5), (16, 2.5), (20, 4)])})]
            if not self.lite:  # métro : pointillés gris discrets
                L.append(layer("tunnel-subway", "line", "streets", 14, filter=["all", kind_is("subway"), tun],
                               paint={"line-color": "#999999", "line-opacity": 0.5, "line-dasharray": [5, 3],
                                      "line-width": interp([(14, 1.2), (16, 2), (20, 3)])}))
            return L
        cond = ["==", ["get", "bridge"], True] if structure == "bridge" else not_tb()
        cond = cond if structure == "bridge" else ["all", *cond]
        pre = "bridge-" if structure == "bridge" else ""
        L = []
        if structure == "bridge":
            L.append(layer("bridge-rail-casing", "line", "streets", 13,
                           filter=["all", kind_is("rail", "tram", "subway", "funicular"), cond],
                           paint={"line-color": "#000000", "line-width": interp([(13, 5), (16, 7), (20, 10)])}))
            L.append(layer("bridge-rail-background", "line", "streets", 13,
                           filter=["all", kind_is("rail", "tram", "subway", "funicular"), cond],
                           paint={"line-color": LAND, "line-width": interp([(13, 4), (16, 5.5), (20, 8)])}))
        L += [
            layer(f"{pre}rail-minor", "line", "streets", 14, filter=["all", minor, cond],
                  paint={"line-color": "#aaaaaa", "line-width": interp([(14, 1.5), (16, 2), (20, 3)])}),
            layer(f"{pre}rail-minor-dash", "line", "streets", 15, filter=["all", minor, cond],
                  paint={"line-color": "#ffffff", "line-width": interp([(15, 0.8), (20, 1.5)]),
                         "line-dasharray": [4, 4]}),
            layer(f"{pre}rail", "line", "streets", 8, filter=["all", main, cond],
                  paint={"line-color": step("#787878", [(13, "#707070")]),
                         "line-width": interp([(8, 0.5), (12, 1.5), (13, 3), (16, 3.5), (20, 5)])}),
            layer(f"{pre}rail-dash", "line", "streets", 13, filter=["all", main, cond],
                  paint={"line-color": "#ffffff", "line-width": interp([(13, 1), (16, 1.5), (20, 2)]),
                         "line-dasharray": [8, 8]}),
            layer(f"{pre}subway", "line", "streets", 13, filter=["all", kind_is("subway"), cond],
                  paint={"line-color": "#999999", "line-width": interp([(13, 1.5), (16, 2.5), (20, 4)])}),
            layer(f"{pre}tram", "line", "streets", 12, filter=["all", kind_is("tram", "light_rail"), cond],
                  paint={"line-color": "#6e6e6e", "line-width": interp([(12, 0.8), (14, 1), (16, 2), (20, 3)])}),
            layer(f"{pre}funicular", "line", "streets", 12, filter=["all", kind_is("funicular"), cond],
                  paint={"line-color": "#999999", "line-width": interp([(12, 1.5), (16, 3), (20, 5)])}),
        ]
        return L

    # ------------------------------------------------------------- étiquettes
    def oneway(self):
        major = ["trunk", "primary", "secondary", "tertiary"]
        minor = ["residential", "unclassified", "living_street", "service", "pedestrian"]
        flt = ["all", kind_is(*major, *minor), ["==", ["get", "oneway"], True]]
        return [layer("oneway", "symbol", "streets", 15, filter=flt,
                      layout={"symbol-placement": "line", "symbol-spacing": 120,
                              "icon-image": ["match", ["get", "kind"], major, "oneway-major", "oneway"],
                              "icon-rotate": ["case", ["==", ["get", "oneway_reverse"], True], 180, 0],
                              "icon-rotation-alignment": "map", "icon-padding": 2,
                              "icon-size": linear([(15, 0.7), (18, 1.1)]), "icon-ignore-placement": True},
                      paint={"icon-opacity": 0.8})]

    def street_labels(self):
        b = 1.5 if self.lite else 0  # variante « navigation » : textes plus grands
        halo = 1.6 if self.lite else 1.2
        common = {"symbol-placement": "line", "text-field": ["get", "name"], "text-font": REGULAR,
                  "text-max-angle": 40, "text-padding": 1, "text-letter-spacing": 0.02}
        groups = [
            ("major", ["motorway", "trunk", "primary", "secondary"], 12,
             [(12, 8 + b), (13, 9 + b), (14, 10 + b), (16, 11 + b), (18, 12 + b)], 1),
            ("tertiary", ["tertiary"], 13, [(13, 9 + b), (16, 11 + b), (18, 12 + b)], 2),
            ("minor", ["residential", "unclassified", "living_street", "pedestrian"], 14,
             [(14, 8 + b), (15, 9 + b), (16, 11 + b), (18, 12 + b)], 3),
            ("service", ["service"] + ([] if self.lite else ["track"]), 15,
             [(15, 9 + b), (16, 10 + b), (18, 11 + b)], 4),
        ]
        if not self.lite:
            groups.append(("path", ["footway", "path", "cycleway", "steps", "bridleway"], 16,
                           [(16, 9), (18, 10)], 5))
        L = []
        for name, kinds, minz, sizes, rank in reversed(groups):
            links = [k + "_link" for k in kinds if k in ROADS and ROADS[k][4] == "major"]
            L.append(layer(f"label-street-{name}", "symbol", "street_labels", minz,
                           filter=["all", kind_is(*kinds, *links), ["!=", ["coalesce", ["get", "name"], ""], ""]],
                           layout={**common, "text-size": step(sizes[0][1], sizes[1:]),
                                   "symbol-spacing": 250 if rank <= 2 else 200},
                           paint={"text-color": "#000000" if rank <= 3 else "#333333",
                                  "text-halo-color": "#ffffff", "text-halo-width": halo,
                                  "text-halo-blur": 0.3}))
        return L

    def street_area_labels(self):
        return [layer("label-pedestrian-area", "symbol", "streets_polygons_labels", 15,
                      filter=["!=", ["coalesce", ["get", "name"], ""], ""],
                      layout={"text-field": ["get", "name"], "text-font": REGULAR,
                              "text-size": step(10, [(16, 11), (18, 12)]), "text-max-width": 8,
                              "text-padding": 4},
                      paint={"text-color": "#444444", "text-halo-color": HALO, "text-halo-width": 1.5})]

    def water_labels(self):
        return [
            layer("label-waterway", "symbol", "water_lines_labels", 12,
                  filter=["!=", ["coalesce", ["get", "name"], ""], ""],
                  layout={"symbol-placement": "line", "text-field": ["get", "name"], "text-font": ITALIC,
                          "text-size": step(10, [(14, 11), (16, 12)]), "symbol-spacing": 400,
                          "text-max-angle": 30, "text-letter-spacing": 0.05},
                  paint={"text-color": WATER_TEXT, "text-halo-color": HALO, "text-halo-width": 1.2}),
            layer("label-water", "symbol", "water_polygons_labels", 13,
                  filter=["all", ["!=", ["coalesce", ["get", "name"], ""], ""],
                          [">=", ["coalesce", ["get", "way_area"], 0], 5000]],
                  layout={"text-field": ["get", "name"], "text-font": ITALIC,
                          "text-size": step(10, [(14, 11), (16, 12)]), "text-max-width": 7,
                          "text-padding": 4},
                  paint={"text-color": WATER_TEXT, "text-halo-color": HALO, "text-halo-width": 1.2}),
        ]

    def housenumbers(self):
        if self.lite:
            return []
        return [layer("label-housenumber", "symbol", "addresses", 16,
                      layout={"text-field": ["coalesce", ["get", "housenumber"], ""], "text-font": REGULAR,
                              "text-size": step(9, [(17, 10)]), "text-padding": 1},
                      paint={"text-color": "#666666", "text-halo-color": HALO, "text-halo-width": 1})]

    def pois(self):
        tiers = POI_TIERS_LITE if self.lite else POI_TIERS_FULL
        text_color = ["case"]
        for keys, color in POI_TEXT:
            text_color += [["in", POI_KEY, ["literal", keys]], color]
        text_color += [["==", ["slice", POI_KEY, 0, 5], "shop-"], SHOP_TEXT, DEFAULT_TEXT]
        religion = ["match", get("religion"),
                    "christian", "religion-christian", "jewish", "religion-jewish",
                    "muslim", "religion-muslim", "buddhist", "religion-buddhist",
                    "amenity-place_of_worship"]
        known = sorted({k for ks in tiers.values() for k in ks} - {"shop-generic"})
        L = []
        for z in sorted(tiers, reverse=True):  # palier haut en dessous : les POI majeurs sont placés en premier
            keys = tiers[z]
            generic = "shop-generic" in keys
            keys = [k for k in keys if k != "shop-generic"]
            cond = ["in", POI_KEY, ["literal", keys]]
            if generic:  # commerces sans icône dédiée : petit point violet
                cond = ["any", cond, ["all", ["!=", get("shop"), ""], ["!", ["in", POI_KEY, ["literal", known]]],
                                      ["==", get("amenity"), ""]]]
            # tourism=information : seulement les offices de tourisme (pas les panneaux)
            flt = ["all", cond, ["any", ["!=", POI_KEY, "tourism-information"], ["==", get("information"), "office"]]]
            icon = ["case",
                    ["==", POI_KEY, "amenity-place_of_worship"], religion,
                    ["in", POI_KEY, ["literal", known]], POI_KEY,
                    "shop-generic"]
            label_z = max(z + 1, 16)
            L.append(layer(f"poi-z{z}", "symbol", "pois", z, filter=flt,
                           layout={"icon-image": icon, "icon-size": step(0.9, [(16, 1)]),
                                   "icon-padding": 2,
                                   "text-field": step("", [(label_z, ["coalesce", ["get", "name"], ""])]),
                                   "text-font": REGULAR, "text-size": 10, "text-max-width": 7,
                                   "text-anchor": "top", "text-offset": [0, 0.9], "text-optional": True,
                                   "text-padding": 2,
                                   "symbol-sort-key": ["case", ["!=", ["coalesce", ["get", "name"], ""], ""], 0, 1]},
                           paint={"text-color": text_color, "text-halo-color": HALO, "text-halo-width": 1.2}))
        return L

    def transit(self):
        name = ["coalesce", ["get", "name"], ""]
        major = ["any", ["in", "Gare", name], ["==", ["slice", name, 0, 6], "Paris "]]
        L = []
        if not self.lite:
            L.append(layer("transit-bus-stop", "symbol", "public_transport", 16, filter=kind_is("bus_stop"),
                           layout={"icon-image": "pt-bus_stop", "icon-size": 0.9, "icon-padding": 1},
                           paint={"icon-opacity": 0.9}))
        L += [
            layer("transit-tram-stop", "symbol", "public_transport", 14, filter=kind_is("tram_stop"),
                  layout={"icon-image": "pt-tram_stop",
                          "text-field": step("", [(16, name)]), "text-font": REGULAR, "text-size": 10,
                          "text-anchor": "top", "text-offset": [0, 0.6], "text-optional": True,
                          "text-max-width": 7},
                  paint={"text-color": STATION_TEXT, "text-halo-color": HALO, "text-halo-width": 1.2}),
            layer("transit-other", "symbol", "public_transport", 14,
                  filter=kind_is("ferry_terminal", "helipad", "bus_station"),
                  layout={"icon-image": ["concat", "pt-", ["get", "kind"]],
                          "text-field": step("", [(15, name)]), "text-font": REGULAR, "text-size": 10,
                          "text-anchor": "top", "text-offset": [0, 0.9], "text-optional": True,
                          "text-max-width": 7},
                  paint={"text-color": "#8461c4", "text-halo-color": HALO, "text-halo-width": 1.2}),
            layer("transit-subway", "symbol", "public_transport", 13,
                  filter=["all", kind_is("station"), ["!", major]],
                  layout={"icon-image": "pt-subway", "icon-size": step(0.8, [(15, 1)]),
                          "text-field": step("", [(14, name)]), "text-font": BOLD,
                          "text-size": step(10 + (1 if self.lite else 0), [(15, 11 + (1 if self.lite else 0))]),
                          "text-anchor": "top", "text-offset": [0, 0.5], "text-optional": True,
                          "text-max-width": 7, "text-padding": 3},
                  paint={"text-color": STATION_TEXT, "text-halo-color": HALO, "text-halo-width": 1.5}),
            layer("transit-station", "symbol", "public_transport", 11,
                  filter=["all", kind_is("station"), major],
                  layout={"icon-image": "pt-station", "icon-size": step(0.7, [(12, 0.9), (14, 1.1)]),
                          "text-field": step("", [(12, name)]), "text-font": BOLD,
                          "text-size": step(10, [(14, 11), (16, 12)]),
                          "text-anchor": "top", "text-offset": [0, 0.6], "text-optional": True,
                          "text-max-width": 8, "text-padding": 3,
                          "icon-allow-overlap": True},
                  paint={"text-color": STATION_TEXT, "text-halo-color": HALO, "text-halo-width": 1.5}),
        ]
        return L

    def junctions(self):
        if self.lite:
            return []
        return [layer("label-junction", "symbol", "street_labels_points", 15,
                      filter=kind_is("motorway_junction"),
                      layout={"text-field": ["coalesce", ["get", "name"], ["get", "ref"], ""],
                              "text-font": REGULAR, "text-size": 9, "text-max-width": 7},
                      paint={"text-color": "#960000", "text-halo-color": HALO, "text-halo-width": 1})]

    def places(self):
        name = ["coalesce", ["get", "name"], ""]
        pop = ["coalesce", ["get", "population"], 0]
        big = ["all", kind_is("suburb"), [">=", pop, 10000]]   # arrondissements
        small = ["all", kind_is("suburb"), ["<", pop, 10000]]  # quartiers
        lite = self.lite
        return [
            layer("place-locality", "symbol", "place_labels", 15, filter=kind_is("locality"),
                  layout={"text-field": name, "text-font": REGULAR, "text-size": 10, "text-max-width": 7},
                  paint={"text-color": PLACENAMES_LIGHT, "text-halo-color": "#ffffff", "text-halo-width": 1.2}),
            layer("place-neighbourhood", "symbol", "place_labels", 14, 17 if lite else 20,
                  filter=kind_is("neighbourhood"),
                  layout={"text-field": name, "text-font": REGULAR, "text-size": step(10, [(15, 12)]),
                          "text-max-width": 7, "text-padding": 6},
                  paint={"text-color": step(PLACENAMES, [(15, PLACENAMES_LIGHT)]),
                         "text-halo-color": "#ffffff", "text-halo-width": 1.5}),
            layer("place-quarter", "symbol", "place_labels", 13, 16,
                  filter=["any", kind_is("quarter"), small],
                  layout={"text-field": name, "text-font": REGULAR,
                          "text-size": step(11, [(14, 12), (15, 14)]), "text-max-width": 7,
                          "text-padding": 8, "symbol-sort-key": ["-", pop]},
                  paint={"text-color": step(PLACENAMES, [(14, PLACENAMES_LIGHT)]),
                         "text-halo-color": "#ffffff", "text-halo-width": 1.5}),
            layer("place-suburb", "symbol", "place_labels", 10, 14 if lite else 16, filter=big,
                  layout={"text-field": name, "text-font": REGULAR,
                          "text-size": step(11, [(12, 12), (13, 14), (15, 15)]), "text-max-width": 6,
                          "text-padding": 10, "symbol-sort-key": ["-", pop]},
                  paint={"text-color": step(PLACENAMES, [(13, PLACENAMES_LIGHT)]),
                         "text-halo-color": step(HALO, [(13, "#ffffff")]), "text-halo-width": 1.5}),
        ]

    # ------------------------------------------------------------- assemblage
    def build(self):
        t_cas, t_fill = self.roads("tunnel")
        g_cas, g_fill = self.roads("ground")
        b_cas, b_fill = self.roads("bridge")
        layers = [
            layer("background", "background", paint={"background-color": LAND}),
            *self.landuse(),
            *self.sites(),
            *self.water(),
            *self.built(),
            layer("ferry", "line", "ferries", 12,
                  paint={"line-color": "#6666ff", "line-dasharray": [6, 4],
                         "line-width": interp([(12, 0.8), (16, 1.5), (20, 2)])}),
            # tunnels
            *self.rail("tunnel"), *t_cas, *t_fill, *self.paths("tunnel"),
            # surface
            layer("pedestrian-area", "fill", "street_polygons", 13,
                  filter=["all", kind_is("pedestrian"), ["!=", ["get", "tunnel"], True]],
                  paint={"fill-color": "#dddde8", "fill-outline-color": "#999999"}),
            *g_cas, *g_fill, *self.paths("ground"), *self.rail("ground"),
            # ponts
            *b_cas, *b_fill, *self.paths("bridge"), *self.rail("bridge"),
            *self.oneway(),
            # étiquettes : la dernière couche est placée en premier (priorité)
            *self.housenumbers(),
            *self.street_area_labels(),
            *self.street_labels(),
            *self.water_labels(),
            *self.junctions(),
            *self.pois(),
            *self.transit(),
            *self.places(),
        ]
        name = "OSM Carto (navigation)" if self.lite else "OSM Carto"
        desc = ("Variante allégée d'OSM Carto pour la navigation : moins de POI, textes de rue plus grands."
                if self.lite else
                "Réplique d'OpenStreetMap Carto (openstreetmap.org) pour le schéma Shortbread, 100 % hors ligne.")
        return {
            "version": 8,
            "name": name,
            "metadata": {"description": desc},
            "center": [2.36, 48.879], "zoom": 14,
            "sources": {"osm": {"type": "vector", "url": "mbtiles://paris.mbtiles",
                                "attribution": "© OpenStreetMap contributors"}},
            "sprite": "assets/sprites/osm-carto",
            "glyphs": "assets/fonts/{fontstack}/{range}.pbf",
            "layers": layers,
        }


# ---------------------------------------------------------------- sortie compacte
W = 110


def one(v):
    return json.dumps(v, ensure_ascii=False, separators=(", ", ": "))


def fmt(v, ind=0):
    pad, pad1 = "  " * ind, "  " * (ind + 1)
    s = one(v)
    if len(pad) + len(s) <= W and not (isinstance(v, dict) and "id" in v and "type" in v):
        return s
    if isinstance(v, dict):
        return "{\n" + ",\n".join(f"{pad1}{json.dumps(k)}: {fmt(x, ind + 1)}" for k, x in v.items()) + f"\n{pad}}}"
    if v and v[0] in ("interpolate", "step"):
        head = 3 if v[0] == "interpolate" else 2
        lines = [", ".join(one(x) for x in v[:head])]
        rest = v[head:]
        if v[0] == "step":
            lines.append(one(rest[0]))
            rest = rest[1:]
        lines += [f"{one(rest[i])}, {one(rest[i + 1])}" for i in range(0, len(rest), 2)]
        return "[\n" + ",\n".join(pad1 + l for l in lines) + f"\n{pad}]"
    return "[\n" + ",\n".join(pad1 + fmt(x, ind + 1) for x in v) + f"\n{pad}]"


if __name__ == "__main__":
    for lite, fname in [(False, "osm-carto.json"), (True, "osm-carto-lite.json")]:
        style = Style(lite).build()
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            f.write(fmt(style) + "\n")
        print(f"{fname}: {len(style['layers'])} couches")
