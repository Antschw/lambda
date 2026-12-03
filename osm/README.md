# OSM – styles Mapbox/MapLibre hors ligne pour Paris

Trois feuilles de style (spécification Mapbox/MapLibre GL v8) pour l'extrait vectoriel
`paris.mbtiles` (schéma *Shortbread*, zooms 0 à 14). Les deux nouvelles fonctionnent
**entièrement hors ligne** : polices, icônes, tuiles et bibliothèque de rendu sont dans le dépôt.

| Fichier                   | Contenu                                                                                     |
|---------------------------|---------------------------------------------------------------------------------------------|
| `osm-carto.json`          | **Réplique d'OSM Carto** (le style d'openstreetmap.org) : toutes les couches, POI, numéros   |
| `osm-carto-lite.json`     | **Variante « navigation »** : même rendu, allégé et plus lisible                             |
| `osm-streets-parks.json`  | Première itération, inchangée : rues et parcs seulement, sans libellés                       |
| `paris.mbtiles`           | Extrait OpenStreetMap (Geofabrik, Shortbread), Paris 1er–3e, 9e–10e, 18e–20e, z0–14         |
| `config.json`             | Configuration [TileServer GL](https://github.com/maptiler/tileserver-gl) prête à l'emploi    |
| `viewer.html`             | Visionneuse locale (sélecteur de style), servie par `tools/serve.py`                         |
| `assets/`                 | Polices, sprite et MapLibre GL JS embarqués (voir plus bas)                                  |
| `tools/`                  | Générateur des styles, construction du sprite, serveur local, icônes SVG sources            |
| `docs/`                   | Captures de vérification (comparaison avec openstreetmap.org, Carto vs navigation)          |

## Lancer la carte hors ligne

### Option 1 : serveur Python inclus (aucune installation)

```bash
python3 osm/tools/serve.py
```

Puis ouvrir <http://localhost:8080/> (options : `--port`, `--host`, `--mbtiles`).
Le script n'utilise que la bibliothèque standard Python. Il sert les tuiles du fichier `.mbtiles`
sur `/tiles/{z}/{x}/{y}.pbf` et les styles sur `/styles/<nom>.json`, avec les URL de source,
de polices et de sprite réécrites vers lui-même. `viewer.html` charge MapLibre depuis
`assets/vendor/`. Aucune requête ne sort de la machine.

### Option 2 : TileServer GL

```bash
cd osm
npx tileserver-gl-light --config config.json --port 8080
```

Ou avec Docker : `docker run --rm -v "$PWD/osm:/data" -p 8080:8080 maptiler/tileserver-gl-light --config config.json`.
Les styles sont alors servis sur `http://localhost:8080/styles/osm-carto/style.json`
(et `osm-carto-lite`, `osm-streets-parks`). Seule l'installation du paquet demande Internet ;
le service lui-même tourne hors ligne. Testé avec tileserver-gl-light 5.7.0.

### Conventions dans les fichiers de style

| Clé       | Valeur                                    | Résolution                                                                 |
|-----------|-------------------------------------------|----------------------------------------------------------------------------|
| `sources` | `mbtiles://paris.mbtiles`                 | TileServer GL : id de données de `config.json` ; `serve.py` : `/tiles/…`   |
| `glyphs`  | `assets/fonts/{fontstack}/{range}.pbf`    | chemin relatif au dossier `osm/` (TileServer GL : `paths.fonts`)           |
| `sprite`  | `assets/sprites/osm-carto`                | chemin relatif au dossier `osm/` (TileServer GL : `paths.sprites` = `.`)   |

Les styles ne contiennent **aucune URL `http(s)://`**. Pour un autre serveur de tuiles (Martin, etc.),
remplacer la source par `{"type": "vector", "tiles": ["http://<serveur>/{z}/{x}/{y}.pbf"], "maxzoom": 14}`
et rendre `glyphs` et `sprite` absolus vers l'endroit où `assets/` est servi.

## Les deux nouveaux styles

Couleurs, largeurs, polices et seuils de zoom sont repris des sources d'OSM Carto
(`roads.mss`, `landcover.mss`, `amenity-points.mss`, `placenames.mss`, `stations.mss`…),
puis transposés sur les couches Shortbread.

**Échelle :** un zoom MapLibre *z* (tuiles de 512 px) montre la même échelle que le zoom *z+1* des
tuiles raster d'openstreetmap.org (256 px). Les seuils Carto « zoom ≥ N » sont donc décalés à N−1.

### Contenu commun

| Thème                | Couches Shortbread                          | Rendu Carto                                                               |
|----------------------|---------------------------------------------|---------------------------------------------------------------------------|
| Occupation du sol    | `land`, `sites`                             | résidentiel `#e0dfdf`, commerce `#f2dad9`, industrie/rail `#ebdbe8`, forêt `#add19e`, pelouses `#cdebb0`, parcs `#c8facc`, jeux `#dffce2`, cimetières `#aacbaf`, écoles/hôpitaux `#ffffe5`, parkings `#eeeeee`… |
| Eau                  | `water_polygons`, `ocean`, `water_lines`    | `#aad3df`, largeurs de rivière/canal/ruisseau Carto, canaux couverts en pointillés |
| Bâti                 | `buildings`, `bridges`, `pier_*`, `dam_*`   | bâtiments `#d9d0c9` / contour `#b9a99c`, ponts `#b8b8b8`, jetées couleur du sol |
| Routes               | `streets`                                   | mêmes couleurs et largeurs que `osm-streets-parks.json`, tunnels et ponts, sens uniques (flèches, z15+) |
| Chemins              | `streets`                                   | trottoirs/sentiers saumon, pistes cyclables bleues, escaliers, z15+ (Carto masque les trottoirs avant son z16) |
| Voies ferrées        | `streets` (`rail`, `subway`, `tram`, `funicular`) | rail gris à tirets blancs, voies de service plus fines, tram, funiculaire, métro en tunnel |
| Surfaces piétonnes   | `street_polygons`                           | `#dddde8`, contour `#999`                                                 |
| Ferries              | `ferries`                                   | tirets `#6666ff`                                                          |

### Libellés et priorités

L'ordre des couches fixe la priorité de placement : la dernière couche est placée en premier.

1. **Lieux** (`place_labels`) : arrondissements (population ≥ 10 000) de z10 à z16, quartiers de z13 à z16,
   `neighbourhood` à partir de z14, `locality` (portes) à partir de z15. Noir puis gris `#777` comme Carto.
2. **Transports** (`public_transport`) : grandes gares (nom contenant « Gare » ou commençant par « Paris »)
   par un carré `#7981b0` dès z11 et un nom à partir de z12 ; stations de métro dès z13 et leur nom dès z14 ;
   tram dès z14 ; gares routières, ferries et hélistations dès z14 ; arrêts de bus dès z16 (style complet seulement).
   Shortbread ne distingue pas gare et station de métro, d'où cette heuristique sur le nom.
3. **POI** (`pois`) : icônes Carto colorées par catégorie (restauration `#c77400`, santé `#bf0000`,
   commerces `#ac39ac`, hébergement/transport `#0092da`, culture et services `#734a08`…), par paliers :

   | Zoom | `osm-carto.json`                                                                 | `osm-carto-lite.json`                            |
   |------|-----------------------------------------------------------------------------------|--------------------------------------------------|
   | 14   | hôpitaux, musées, châteaux, monuments                                             | —                                                |
   | 15   | théâtres, cinémas, bibliothèques, mairies, police, lieux de culte, marchés, supermarchés, points de vue | hôpitaux, musées, monuments, théâtres, cinémas, bibliothèques, mairies, police, lieux de culte, marchés, supermarchés, points de vue |
   | 16   | restaurants, cafés, bars, hôtels, pharmacies, banques, poste, commerces à icône, œuvres d'art, mémoriaux… | pharmacies, poste, hôtels |
   | 17   | distributeurs, toilettes, commerces sans icône (point violet)                     | —                                                |

   Les noms s'affichent à partir de z16 et restent facultatifs (`text-optional`) : en cas de collision, l'icône reste.
4. Noms d'eau (italique `#4d80b3`), puis **noms de rues** le long des voies : grands axes dès z12 (8 px),
   rues tertiaires dès z13, rues résidentielles dès z14, voies de service dès z15, chemins dès z16 (complet).
5. Noms des places piétonnes (`streets_polygons_labels`) dès z15, numéros d'adresse dès z16 (complet).

**Micro-détails exclus volontairement :** bancs, corbeilles, points de recyclage, bornes incendie,
boîtes aux lettres, distributeurs automatiques, défibrillateurs, téléphones d'urgence, panneaux et cartes
d'information, abris, parkings vélo, autopartage, fontaines, points d'eau potable, bureaux (`office`).
Lampadaires, bornes et arbres isolés ne figurent pas dans les tuiles Shortbread.

**Limite des données :** Shortbread ne fournit pas le nom des parcs (`land` n'a qu'un `kind`).
Les noms de places, esplanades et jardins piétons viennent de `streets_polygons_labels`.

### Différences entre les deux styles

| Aspect                    | `osm-carto.json` (réplique)             | `osm-carto-lite.json` (navigation)                  |
|---------------------------|------------------------------------------|-----------------------------------------------------|
| POI                       | ~80 types, de z14 à z17                  | ~20 repères utiles, à partir de z15                 |
| Noms de rues              | tailles Carto (8–12 px)                  | +1,5 px, halo plus épais                            |
| Chemins et trottoirs      | à partir de z15                          | à partir de z16                                     |
| Métro en tunnel           | tirets gris                              | masqué                                              |
| Arrêts de bus, n° d'adresse, sorties d'autoroute | oui              | non                                                 |
| Bâti et occupation du sol | couleurs Carto pleines                   | atténués (bâti plus clair, résidentiel à 60 %)      |
| Libellés de lieux         | jusqu'à z16–z20                          | s'effacent plus tôt pour laisser la place aux rues  |

## Vérification

- Les trois styles sont validés sans erreur par `gl-style-validate` (`@maplibre/maplibre-gl-style-spec` 27).
- Rendu MapLibre GL JS 6.20 dans Chromium headless (Playwright) à z11, z13, z14, z15,5 et z17, avec
  **toute requête non locale bloquée** : 0 requête externe et 0 erreur HTTP. La même chose a été
  vérifiée via TileServer GL light 5.7.0.
- `docs/comparaison-osm-org-z14.jpg` : tuiles officielles openstreetmap.org (z15 raster) contre les deux
  styles à la même échelle (MapLibre z14), autour du bassin de la Villette.
- `docs/carto-vs-lite-*.jpg` : les deux styles côte à côte à chaque zoom testé.
- Aux petits zooms (≤ z11), les polygones coupés au bord de l'extrait forment des artefacts.
  `viewer.html` voile donc tout ce qui sort de l'emprise du fichier.

## Régénérer

```bash
python3 osm/tools/gen_styles.py        # réécrit osm-carto.json et osm-carto-lite.json
node osm/tools/build_sprite.js         # réécrit assets/sprites/osm-carto{,@2x}.{png,json} (Playwright)
```

## Contenu de `assets/` et licences

| Chemin                          | Contenu                                                            | Licence |
|---------------------------------|--------------------------------------------------------------------|---------|
| `assets/fonts/Noto Sans {Regular,Medium,Italic}/` | glyphes PBF (256 plages chacune), générés par [maplibre/font-maker](https://github.com/maplibre/font-maker) et publiés par [protomaps/basemaps-assets](https://github.com/protomaps/basemaps-assets) | SIL Open Font License 1.1 (`assets/fonts/OFL.txt`) |
| `assets/sprites/osm-carto*`     | 95 icônes en 1x et 2x, rendues depuis `tools/icons/`               | CC0 1.0 (icônes OSM Carto) |
| `tools/icons/`                  | SVG d'[OpenStreetMap Carto](https://github.com/gravitystorm/openstreetmap-carto) | CC0 1.0 (`tools/icons/LICENSE.txt`) |
| `assets/vendor/maplibre-gl/`    | MapLibre GL JS 6.20.0 (ESM + CSS)                                  | BSD 3-Clause (`assets/vendor/maplibre-gl/LICENSE.txt`) |
| `paris.mbtiles`                 | données OpenStreetMap                                              | ODbL 1.0 — « © OpenStreetMap contributors » |
| `docs/comparaison-osm-org-z14.jpg` | contient des tuiles openstreetmap.org                           | © OpenStreetMap contributors, CC BY-SA 2.0 |

Le rendu cartographique d'OSM Carto, dont s'inspirent les styles, est lui aussi sous CC0.
Les styles de ce dossier affichent l'attribution « © OpenStreetMap contributors », exigée par l'ODbL.
