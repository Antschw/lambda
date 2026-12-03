// Construit le sprite osm/assets/sprites/osm-carto{,@2x}.{png,json} à partir des
// icônes SVG d'OpenStreetMap Carto (CC0) rangées dans osm/tools/icons/.
// Chaque icône est rendue dans Chromium (Playwright), teintée avec la couleur de
// sa catégorie Carto (amenity-points.mss), puis empaquetée en 1x et 2x.
//
//   node osm/tools/build_sprite.js
//
// Playwright doit pouvoir lancer Chromium (aucun accès réseau nécessaire).
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ICONS = path.join(__dirname, "icons");
const OUT = path.join(__dirname, "..", "assets", "sprites");

// Couleurs OpenStreetMap Carto (style/amenity-points.mss, stations.mss, roads.mss)
const C = {
  gastronomy: "#c77400", brown: "#734a08", health: "#bf0000", shop: "#ac39ac",
  transport: "#0092da", religious: "#000000", leisure: "#0c8416", air: "#8461c4",
  station: "#7981b0", oneway: "#555555", onewayMajor: "#543800",
};

// nom de l'icône dans le sprite -> [fichier SVG, couleur]
const MAP = {
  "amenity-restaurant": ["amenity/restaurant", C.gastronomy],
  "amenity-cafe": ["amenity/cafe", C.gastronomy],
  "amenity-fast_food": ["amenity/fast_food", C.gastronomy],
  "amenity-bar": ["amenity/bar", C.gastronomy],
  "amenity-pub": ["amenity/pub", C.gastronomy],
  "amenity-ice_cream": ["amenity/ice_cream", C.gastronomy],
  "amenity-bank": ["amenity/bank", C.brown],
  "amenity-atm": ["amenity/atm", C.brown],
  "amenity-post_office": ["amenity/post_office", C.brown],
  "amenity-police": ["amenity/police", C.brown],
  "amenity-townhall": ["amenity/town_hall", C.brown],
  "amenity-library": ["amenity/library", C.brown],
  "amenity-theatre": ["amenity/theatre", C.brown],
  "amenity-cinema": ["amenity/cinema", C.brown],
  "amenity-arts_centre": ["amenity/arts_centre", C.brown],
  "amenity-community_centre": ["amenity/community_centre", C.brown],
  "amenity-courthouse": ["amenity/courthouse", C.brown],
  "amenity-nightclub": ["amenity/nightclub", C.brown],
  "amenity-fire_station": ["amenity/firestation", C.brown],
  "amenity-toilets": ["amenity/toilets", C.brown],
  "amenity-marketplace": ["shop/marketplace", C.brown],
  "amenity-car_wash": ["amenity/car_wash", C.transport],
  "amenity-pharmacy": ["amenity/pharmacy", C.health],
  "amenity-hospital": ["amenity/hospital", C.health],
  "amenity-clinic": ["amenity/hospital", C.health],
  "amenity-doctors": ["amenity/doctors", C.health],
  "amenity-dentist": ["amenity/dentist", C.health],
  "amenity-veterinary": ["amenity/veterinary", C.health],
  "amenity-bicycle_rental": ["amenity/rental_bicycle", C.transport],
  "amenity-car_rental": ["amenity/rental_car", C.transport],
  "amenity-place_of_worship": ["amenity/place_of_worship", C.religious],
  "religion-christian": ["religion/christian", C.religious],
  "religion-jewish": ["religion/jewish", C.religious],
  "religion-muslim": ["religion/muslim", C.religious],
  "religion-buddhist": ["religion/buddhist", C.religious],
  "tourism-hotel": ["tourism/hotel", C.transport],
  "tourism-hostel": ["tourism/hostel", C.transport],
  "tourism-guest_house": ["tourism/guest_house", C.transport],
  "tourism-museum": ["tourism/museum", C.brown],
  "tourism-artwork": ["tourism/artwork", C.brown],
  "tourism-viewpoint": ["tourism/viewpoint", C.brown],
  "tourism-information": ["tourism/office", C.brown],
  "tourism-picnic_site": ["tourism/picnic", C.brown],
  "historic-memorial": ["historic/memorial", C.brown],
  "historic-monument": ["historic/monument", C.brown],
  "historic-castle": ["historic/castle", C.brown],
  "historic-archaeological_site": ["historic/archaeological_site", C.brown],
  "leisure-playground": ["leisure/playground", C.leisure],
  "leisure-sports_centre": ["leisure/fitness", C.leisure],
  "site-parking": ["amenity/parking", C.transport],
  "pt-bus_stop": ["highway/bus_stop", C.transport],
  "pt-bus_station": ["amenity/bus_station", C.transport],
  "pt-ferry_terminal": ["amenity/ferry", C.air],
  "pt-helipad": ["amenity/helipad", C.air],
  "oneway": ["misc/oneway", C.oneway],
  "oneway-major": ["misc/oneway", C.onewayMajor],
};
for (const s of ["alcohol", "bakery", "beauty", "beverages", "bicycle", "butcher", "car", "chemist",
  "clothes", "computer", "convenience", "department_store", "florist", "furniture", "garden_centre",
  "gift", "greengrocer", "hairdresser", "jewelry", "laundry", "mobile_phone", "newsagent", "optician",
  "outdoor", "shoes", "sports", "stationery", "supermarket", "toys", "travel_agency", "video"]) {
  MAP[`shop-${s}`] = [`shop/${s}`, C.shop];
}
MAP["shop-doityourself"] = ["shop/diy", C.shop];
MAP["shop-hardware"] = ["shop/diy", C.shop];
MAP["shop-mall"] = ["shop/department_store", C.shop];
MAP["shop-dry_cleaning"] = ["shop/laundry", C.shop];

// Formes simples (Carto les dessine avec des « markers »): [svg, largeur, hauteur]
const sq = (w, fill, stroke) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${w}"><rect x="0.5" y="0.5" width="${w - 1}" height="${w - 1}" fill="${fill}"${stroke ? ` stroke="${stroke}"` : ""}/></svg>`;
const dot = (w, fill) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${w}"><circle cx="${w / 2}" cy="${w / 2}" r="${w / 2 - 0.5}" fill="${fill}"/></svg>`;
const SHAPES = {
  "pt-station": sq(9, C.station),          // gare (railway=station), z12+
  "pt-subway": sq(7, C.station),           // station de métro, z14+
  "pt-tram_stop": sq(5, C.station),        // arrêt de tram, z15+
  "shop-generic": dot(6, C.shop),          // commerce sans icône dédiée
};

(async () => {
  const items = [];
  for (const [name, [file, color]] of Object.entries(MAP)) {
    items.push({ name, svg: fs.readFileSync(path.join(ICONS, file + ".svg"), "utf8"), color });
  }
  for (const [name, svg] of Object.entries(SHAPES)) items.push({ name, svg, color: null });

  const browser = await chromium.launch();
  const page = await browser.newPage();
  fs.mkdirSync(OUT, { recursive: true });
  for (const ratio of [1, 2]) {
    const res = await page.evaluate(async ({ items, ratio }) => {
      const load = (svg) => new Promise((ok, ko) => {
        const img = new Image();
        img.onload = () => ok(img); img.onerror = ko;
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
      });
      const pad = 1 * ratio, sheetW = 256 * ratio;
      const rendered = [];
      for (const it of items) {
        const img = await load(it.svg);
        const w = Math.ceil(img.width * ratio), h = Math.ceil(img.height * ratio);
        const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
        const g = cv.getContext("2d");
        g.drawImage(img, 0, 0, w, h);
        if (it.color) { g.globalCompositeOperation = "source-in"; g.fillStyle = it.color; g.fillRect(0, 0, w, h); }
        rendered.push({ name: it.name, cv, w, h });
      }
      // empaquetage par étagères, du plus haut au plus bas
      rendered.sort((a, b) => b.h - a.h || a.name.localeCompare(b.name));
      let x = 0, y = 0, rowH = 0;
      const index = {};
      for (const r of rendered) {
        if (x + r.w > sheetW) { x = 0; y += rowH + pad; rowH = 0; }
        r.x = x; r.y = y; x += r.w + pad; rowH = Math.max(rowH, r.h);
      }
      const sheet = document.createElement("canvas");
      sheet.width = sheetW; sheet.height = y + rowH;
      const g = sheet.getContext("2d");
      for (const r of rendered.sort((a, b) => a.name.localeCompare(b.name))) {
        g.drawImage(r.cv, r.x, r.y);
        index[r.name] = { x: r.x, y: r.y, width: r.w, height: r.h, pixelRatio: ratio };
      }
      return { png: sheet.toDataURL("image/png").split(",")[1], index };
    }, { items, ratio });
    const suffix = ratio === 1 ? "" : `@${ratio}x`;
    fs.writeFileSync(path.join(OUT, `osm-carto${suffix}.png`), Buffer.from(res.png, "base64"));
    fs.writeFileSync(path.join(OUT, `osm-carto${suffix}.json`), JSON.stringify(res.index, null, 1) + "\n");
    console.log(`osm-carto${suffix}: ${Object.keys(res.index).length} icônes`);
  }
  await browser.close();
})();
