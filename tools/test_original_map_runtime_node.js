const assert = require("node:assert/strict");
global.window = {
  PPT_ORIGINAL_MAP_CATALOG: {
    objectNames: ["Tile00_Ground/Grass00", "Tile00_Box/BoxGray"],
    maps: [{
      name: "RuntimeFixture", width: 2, height: 1, maxPlayer: 2, maxTeam: 2,
      spawns: [{ col: 0, row: 0 }, { col: 1, row: 0 }],
      itemTable: { itemSpawnProb: 0, weightOverrides: [], fixedItems: [] },
      sourceSha256: "fixture-sha",
      cells: [
        [-1, 0, "EMPTY", 0, 1, 1, false, false],
        [0, 1, "BOX", 1, 1, 1, false, false]
      ]
    }]
  },
  PPT_ORIGINAL_MAP_THEME_ASSETS: {
    resources: {
      "Tile00/Grass00.bin": { static: "original-bytes", adjust: null },
      "Tile00/BoxGray.bin": { static: "original-bytes", adjust: null }
    },
    objects: {
      "Tile00_Ground/Grass00": {
        Default: { resource: "Tile00/Grass00.bin", steps: [{ frameIndex: 0, delayTicks: 10 }] }
      },
      "Tile00_Box/BoxGray": {
        Default: { resource: "Tile00/BoxGray.bin", steps: [{ frameIndex: 0, delayTicks: 10 }] }
      }
    }
  },
  PPTSpriteV2: {
    buildAnimations(bundle) {
      const [name, entry] = Object.entries(bundle.sprites)[0];
      return { [name]: { canvases: [{ source: entry.static }] } };
    }
  }
};
require("../web/original-map-runtime.js");
const prepared = window.PPTOriginalMapRuntime.prepare("RuntimeFixture");
assert.equal(prepared.width, 2);
assert.equal(prepared.height, 1);
assert.equal(prepared.cells[1].blockName, "Tile00_Box/BoxGray");
assert.equal(prepared.missing.length, 0);
assert.equal(prepared.frame("Tile00_Box/BoxGray", "Default", 100).source, "original-bytes");
assert.equal(window.PPTOriginalMapRuntime.cacheSize(), 2);
console.log("Original map runtime object resolution, Sprite v2 cache, and ObjectTable frame timing passed");
