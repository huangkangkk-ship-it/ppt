/* Runtime bridge from original map templates/ObjectTable to unmodified Sprite v2 frames. */
(function (global) {
  "use strict";
  const decodedResources = new Map();
  const TICK_MS = 30;

  function prepare(mapName) {
    const catalog = global.PPT_ORIGINAL_MAP_CATALOG;
    const assets = global.PPT_ORIGINAL_MAP_THEME_ASSETS;
    const spriteApi = global.PPTSpriteV2;
    if (!catalog || !assets || !spriteApi) throw new Error("Original map resources are not fully loaded");
    const map = catalog.maps.find(item => item.name === mapName);
    if (!map) throw new Error("Original map template not found: " + mapName);
    if (!Array.isArray(map.cells) || map.cells.length !== map.width * map.height) {
      throw new Error("Original map cell table size mismatch: " + mapName);
    }

    const objects = {};
    const missing = [];
    const cells = map.cells.map((record, index) => {
      const [groundId, blockId, kind, durability, widthCells, heightCells, isMovable, isPinTile] = record;
      const groundName = groundId >= 0 ? catalog.objectNames[groundId] || null : null;
      const blockName = blockId >= 0 ? catalog.objectNames[blockId] || null : null;
      for (const objectName of [groundName, blockName]) {
        if (!objectName || objects[objectName]) continue;
        const actionSpecs = assets.objects[objectName] || {};
        const actions = {};
        for (const [actionName, spec] of Object.entries(actionSpecs)) {
          let sprite = decodedResources.get(spec.resource);
          if (!sprite) {
            const entry = assets.resources[spec.resource];
            if (!entry) {
              missing.push({ object: objectName, action: actionName, resource: spec.resource });
              continue;
            }
            try {
              sprite = spriteApi.buildAnimations({ sprites: { frame: entry } }, "original", 1).frame;
              decodedResources.set(spec.resource, sprite);
            } catch (error) {
              missing.push({ object: objectName, action: actionName, resource: spec.resource, error: String(error && error.message || error) });
              continue;
            }
          }
          actions[actionName] = { sprite, steps: spec.steps || [], resource: spec.resource };
        }
        objects[objectName] = { actions };
      }
      return {
        index, row: Math.floor(index / map.width), col: index % map.width,
        groundId, blockId, groundName, blockName, kind, durability,
        widthCells, heightCells, isMovable, isPinTile,
      };
    });

    const selectedActionCache = new Map();
    function selectAction(objectName, actionName) {
      const cacheKey = objectName + "\\u0000" + String(actionName || "").toLowerCase();
      if (selectedActionCache.has(cacheKey)) return selectedActionCache.get(cacheKey);
      const actions = objects[objectName]?.actions;
      if (!actions) {
        selectedActionCache.set(cacheKey, null);
        return null;
      }
      const actionNames = Object.keys(actions);
      const requested = actionNames.find(name => name.toLowerCase() === String(actionName || "").toLowerCase());
      const preferred = ["default", "idle", "stand", "normal", "wait"];
      const fallbackName = preferred.map(key => actionNames.find(name => name.toLowerCase() === key)).find(Boolean) ||
        actionNames.find(name => !/broken|destroy|break|shaken|push|move/i.test(name)) ||
        actionNames[0];
      const selected = actions[requested || fallbackName] || null;
      selectedActionCache.set(cacheKey, selected);
      return selected;
    }

    function actionDuration(objectName, actionName) {
      const action = selectAction(objectName, actionName);
      return action?.steps?.length
        ? action.steps.reduce((sum, step) => sum + Math.max(1, step.delayTicks) * TICK_MS, 0)
        : 210;
    }

    function frame(objectName, actionName, elapsedMs) {
      const action = selectAction(objectName, actionName);
      if (!action) return null;
      const canvases = action.sprite.canvases || [];
      if (!canvases.length) return null;
      if (!action.steps.length) return canvases[0];
      const duration = actionDuration(objectName, actionName);
      let time = ((elapsedMs % Math.max(1, duration)) + duration) % duration;
      for (const step of action.steps) {
        const delay = Math.max(1, step.delayTicks) * TICK_MS;
        if (time < delay) return canvases[step.frameIndex] || canvases[0];
        time -= delay;
      }
      return canvases[action.steps[action.steps.length - 1].frameIndex] || canvases[0];
    }

    function shouldDrawBlock(cell, gameCellValue) {
      return !!(cell && cell.blockName && (gameCellValue !== 0 || (cell.kind === "PASSABLE" || cell.kind === "PASSABLE_HIDE")));
    }

    function canPush(cell, targetCellValue, targetHasBomb) {
      return !!(cell && cell.isMovable && targetCellValue === 0 && !targetHasBomb);
    }

    return {
      name: map.name, width: map.width, height: map.height,
      maxPlayer: map.maxPlayer, maxTeam: map.maxTeam,
      spawns: map.spawns, itemTable: map.itemTable,
      cells, objects, missing,
      frame, actionDuration, shouldDrawBlock, canPush,
      originalSourceSha256: map.sourceSha256,
    };
  }

  global.PPTOriginalMapRuntime = { prepare, clearDecodedCache() { decodedResources.clear(); }, cacheSize() { return decodedResources.size; } };
})(window);
