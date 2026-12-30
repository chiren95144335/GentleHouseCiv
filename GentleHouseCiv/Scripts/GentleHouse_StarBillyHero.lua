-- ===========================================================================
--  Starlight - Billy Kid: "Hero's Entrance" / "英雄登场"
--  The special unit is granted once by the leader-trait modifier
--  GH_STARBILLY_HERO_GRANT.  This script mirrors the owner's number of
--  distinct completed technologies onto that unit using seven binary-weighted
--  unit abilities (+1/+2/+4/+8/+16/+32/+64 Combat Strength).  It never touches
--  promotions, promotion points, or the Light Cavalry promotion tree.
--  If killed in combat, rebuild the same unit at the capital with 1 HP and its
--  saved XP/promotions, then resynchronise the technology ability.
-- ===========================================================================

local GH_SB_LEADER       = "LEADER_STARBILLY";
local GH_SB_UNIT         = "UNIT_GH_STARBILLY_HERO";
local GH_SB_TECH_CEILING = 127;
local GH_SB_UNIT_INDEX   = nil;
local GH_SB_TECH_ABILITIES = {
    "ABILITY_GH_STARBILLY_TECH_1",
    "ABILITY_GH_STARBILLY_TECH_2",
    "ABILITY_GH_STARBILLY_TECH_4",
    "ABILITY_GH_STARBILLY_TECH_8",
    "ABILITY_GH_STARBILLY_TECH_16",
    "ABILITY_GH_STARBILLY_TECH_32",
    "ABILITY_GH_STARBILLY_TECH_64",
};
local GH_SB_TECH_INDICES = nil;
local GH_SB_CAP_LOGGED   = false;
local GH_SB_API_LOGGED   = false;
local GH_SB_SNAPSHOTS    = {};
local GH_SB_COMBAT_SETTLED = {};
local GH_SB_PENDING_DEATHS = {};

local function Log(msg)
    print("[GentleHouse] [StarBillyHero] " .. tostring(msg));
end

local function IsStarBilly(playerID)
    if playerID == nil or playerID < 0 then return false; end;
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_SB_LEADER;
end

local function IsCombatDead(pUnit)
    if pUnit == nil then return true; end;
    if pUnit.IsDead ~= nil then
        local ok, dead = pcall(function() return pUnit:IsDead(); end);
        if ok and dead then return true; end;
    end;
    if pUnit.IsDelayedDeath ~= nil then
        local ok, delayed = pcall(function() return pUnit:IsDelayedDeath(); end);
        if ok and delayed then return true; end;
    end;
    return false;
end

-- Unit:GetType() returns the numeric GameInfo.Units index on Gameplay, not the
-- UnitType string.  Compare against the cached index or every sync is skipped.
local function GetHeroUnitIndex()
    if GH_SB_UNIT_INDEX == nil and GameInfo ~= nil and GameInfo.Units ~= nil then
        local row = GameInfo.Units[GH_SB_UNIT];
        if row ~= nil then GH_SB_UNIT_INDEX = row.Index; end;
    end
    return GH_SB_UNIT_INDEX;
end

local function SnapshotKey(playerID, unitID)
    return tostring(playerID) .. ":" .. tostring(unitID);
end

-- Keep an in-memory copy of the living unit's experience and promotions.
-- Events.UnitKilledInCombat fires after the engine has removed the unit, so
-- those values must be captured before combat finishes.
local function CacheHeroSnapshot(playerID, pUnit)
    if pUnit == nil or pUnit.GetID == nil or pUnit.GetType == nil then return nil; end;
    local heroIndex = GetHeroUnitIndex();
    if heroIndex == nil or pUnit:GetType() ~= heroIndex then return nil; end;
    local key = SnapshotKey(playerID, pUnit:GetID());
    local previous = GH_SB_SNAPSHOTS[key];
    local snapshot = { promotions = {}; };
    if previous ~= nil then
        snapshot.x = previous.x;
        snapshot.y = previous.y;
    end;
    local okX, x, y = pcall(function() return pUnit:GetX(), pUnit:GetY(); end);
    if okX and x ~= nil and y ~= nil and x >= 0 and y >= 0 then
        snapshot.x = x;
        snapshot.y = y;
    end;
    local exp = nil;
    if pUnit.GetExperience ~= nil then exp = pUnit:GetExperience(); end;
    if exp ~= nil then
        if exp.GetExperiencePoints ~= nil then
            local ok, points = pcall(function() return exp:GetExperiencePoints(); end);
            if ok and points ~= nil then snapshot.experience = tonumber(points) or 0; end;
        end
        if exp.HasPromotion ~= nil and GameInfo ~= nil and GameInfo.UnitPromotions ~= nil then
            for row in GameInfo.UnitPromotions() do
                local ok, hasPromotion = pcall(function() return exp:HasPromotion(row.Index); end);
                if ok and hasPromotion then
                    snapshot.promotions[#snapshot.promotions + 1] = row.Index;
                end
            end
        end
        if exp.GetVeteranName ~= nil then
            local ok, veteranName = pcall(function() return exp:GetVeteranName(); end);
            if ok and veteranName ~= nil then snapshot.veteranName = veteranName; end;
        end
    end
    GH_SB_SNAPSHOTS[key] = snapshot;
    return snapshot;
end

local function GetTechIndices()
    if GH_SB_TECH_INDICES == nil then
        GH_SB_TECH_INDICES = {};
        if GameInfo ~= nil and GameInfo.Technologies ~= nil then
            for row in GameInfo.Technologies() do
                if row.Index ~= nil then
                    GH_SB_TECH_INDICES[#GH_SB_TECH_INDICES + 1] = row.Index;
                end
            end
        end
        table.sort(GH_SB_TECH_INDICES);
    end
    return GH_SB_TECH_INDICES;
end

-- Count distinct technology rows completed by this player.  Future Tech is one
-- row with Repeatable=1: its first completion can count once, but repeating
-- its research cycle can never add another +1.
local function CountCompletedTechs(pPlayer)
    if pPlayer == nil then return 0, false; end;
    local techs = pPlayer:GetTechs();
    if techs == nil or techs.HasTech == nil then return 0, false; end;
    local indices = GetTechIndices();
    local count = 0;
    for _, index in ipairs(indices) do
        if techs:HasTech(index) then count = count + 1; end;
    end
    return count, true;
end

local function SyncUnit(playerID, pUnit)
    if pUnit == nil or pUnit.GetOwner == nil or pUnit:GetOwner() ~= playerID then
        return false;
    end
    local heroIndex = GetHeroUnitIndex();
    if heroIndex == nil or pUnit.GetType == nil or pUnit:GetType() ~= heroIndex then
        return false;
    end

    CacheHeroSnapshot(playerID, pUnit);
    local pPlayer = Players[playerID];
    local completed, ok = CountCompletedTechs(pPlayer);
    if not ok then return false; end;
    if completed > GH_SB_TECH_CEILING and not GH_SB_CAP_LOGGED then
        GH_SB_CAP_LOGGED = true;
        Log("completed technology count " .. tostring(completed) ..
            " exceeds binary ability ceiling " .. tostring(GH_SB_TECH_CEILING));
    end
    local effective = math.min(completed, GH_SB_TECH_CEILING);

    local ability = nil;
    if pUnit.GetAbility ~= nil then ability = pUnit:GetAbility(); end;
    if ability == nil or ability.GetAbilityCount == nil or ability.ChangeAbilityCount == nil then
        if not GH_SB_API_LOGGED then
            GH_SB_API_LOGGED = true;
            Log("unit ability count API unavailable unit=" .. tostring(pUnit:GetID()));
        end
        return false;
    end

    local changed = 0;
    local weight = 1;
    for bit = 1, #GH_SB_TECH_ABILITIES do
        local name = GH_SB_TECH_ABILITIES[bit];
        local want = 0;
        if math.floor(effective / weight) % 2 == 1 then want = 1; end;
        local have = ability:GetAbilityCount(name) or 0;
        local delta = 0;
        if want == 1 and have ~= 1 then
            delta = 1 - have;
        elseif want == 0 and have > 0 then
            delta = -have;
        end
        if delta ~= 0 then
            local changeOk, err = pcall(function()
                ability:ChangeAbilityCount(name, delta);
            end);
            if changeOk then
                changed = changed + 1;
            else
                Log("ChangeAbilityCount failed unit=" .. tostring(pUnit:GetID()) ..
                    " ability=" .. name .. " delta=" .. tostring(delta) ..
                    " err=" .. tostring(err));
            end
        end
        weight = weight * 2;
    end

    if changed > 0 then
        Log("sync player=" .. tostring(playerID) .. " unit=" .. tostring(pUnit:GetID()) ..
            " technologies=" .. tostring(completed) ..
            " effective=" .. tostring(effective) .. " bits=" .. tostring(changed));
    end
    return changed > 0;
end

local function RefreshHeroSnapshots()
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return; end;
    for _, playerID in ipairs(PlayerManager.GetAliveIDs()) do
        if IsStarBilly(playerID) then
            local pPlayer = Players[playerID];
            if pPlayer ~= nil and pPlayer.GetUnits ~= nil then
                local units = pPlayer:GetUnits();
                if units ~= nil and units.Members ~= nil then
                    for _, pUnit in units:Members() do
                        CacheHeroSnapshot(playerID, pUnit);
                    end
                end
            end
        end
    end
end

local function RestoreHeroExperienceAndPromotions(pUnit, snapshot)
    if pUnit == nil or snapshot == nil or pUnit.GetExperience == nil then return; end;
    local exp = pUnit:GetExperience();
    if exp == nil then return; end;
    local current = 0;
    if exp.GetExperiencePoints ~= nil then
        local ok, points = pcall(function() return exp:GetExperiencePoints(); end);
        if ok and points ~= nil then current = tonumber(points) or 0; end;
    end
    if snapshot.experience ~= nil and exp.ChangeExperience ~= nil then
        local target = tonumber(snapshot.experience) or 0;
        if target ~= current then
            local ok, err = pcall(function() exp:ChangeExperience(target - current); end);
            if not ok then
                Log("restore experience failed unit=" .. tostring(pUnit:GetID()) .. " err=" .. tostring(err));
            end
        end
    end
    if exp.HasPromotion ~= nil and exp.SetPromotion ~= nil then
        for _, promotion in ipairs(snapshot.promotions or {}) do
            local ok, hasPromotion = pcall(function() return exp:HasPromotion(promotion); end);
            if ok and not hasPromotion then
                pcall(function() exp:SetPromotion(promotion); end);
            end
        end
    end
    if snapshot.veteranName ~= nil and exp.SetVeteranName ~= nil then
        pcall(function() exp:SetVeteranName(snapshot.veteranName); end);
    end
end

-- Civ6 resolves the kill before Events.UnitKilledInCombat fires.  Rebuild the
-- same special unit at the capital, restore its XP/promotions/veteran name,
-- leave exactly 1 HP, and resynchronise the technology combat ability bits.
local function ReviveStarBillyHeroNow(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID)
    if not IsStarBilly(killedPlayerID) then return; end;
    if killerPlayerID == nil or killerPlayerID < 0 or killerPlayerID == killedPlayerID then
        return;
    end

    local key = SnapshotKey(killedPlayerID, killedUnitID);
    local snapshot = GH_SB_SNAPSHOTS[key];
    local heroIndex = GetHeroUnitIndex();
    if snapshot == nil and heroIndex ~= nil and UnitManager ~= nil and UnitManager.GetUnit ~= nil then
        local deadUnit = UnitManager.GetUnit(killedPlayerID, killedUnitID);
        if deadUnit ~= nil and deadUnit.GetType ~= nil and deadUnit:GetType() == heroIndex then
            snapshot = CacheHeroSnapshot(killedPlayerID, deadUnit);
        end
    end
    GH_SB_SNAPSHOTS[key] = nil;
    if snapshot == nil or heroIndex == nil then
        Log("killed without hero snapshot player=" .. tostring(killedPlayerID) ..
            " unit=" .. tostring(killedUnitID));
        return;
    end

    local pPlayer = Players[killedPlayerID];
    if pPlayer == nil or pPlayer.GetCities == nil or pPlayer.GetUnits == nil then return; end;
    local cities = pPlayer:GetCities();
    local capital = nil;
    if cities ~= nil and cities.GetCapitalCity ~= nil then
        capital = cities:GetCapitalCity();
    end
    if capital == nil then
        Log("killed with no capital; cannot retreat player=" .. tostring(killedPlayerID) ..
            " unit=" .. tostring(killedUnitID));
        return;
    end
    if UnitManager == nil or UnitManager.InitUnitValidAdjacentHex == nil then
        Log("retreat API unavailable; unit=" .. tostring(killedUnitID));
        return;
    end

    local capX, capY = capital:GetX(), capital:GetY();
    local units = pPlayer:GetUnits();
    if units == nil then return; end;
    local before = {};
    for _, pUnit in units:Members() do
        before[tostring(pUnit:GetID())] = true;
    end

    local newUnit = nil;
    local createOk, created = pcall(function()
        return units:Create(heroIndex, capX, capY);
    end);
    if createOk and created ~= nil and created.GetID ~= nil then
        newUnit = created;
    end
    if newUnit == nil then
        local createdDirect = nil;
        local spawnOk, spawnErr = pcall(function()
            createdDirect = UnitManager.InitUnitValidAdjacentHex(
                killedPlayerID, GH_SB_UNIT, capX, capY, 1);
        end);
        if not spawnOk then
            Log("retreat InitUnitValidAdjacentHex failed player=" .. tostring(killedPlayerID) ..
                " err=" .. tostring(spawnErr));
        end
        if createdDirect ~= nil and createdDirect.GetID ~= nil then
            newUnit = createdDirect;
        end
    end
    if newUnit == nil then
        for _, pUnit in units:Members() do
            if pUnit.GetType ~= nil and pUnit:GetType() == heroIndex
               and not before[tostring(pUnit:GetID())] then
                newUnit = pUnit;
                break;
            end
        end
    end
    if newUnit == nil then
        Log("retreat could not place replacement player=" .. tostring(killedPlayerID) ..
            " capital=" .. tostring(capX) .. "," .. tostring(capY));
        return;
    end

    RestoreHeroExperienceAndPromotions(newUnit, snapshot);
    local maxDamage = 100;
    if newUnit.GetMaxDamage ~= nil then
        local okMax, value = pcall(function() return newUnit:GetMaxDamage(); end);
        if okMax and value ~= nil then maxDamage = value; end;
    end
    local hpOk, hpErr = pcall(function()
        newUnit:SetDamage(math.max(1, maxDamage - 1));
    end);
    if not hpOk then
        Log("retreat SetDamage failed unit=" .. tostring(newUnit:GetID()) .. " err=" .. tostring(hpErr));
    end
    CacheHeroSnapshot(killedPlayerID, newUnit);
    SyncUnit(killedPlayerID, newUnit);
    Log("retreat player=" .. tostring(killedPlayerID) ..
        " oldUnit=" .. tostring(killedUnitID) ..
        " newUnit=" .. tostring(newUnit:GetID()) ..
        " capital=" .. tostring(capX) .. "," .. tostring(capY) .. " hp=1");
end

-- Events.Combat and Events.UnitKilledInCombat both fire for a lethal combat,
-- but their relative order is not part of our contract with the game.  Keep a
-- hero death pending until the combat damage event has run, then rebuild; if
-- the combat event already ran, the marker lets the later death notification
-- rebuild immediately.  This keeps Starlight Knight damage ahead of Hero's
-- Entrance regardless of which event the engine raises first.
local function OnStarBillyHeroKilled(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID)
    if not IsStarBilly(killedPlayerID) then return; end;
    if killerPlayerID == nil or killerPlayerID < 0 or killerPlayerID == killedPlayerID then
        return;
    end;

    local key = SnapshotKey(killedPlayerID, killedUnitID);
    if GH_SB_COMBAT_SETTLED[key] then
        GH_SB_COMBAT_SETTLED[key] = nil;
        ReviveStarBillyHeroNow(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID);
        return;
    end;

    local killerUnit = nil;
    local pKiller = Players[killerPlayerID];
    if pKiller ~= nil and pKiller.GetUnits ~= nil then
        local killerUnits = pKiller:GetUnits();
        if killerUnits ~= nil and killerUnits.FindID ~= nil then
            killerUnit = killerUnits:FindID(killerUnitID);
        end;
    end;
    if killerUnit ~= nil and not IsCombatDead(killerUnit) then
        GH_SB_PENDING_DEATHS[key] = {
            killedPlayerID = killedPlayerID,
            killedUnitID = killedUnitID,
            killerPlayerID = killerPlayerID,
            killerUnitID = killerUnitID,
        };
        Log("hero death deferred until combat damage settles player=" .. tostring(killedPlayerID) ..
            " unit=" .. tostring(killedUnitID));
        return;
    end;

    ReviveStarBillyHeroNow(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID);
end

local function ResolveStarBillyHeroPendingDeath(playerID, unitID)
    local key = SnapshotKey(playerID, unitID);
    local pending = GH_SB_PENDING_DEATHS[key];
    if pending == nil then return false; end;
    GH_SB_PENDING_DEATHS[key] = nil;
    GH_SB_COMBAT_SETTLED[key] = nil;
    ReviveStarBillyHeroNow(pending.killedPlayerID, pending.killedUnitID,
        pending.killerPlayerID, pending.killerUnitID);
    return true;
end

local function OnStarBillyHeroTurnStarted(playerID)
    if not IsStarBilly(playerID) then return; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.Members == nil then return; end;
    for _, pUnit in units:Members() do
        -- A surviving hero cannot keep a settled marker from a prior combat.
        GH_SB_COMBAT_SETTLED[SnapshotKey(playerID, pUnit:GetID())] = nil;
        SyncUnit(playerID, pUnit);
    end
end

local function OnStarBillyHeroUnitCreated(playerID, unitID)
    if not IsStarBilly(playerID) then return; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return; end;
    local pUnit = units:FindID(unitID);
    if pUnit ~= nil then SyncUnit(playerID, pUnit); end;
end

-- ===========================================================================
--  "Starlight Knight" / 星徽骑士 — human StarBilly only
--  * Movement is a native data modifier in GentleHouse_StarBillyHero.xml, but
--    it is attached by this gameplay script, permanently, when a
--    human-controlled StarBilly actually founds a religion.  AI StarBilly never
--    reaches the attach path.
--  * Pushback follows the Winged Hussar's retreat geometry: candidates are the
--    adjacent plots strictly farther from the attacker than the defender's
--    tile.  The engine's MoveUnit validates each candidate, so occupied,
--    impassable, water/city/border/map-edge candidates fall through to the
--    next wing tile.  If no wing tile is enterable, extra damage is
--    ceil(actual HP damage x 50%), minimum 1.
--  * A target killed by the ordinary attack is skipped.  If Billy dies but the
--    target survives the ordinary attack, this still runs, so extra damage may
--    produce a mutual kill before UnitKilledInCombat restores Billy.
--  * Events.Combat runs after ordinary combat damage; the Hero's Entrance
--    rebuild is on the later UnitKilledInCombat event, so damage settles first.
-- ===========================================================================

local GH_SB_KNIGHT_EXTRA_PERCENT = 50;
local GH_SB_KNIGHT_MOVE_API_LOGGED = false;
local GH_SB_KNIGHT_MOVEMENT_ID = "GH_STARBILLY_KNIGHT_MOVEMENT";

local function IsHumanStarBillyWithFoundedReligion(playerID)
    if not IsStarBilly(playerID) then return false; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.IsHuman == nil or not pPlayer:IsHuman() then return false; end;
    if pPlayer.GetReligion == nil then return false; end;
    local pReligion = pPlayer:GetReligion();
    if pReligion == nil or pReligion.GetReligionTypeCreated == nil then return false; end;
    local ok, religionType = pcall(function() return pReligion:GetReligionTypeCreated(); end);
    return ok and religionType ~= nil and religionType >= 0;
end

local function GetUnitMovementSnapshot(pUnit)
    local maxMoves, movesLeft = nil, nil;
    if pUnit == nil then return nil, nil; end;
    if pUnit.GetMaxMoves ~= nil then
        local ok, value = pcall(function() return pUnit:GetMaxMoves(); end);
        if ok and value ~= nil then maxMoves = tonumber(value); end;
    end;
    if pUnit.GetMovesRemaining ~= nil then
        local ok, value = pcall(function() return pUnit:GetMovesRemaining(); end);
        if ok and value ~= nil then movesLeft = tonumber(value); end;
    end;
    return maxMoves, movesLeft;
end

local function EnsureStarKnightMovement(playerID, reason, allowReligionEvent)
    if not IsStarBilly(playerID) then return false; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.IsHuman == nil or not pPlayer:IsHuman() then return false; end;
    if not allowReligionEvent and not IsHumanStarBillyWithFoundedReligion(playerID) then return false; end;
    local flagKey = "GH_StarKnightMovementAttached_" .. tostring(playerID);
    if Game:GetProperty(flagKey) == "1" then return false; end;

    if pPlayer == nil or pPlayer.AttachModifierByID == nil or pPlayer.GetUnits == nil then return false; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.Members == nil then return false; end;

    local before = {};
    for _, pUnit in units:Members() do
        local maxMoves, movesLeft = GetUnitMovementSnapshot(pUnit);
        before[tostring(pUnit:GetID())] = {
            maxMoves = maxMoves,
            movesLeft = movesLeft,
        };
    end;

    local ok, err = pcall(function() pPlayer:AttachModifierByID(GH_SB_KNIGHT_MOVEMENT_ID); end);
    if not ok then
        Log("StarKnight movement attach failed player=" .. tostring(playerID) ..
            " reason=" .. tostring(reason) .. " err=" .. tostring(err));
        return false;
    end;
    Game:SetProperty(flagKey, "1");

    local unitCount = 0;
    local maxIncreased = 0;
    local toppedUp = 0;
    local samples = {};
    for _, pUnit in units:Members() do
        unitCount = unitCount + 1;
        local id = tostring(pUnit:GetID());
        local old = before[id];
        local afterMax, afterLeft = GetUnitMovementSnapshot(pUnit);
        if old ~= nil and old.maxMoves ~= nil and afterMax ~= nil and afterMax > old.maxMoves then
            maxIncreased = maxIncreased + 1;
        end;
        local topUp = 0;
        if old ~= nil and old.movesLeft ~= nil and afterLeft ~= nil then
            local remainingGain = afterLeft - old.movesLeft;
            if remainingGain < 1 and pUnit.ChangeMovesRemaining ~= nil then
                topUp = 1 - remainingGain;
                local okTop = pcall(function() pUnit:ChangeMovesRemaining(topUp); end);
                if okTop then toppedUp = toppedUp + 1; end;
            end;
        end;
        if #samples < 3 then
            samples[#samples + 1] = string.format(
                "unit=%s max=%s->%s left=%s->%s topUp=%s",
                id, tostring(old and old.maxMoves), tostring(afterMax),
                tostring(old and old.movesLeft), tostring(afterLeft), tostring(topUp));
        end;
    end;
    Log("StarKnight movement attached player=" .. tostring(playerID) ..
        " reason=" .. tostring(reason) ..
        " units=" .. tostring(unitCount) ..
        " maxIncreased=" .. tostring(maxIncreased) ..
        " toppedUp=" .. tostring(toppedUp) ..
        " samples=[" .. table.concat(samples, "; ") .. "]");
    return true;
end

local function OnStarKnightMovementTurnStarted(playerID)
    EnsureStarKnightMovement(playerID, "turn_start", false);
end

local function OnStarKnightReligionFounded(playerID, religionID)
    local foundedNow = religionID ~= nil and tonumber(religionID) ~= nil and tonumber(religionID) >= 0;
    if EnsureStarKnightMovement(playerID, "religion_founded", foundedNow) then
        Log("StarKnight movement activation religion=" .. tostring(religionID));
    end;
end

local function OnStarKnightMovementViewLoaded()
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return; end;
    for _, playerID in ipairs(PlayerManager.GetAliveIDs()) do
        EnsureStarKnightMovement(playerID, "view_loaded", false);
    end;
end

local function GetCachedHeroPosition(playerID, unitID)
    local snapshot = GH_SB_SNAPSHOTS[SnapshotKey(playerID, unitID)];
    if snapshot == nil then return nil, nil; end;
    return snapshot.x, snapshot.y;
end

local function GetHeroPosition(playerID, unitID, pUnit)
    if pUnit ~= nil and pUnit.GetX ~= nil and pUnit.GetY ~= nil then
        local ok, x, y = pcall(function() return pUnit:GetX(), pUnit:GetY(); end);
        if ok and x ~= nil and y ~= nil and x >= 0 and y >= 0 then
            return x, y;
        end;
    end;
    return GetCachedHeroPosition(playerID, unitID);
end

local function OnStarBillyHeroMoved(playerID, unitID)
    if not IsStarBilly(playerID) then return; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return; end;
    local pUnit = units:FindID(unitID);
    if pUnit ~= nil then CacheHeroSnapshot(playerID, pUnit); end;
end

local function TryMoveDefender(pDefender, pPlot, nx, ny)
    if pDefender == nil or pPlot == nil then return false; end;
    local okPlot = pcall(function() UnitManager.MoveUnit(pDefender, pPlot); end);
    if okPlot and pDefender:GetX() == nx and pDefender:GetY() == ny then
        return true;
    end;
    -- Older builds accept (unit, x, y); try that signature as a fallback.
    pcall(function() UnitManager.MoveUnit(pDefender, nx, ny); end);
    return pDefender:GetX() == nx and pDefender:GetY() == ny;
end

local function OnStarBillyKnightCombat(combatResult)
    if combatResult == nil then return; end;
    local attackerData = combatResult[CombatResultParameters.ATTACKER];
    local defenderData = combatResult[CombatResultParameters.DEFENDER];
    if attackerData == nil or defenderData == nil then return; end;
    local attackerID = attackerData[CombatResultParameters.ID];
    local defenderID = defenderData[CombatResultParameters.ID];
    if attackerID == nil or defenderID == nil then return; end;
    if attackerID.type ~= ComponentType.UNIT or defenderID.type ~= ComponentType.UNIT then return; end;

    local aPlayer = attackerID.player;
    local dPlayer = defenderID.player;
    if aPlayer == nil or dPlayer == nil or aPlayer == dPlayer then return; end;
    if not IsHumanStarBillyWithFoundedReligion(aPlayer) then return; end;

    local pPlayer = Players[aPlayer];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local pAttacker = pPlayer:GetUnits():FindID(attackerID.id);
    local heroIndex = GetHeroUnitIndex();
    local attackerIsHero = false;
    if heroIndex ~= nil then
        if pAttacker ~= nil and pAttacker.GetType ~= nil and pAttacker:GetType() == heroIndex then
            attackerIsHero = true;
        elseif pAttacker == nil and GH_SB_SNAPSHOTS[SnapshotKey(aPlayer, attackerID.id)] ~= nil then
            -- A dead unit may already be unavailable from the player's unit list.
            attackerIsHero = true;
        end;
    end;
    if not attackerIsHero then return; end;

    local defenderPlayer = Players[dPlayer];
    if defenderPlayer == nil or defenderPlayer.GetUnits == nil then return; end;
    local pDefender = defenderPlayer:GetUnits():FindID(defenderID.id);
    if pDefender == nil then return; end;

    -- Ordinary combat already killed the defender: no pushback and no extra damage.
    if IsCombatDead(pDefender) then return; end;
    local finalDamage = tonumber(defenderData[CombatResultParameters.FINAL_DAMAGE_TO]);
    local maxHitPoints = tonumber(defenderData[CombatResultParameters.MAX_HIT_POINTS]);
    if finalDamage ~= nil and maxHitPoints ~= nil and finalDamage >= maxHitPoints then return; end;
    local okHp, currentDamage, maxDamage = pcall(function()
        return pDefender:GetDamage(), pDefender:GetMaxDamage();
    end);
    if okHp then
        currentDamage = tonumber(currentDamage) or 0;
        maxDamage = tonumber(maxDamage) or 0;
    else
        currentDamage, maxDamage = 0, 0;
    end;
    if maxDamage > 0 and currentDamage >= maxDamage then
        return;
    end;

    local actualDamage = tonumber(defenderData[CombatResultParameters.DAMAGE_TO]) or 0;
    if actualDamage < 0 then actualDamage = 0; end;
    actualDamage = math.floor(actualDamage + 0.5);

    local dx, dy = pDefender:GetX(), pDefender:GetY();
    local ax, ay = GetHeroPosition(aPlayer, attackerID.id, pAttacker);
    if dx == nil or dy == nil or dx < 0 or dy < 0 or ax == nil or ay == nil then
        Log("StarKnight positions invalid attacker=" .. tostring(aPlayer) .. ":" .. tostring(attackerID.id) ..
            " defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id));
        return;
    end;

    if UnitManager == nil or UnitManager.MoveUnit == nil then
        if not GH_SB_KNIGHT_MOVE_API_LOGGED then
            GH_SB_KNIGHT_MOVE_API_LOGGED = true;
            Log("StarKnight MoveUnit API unavailable; push skipped");
        end;
        return;
    end;

    local defenderDistance = Map.GetPlotDistance(ax, ay, dx, dy);
    if UnitManager.RestoreMovement ~= nil then
        pcall(function() UnitManager.RestoreMovement(pDefender); end);
    end;

    local movedX, movedY = nil, nil;
    local neighbors = Map.GetNeighborPlots(dx, dy, 1);
    if neighbors ~= nil then
        for _, plot in ipairs(neighbors) do
            if plot ~= nil and plot.GetX ~= nil and plot.GetY ~= nil then
                local nx, ny = plot:GetX(), plot:GetY();
                if Map.GetPlotDistance(ax, ay, nx, ny) > defenderDistance then
                    if TryMoveDefender(pDefender, plot, nx, ny) then
                        movedX, movedY = nx, ny;
                        break;
                    end;
                end;
            end;
        end;
    end;

    if movedX ~= nil then
        Log("StarKnight pushed attacker=" .. tostring(aPlayer) .. ":" .. tostring(attackerID.id) ..
            " defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id) ..
            " damage=" .. tostring(actualDamage) ..
            " from=" .. tostring(dx) .. "," .. tostring(dy) ..
            " to=" .. tostring(movedX) .. "," .. tostring(movedY));
        return;
    end;

    local extra = math.max(1, math.ceil(actualDamage * GH_SB_KNIGHT_EXTRA_PERCENT / 100));
    local lethal = maxDamage > 0 and (currentDamage + extra) >= maxDamage;
    local ok, err;
    if lethal then
        ok, err = pcall(function() UnitManager.Kill(pDefender); end);
    else
        ok, err = pcall(function() pDefender:ChangeDamage(extra); end);
    end;
    if not ok then
        Log("StarKnight extra damage failed defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id) ..
            " extra=" .. tostring(extra) .. " lethal=" .. tostring(lethal) ..
            " err=" .. tostring(err));
        return;
    end;
    local defenderDead = lethal;
    if not defenderDead then
        defenderDead = IsCombatDead(pDefender);
    end;
    Log("StarKnight blocked attacker=" .. tostring(aPlayer) .. ":" .. tostring(attackerID.id) ..
        " defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id) ..
        " damage=" .. tostring(actualDamage) ..
        " extra=" .. tostring(extra) ..
        " lethal=" .. tostring(lethal) ..
        " attackerDead=" .. tostring(IsCombatDead(pAttacker)) ..
        " defenderDead=" .. tostring(defenderDead));
end

local function GetCurrentHeroUnit(playerID, unitID)
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return nil; end;
    return units:FindID(unitID);
end

local function AddHeroCombatParticipant(participants, data)
    if data == nil then return; end;
    local id = data[CombatResultParameters.ID];
    if id == nil or id.type ~= ComponentType.UNIT or not IsStarBilly(id.player) then return; end;
    local key = SnapshotKey(id.player, id.id);
    local pUnit = GetCurrentHeroUnit(id.player, id.id);
    local heroIndex = GetHeroUnitIndex();
    local isHero = false;
    local okType, typeMatches = false, false;
    if pUnit ~= nil and pUnit.GetType ~= nil then
        okType, typeMatches = pcall(function() return pUnit:GetType() == heroIndex; end);
    end;
    if okType and typeMatches then
        isHero = true;
    elseif GH_SB_SNAPSHOTS[key] ~= nil or GH_SB_COMBAT_SETTLED[key] ~= nil
           or GH_SB_PENDING_DEATHS[key] ~= nil then
        isHero = true;
    end;
    if not isHero then return; end;
    local finalDamage = tonumber(data[CombatResultParameters.FINAL_DAMAGE_TO]);
    local maxHitPoints = tonumber(data[CombatResultParameters.MAX_HIT_POINTS]);
    participants[#participants + 1] = {
        playerID = id.player,
        unitID = id.id,
        key = key,
        deadByCombat = finalDamage ~= nil and maxHitPoints ~= nil and finalDamage >= maxHitPoints,
    };
end

local function OnStarBillyHeroCombat(combatResult)
    if combatResult == nil then return; end;
    local participants = {};
    AddHeroCombatParticipant(participants, combatResult[CombatResultParameters.ATTACKER]);
    AddHeroCombatParticipant(participants, combatResult[CombatResultParameters.DEFENDER]);

    local ok, err = pcall(OnStarBillyKnightCombat, combatResult);
    if not ok then
        Log("StarKnight combat handler failed: " .. tostring(err));
    end;

    for _, hero in ipairs(participants) do
        local pending = GH_SB_PENDING_DEATHS[hero.key];
        local pUnit = GetCurrentHeroUnit(hero.playerID, hero.unitID);
        local deadNow = hero.deadByCombat or pending ~= nil or pUnit == nil or IsCombatDead(pUnit);
        if deadNow then
            GH_SB_COMBAT_SETTLED[hero.key] = true;
            if pending ~= nil then
                ResolveStarBillyHeroPendingDeath(hero.playerID, hero.unitID);
            end;
        else
            GH_SB_COMBAT_SETTLED[hero.key] = nil;
        end;
    end;
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnStarBillyHeroTurnStarted);
end
if GameEvents ~= nil and GameEvents.UnitCreated ~= nil then
    GameEvents.UnitCreated.Add(OnStarBillyHeroUnitCreated);
end
if GameEvents ~= nil and GameEvents.OnUnitMoved ~= nil then
    GameEvents.OnUnitMoved.Add(OnStarBillyHeroMoved);
end
if Events ~= nil and Events.Combat ~= nil and Events.Combat.Add ~= nil then
    Events.Combat.Add(OnStarBillyHeroCombat);
    Log("StarKnight combat hook registered");
else
    Log("StarKnight combat hook unavailable");
end
if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnStarKnightMovementTurnStarted);
end
if Events ~= nil then
    if Events.ReligionFounded ~= nil and Events.ReligionFounded.Add ~= nil then
        Events.ReligionFounded.Add(OnStarKnightReligionFounded);
    end;
    if Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
        Events.LoadGameViewStateDone.Add(OnStarKnightMovementViewLoaded);
    end;
end
if Events ~= nil then
    if Events.UnitExperienceChanged ~= nil and Events.UnitExperienceChanged.Add ~= nil then
        Events.UnitExperienceChanged.Add(RefreshHeroSnapshots);
    end
    if Events.UnitPromoted ~= nil and Events.UnitPromoted.Add ~= nil then
        Events.UnitPromoted.Add(RefreshHeroSnapshots);
    end
end
local deathEvent = nil;
if Events ~= nil and Events.UnitKilledInCombat ~= nil then
    deathEvent = Events.UnitKilledInCombat;
elseif GameEvents ~= nil and GameEvents.UnitKilledInCombat ~= nil then
    deathEvent = GameEvents.UnitKilledInCombat;
end
if deathEvent ~= nil and deathEvent.Add ~= nil then
    deathEvent.Add(OnStarBillyHeroKilled);
end
RefreshHeroSnapshots();
Log("script loaded: unit=" .. GH_SB_UNIT .. " deathHook=" .. tostring(deathEvent ~= nil));
