const assert = require("node:assert/strict");
global.window = {
  PPT_ORIGINAL_MAP_CATALOG: {
    objectNames: ["Tile00_Ground/Grass00", "Tile00_Box/BoxGray"],
    maps: [{
      name: "RuntimeFixture", width: 2, height: 1, maxPlayer: 4, maxTeam: 2,
      spawns: [{ col: 0, row: 0 }, { col: 1, row: 0 }, { col: 0, row: 0 }, { col: 1, row: 0 }],
      itemTable: { itemSpawnProb: 0, weightOverrides: [], fixedItems: [{ itemName: "Item/ItemBomb", col: 1, row: 0, probability: 100 }, { itemName: "Item/ItemBomb", col: 0, row: 0, probability: 100 }] },
      sourceSha256: "fixture-sha",
      cells: [
        [0, -1, "EMPTY", 0, 1, 1, false, false],
        [0, 1, "MOVABLE_BOX", 1, 1, 1, true, false]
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
        Idle: { resource: "Tile00/Grass00.bin", steps: [{ frameIndex: 0, delayTicks: 10 }] }
      },
      "Tile00_Box/BoxGray": {
        Default: { resource: "Tile00/BoxGray.bin", steps: [{ frameIndex: 0, delayTicks: 10 }] },
        Broken: { resource: "Tile00/BoxGray.bin", steps: [{ frameIndex: 0, delayTicks: 3 }, { frameIndex: 0, delayTicks: 7 }] }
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
global.window.PPT_ORIGINAL_ITEMS = { itemRules: {
  poolSize: 32768, maxPoolCursor: 32767, emptyItem: 255,
  items: [{ itemType: 0, name: "Item/ItemBomb", weight: 0 }]
}};
require("../web/item-rules.js");
require("../web/original-map-runtime.js");
const prepared = window.PPTOriginalMapRuntime.prepare("RuntimeFixture");
assert.equal(prepared.width, 2);
assert.equal(prepared.height, 1);
assert.equal(prepared.cells[0].groundName, "Tile00_Ground/Grass00");
assert.equal(prepared.frame("Tile00_Ground/Grass00", "Default", 100).source, "original-bytes", "ground objects without a Default action must use their idle action");
assert.equal(prepared.cells[1].blockName, "Tile00_Box/BoxGray");
assert.equal(prepared.shouldDrawBlock(prepared.cells[1], 2), true);
assert.equal(prepared.shouldDrawBlock(prepared.cells[1], 0), false, "destroyed original boxes must disappear");
assert.equal(prepared.shouldDrawBlock({ blockName: "Tile00_Box/BoxGray", kind: "PASSABLE_HIDE" }, 0), true, "passable-hide original objects must remain visible");
assert.equal(prepared.cells[1].isMovable, true, "original movable flag must be retained");
assert.equal(prepared.canPush(prepared.cells[1], 0, false), true, "movable box can enter an empty cell");
assert.equal(prepared.canPush(prepared.cells[1], 1, false), false, "movable box cannot enter a wall");
assert.equal(prepared.canPush(prepared.cells[1], 0, true), false, "movable box cannot enter a bomb cell");
assert.equal(prepared.missing.length, 0);
assert.equal(prepared.frame("Tile00_Box/BoxGray", "Default", 100).source, "original-bytes");
assert.equal(prepared.frame("Tile00_Box/BoxGray", "Broken", 0).source, "original-bytes", "box destruction must resolve the original ObjectTable Broken action");
assert.equal(prepared.actionDuration("Tile00_Box/BoxGray", "Broken"), 300, "ObjectTable frame delays must determine the destruction animation lifetime");
assert.equal(window.PPTOriginalMapRuntime.cacheSize(), 2);
const itemLayout = {
  mapName: prepared.name, width: prepared.width, height: prepared.height,
  itemTable: window.PPT_ORIGINAL_MAP_CATALOG.maps[0].itemTable,
  cells: prepared.cells.map(c => ({
    row: c.row, col: c.col, kind: c.kind, blockObjectId: c.blockId,
    groundObjectId: c.groundId
  }))
};
const itemPlan = window.PPTOriginalItemRules.precompute(
  itemLayout, window.PPT_ORIGINAL_ITEMS.itemRules, 12345, { activePlayerCount: 4 }
);
assert.equal(itemPlan.cellHiddenItems[1].itemType, 0, "map-specific fixed box item must be preserved");
assert.equal(itemPlan.initialGroundItems[0].itemType, 0, "map-specific fixed ground item must be preserved");
console.log("Original map runtime resolution, Sprite v2 cache, ObjectTable timing, and per-map fixed item generation and movable-box rules passed");
