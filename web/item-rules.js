/* Original PopTag box-item pool and deterministic MSVC LCG, ported from BnbEmu MapItemGenerator. */
(function (global) {
  "use strict";

  const MAX_STATIC_ITEM_SEQ = 600;
  const MAX_ITEM_SLOTS = 1000;
  const PRACTICE_EXCLUDED_ITEM_TYPE = 134;

  function isChannelFilteredItem(channelGrade, itemType) {
    return channelGrade === 1 && itemType >= 7 &&
      (itemType <= 8 || itemType === 11 || itemType === 25 || itemType === 27 || itemType === 29);
  }

  function buildPool(itemRules, itemTable, options = {}) {
    const poolSize = itemRules.poolSize || 32768;
    const maxCursor = itemRules.maxPoolCursor || 32767;
    const emptyItem = itemRules.emptyItem ?? 255;
    const pool = new Uint8Array(poolSize);
    pool.fill(emptyItem);
    const channelGrade = options.channelGrade ?? 0;
    const activePlayerCount = Math.max(1, Math.min(8, options.activePlayerCount ?? 4));
    const mapName = options.mapName || "";
    const isZombie = /^Zombie/i.test(mapName);
    const overrides = new Map();
    const typeByName = new Map(itemRules.items.map(spec => [spec.name, spec.itemType]));

    for (const override of itemTable?.weightOverrides || []) {
      const itemType = typeByName.get(override.itemName);
      if (itemType !== undefined && !isChannelFilteredItem(channelGrade, itemType)) {
        overrides.set(itemType, override.count);
      }
    }

    const zombieScale = [13, 25, 38, 50, 63, 75, 88, 100];
    const probScale = itemTable?.itemSpawnProb ?? 100;
    let cursor = 0;
    for (const spec of itemRules.items) {
      const type = spec.itemType;
      if (isChannelFilteredItem(channelGrade, type)) continue;
      let count = overrides.has(type) ? overrides.get(type) : Math.floor(spec.weight * probScale / 100);
      if (isZombie && type === 2 && count > 0) count = Math.floor(count * zombieScale[activePlayerCount - 1] / 100);
      if (count <= 0) continue;
      if (cursor + count > maxCursor) break;
      pool.fill(type, cursor, cursor + count);
      cursor += count;
    }
    return { pool, cursor, emptyItem };
  }

  function nextRand15(state) {
    const next = (Math.imul(state | 0, 214013) + 2531011) | 0;
    return { state: next, value: (next >>> 16) & 0x7fff };
  }

  function precompute(layout, itemRules, randomSeed, options = {}) {
    const width = layout.width;
    const height = layout.height;
    const itemTable = layout.itemTable || { itemSpawnProb: 100, weightOverrides: [], fixedItems: [] };
    const prepared = buildPool(itemRules, itemTable, {
      channelGrade: options.channelGrade ?? 0,
      activePlayerCount: options.activePlayerCount ?? 4,
      mapName: layout.mapName || "",
    });
    let rngState = randomSeed | 0;
    let nextItemSeq = 0;
    const initialGroundItems = [];
    const cellHiddenItems = new Array(width * height).fill(null);
    const itemTypeBySeq = Object.create(null);
    const typeByName = new Map(itemRules.items.map(spec => [spec.name, spec.itemType]));
    const fixedItems = [];
    for (const item of itemTable.fixedItems || []) {
      const itemType = typeByName.get(item.itemName);
      if (itemType === undefined) {
        fixedItems.length = 0;
        break;
      }
      if (!isChannelFilteredItem(options.channelGrade ?? 0, itemType)) {
        fixedItems.push({ itemType, row: item.row, col: item.col, probability: item.probability });
      }
    }

    function rand15() {
      const next = nextRand15(rngState);
      rngState = next.state;
      return next.value;
    }

    function tryAllocFixed(row, col) {
      if (nextItemSeq >= MAX_STATIC_ITEM_SEQ || fixedItems.length === 0) return null;
      const probTable = new Uint8Array(100);
      probTable.fill(prepared.emptyItem);
      let pCursor = 0;
      let chosenType = prepared.emptyItem;
      for (const fixed of fixedItems) {
        if (fixed.col !== col || fixed.row !== row) continue;
        const probability = fixed.probability;
        if (probability === 100) {
          pCursor = 100;
          chosenType = fixed.itemType;
          break;
        }
        if (probability < 1 || probability > 99) break;
        const limit = Math.min(100 - pCursor, probability);
        probTable.fill(fixed.itemType, pCursor, pCursor + limit);
        pCursor += limit;
        if (pCursor >= 100) break;
      }
      if (pCursor <= 0) return null;
      if (chosenType === prepared.emptyItem) {
        chosenType = probTable[rand15() % 100];
        if (chosenType === prepared.emptyItem) return null;
      }
      const seq = nextItemSeq++;
      itemTypeBySeq[seq] = chosenType;
      return { itemSeq: seq, itemType: chosenType, row, col };
    }

    function tryAllocBoxItem(row, col) {
      if (nextItemSeq >= MAX_ITEM_SLOTS) return null;
      const fixed = tryAllocFixed(row, col);
      if (fixed) return fixed;
      const itemType = prepared.pool[rand15()];
      if (nextItemSeq >= MAX_STATIC_ITEM_SEQ || itemType === prepared.emptyItem) return null;
      if (options.isPracticeMode && itemType === PRACTICE_EXCLUDED_ITEM_TYPE) return null;
      const seq = nextItemSeq++;
      itemTypeBySeq[seq] = itemType;
      return { itemSeq: seq, itemType, row, col };
    }

    for (let row = 0; row < height; row++) {
      for (let col = 0; col < width; col++) {
        const cell = layout.cells[row * width + col];
        if (cell.kind === "BOX" || cell.kind === "MOVABLE_BOX") {
          cellHiddenItems[row * width + col] = tryAllocBoxItem(row, col);
        } else if (cell.blockObjectId === -1) {
          const fixed = tryAllocFixed(row, col);
          if (fixed) initialGroundItems.push(fixed);
        }
      }
    }

    return {
      initialGroundItems,
      cellHiddenItems,
      itemTypeBySeq,
      poolCursor: prepared.cursor,
      randomSeed: randomSeed | 0,
    };
  }

  global.PPTOriginalItemRules = { buildPool, nextRand15, precompute };
})(window);
