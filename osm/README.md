# OSM – rues et parcs

| Fichier                  | Contenu                                                                                   |
|--------------------------|-------------------------------------------------------------------------------------------|
| `paris.mbtiles`          | Extrait OpenStreetMap vectoriel (schéma *Shortbread*, Geofabrik), Paris 9e/10e/19e, z0–14 |
| `osm-streets-parks.json` | Feuille de style Mapbox/MapLibre (spec v8) n'affichant **que les rues et les parcs**      |

Les couleurs et largeurs reprennent le style officiel d'openstreetmap.org (*OpenStreetMap Carto*).

## Ce qui est dessiné

- **Fond** `#f2efe9` (couleur du sol OSM).
- **Parcs** (couche `land`) : `park` `#c8facc`, `playground` / `recreation_ground` `#dffce2`,
  `garden` / `grass` / `village_green` `#cdebb0`.
- **Rues** (couche `streets`, hors voies ferrées) : un liseré (*casing*) sous un remplissage, par classe :

  | Classe                          | Remplissage | Liseré    |
  |---------------------------------|-------------|-----------|
  | motorway                        | `#e892a2`   | `#dc2a67` |
  | trunk                           | `#f9b29c`   | `#c84e2f` |
  | primary                         | `#fcd6a4`   | `#a06b00` |
  | secondary                       | `#f7fabf`   | `#707d05` |
  | tertiary                        | `#ffffff`   | `#8f8f8f` |
  | residential / unclassified      | `#ffffff`   | `#bbbbbb` |
  | living_street                   | `#ededed`   | `#c4c4c4` |
  | pedestrian (lignes et surfaces) | `#dddde8`   | `#999999` |
  | service                         | `#ffffff`   | `#bbbbbb` |

  Bretelles (`link`) et voies de service secondaires (parkings, allées privées) sont plus fines ;
  tunnels : liseré en pointillés et remplissage éclairci ; ponts : liseré noir.
- **Chemins** (à partir de z15, z14 pour `track`) en pointillés : `footway`/`path` saumon `#fa8072`,
  `cycleway` bleu `#0000ff`, `steps` saumon serré, `bridleway` vert `#008000`, `track` brun `#996600`.

Pas de libellés, bâtiments, eau, ni voies ferrées.

## Source

La source pointe sur `mbtiles://paris.mbtiles`, la convention de
[TileServer GL](https://github.com/maptiler/tileserver-gl) : il remplace cette URL par celle
qui sert les tuiles du fichier. Avec un autre serveur de tuiles (Martin, etc.), remplacer la source par :

```json
"osm": {"type": "vector", "tiles": ["http://<serveur>/{z}/{x}/{y}.pbf"], "maxzoom": 14}
```

Les tuiles s'arrêtent à z14 ; aux zooms supérieurs elles sont agrandies (*overzoom*) par le moteur de rendu.

Données © OpenStreetMap contributors, licence ODbL 1.0.
