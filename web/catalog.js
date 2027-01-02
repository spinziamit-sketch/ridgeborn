// Where to go. `id` = a resort that is built (see resorts.js); the rest are a wish list by place name, not partners.
// km: position on the map of Europe (Lambert azimuthal, centred on 10 E 52 N)
const S = (name, region, country, x, y, id) => ({ name, region, country, km: [x, y], id });
export const SPOTS = [
  S('Val Thorens', 'Savoie', 'France', -268.56, -738.52, 'val-thorens'), S('Zermatt', 'Valais', 'Switzerland', -174.42, -662.13, 'zermatt-sunnegga'), S('Les Arcs', 'Savoie', 'France', -250.07, -709.35, 'les-arcs'),
  S('Courchevel', 'Savoie', 'France', -263.74, -725.97, 'courchevel'), S('Chamonix', 'Haute-Savoie', 'France', -243.55, -667.96, 'chamonix'), S("Val d'Isère", 'Savoie', 'France', -236.53, -723.25, 'tignes-val-disere'), S('Verbier', 'Valais', 'Switzerland', -212.48, -652.52, 'verbier'), S('Davos', 'Graubünden', 'Switzerland', -12.99, -578.15),
  S('Ischgl', 'Tyrol', 'Austria', 22.07, -554.79, 'ischgl'), S('Mayrhofen', 'Tyrol', 'Austria', 141.14, -536.40, 'mayrhofen'), S('St. Anton', 'Tyrol', 'Austria', 18.60, -540.14, 'st-anton'), S('Kitzbühel', 'Tyrol', 'Austria', 178.52, -505.33, 'kitzbuehel'),
  S('Cervinia', 'Aosta Valley', 'Italy', -184.02, -671.83), S('Passo Tonale', 'Trentino', 'Italy', 45.16, -638.17, 'tonale'), S('Livigno', 'Lombardy', 'Italy', 9.98, -607.03), S('Cortina', 'Veneto', 'Italy', 164.29, -604.67),
  S('Hemsedal', 'Buskerud', 'Norway', -79.02, 987.40), S('Trysil', 'Innlandet', 'Norway', 121.49, 1037.41), S('Geilo', 'Buskerud', 'Norway', -98.56, 950.07),
  S('Gudauri', 'Mtskheta-Mtianeti', 'Georgia', 2731.69, -413.71, 'gudauri'), S('Bansko', 'Pirin', 'Bulgaria', 1117.77, -1028.03, 'bansko'),
  S('Alpe d\'Huez', 'Isère', 'France', -308.48, -758.23, 'alpe-dhuez'),
  S('Les Deux Alpes', 'Isère', 'France', -304.30, -769.56, 'les-deux-alpes'),
];
export const LANDS = [['All mountains', { x: 1230, y: -690, d: 3300, p: 50, yaw: 0 }], ['The Alps', { x: -60, y: -655, d: 800, p: 42, yaw: 4 }], ['France', { x: -245, y: -700, d: 380, p: 39, yaw: 2 }], ['Switzerland', { x: -120, y: -620, d: 440, p: 39, yaw: 2 }], ['Austria', { x: 100, y: -528, d: 430, p: 39, yaw: 2 }], ['Italy', { x: 0, y: -640, d: 620, p: 40, yaw: 2 }], ['Bulgaria', { x: 1080, y: -1000, d: 560, p: 40, yaw: 0 }], ['Georgia', { x: 2650, y: -430, d: 620, p: 40, yaw: 0 }], ['Norway', { x: 0, y: 990, d: 560, p: 40, yaw: 0 }]];
