-- ===========================================================================
--  Gentle House civilization ability: "Street-Side Jack-of-All-Trades"
--  Gameplay-side script, loaded by AddGameplayScripts.
--    * City-State quest completed -> Gold equal to 40 x current total population.
--    * Each civilization that currently has a running diplomatic deal with us
--      (NOT a Trader trade route) compounds the CIVILIZATION NET GOLD INCOME
--      (GetGoldYield - GetTotalMaintenance, i.e. the top-bar "+X Gold/turn")
--      by 1.05: n partners -> 1.05^n.  The engine has no "player net income
--      percentage" Modifier, so the bonus is applied as a player-level flat
--      Gold/turn Modifier (EFFECT_ADJUST_PLAYER_YIELD_CHANGE), which DOES move
--      the top-bar number.  Its amount is recomputed from net income every turn
--      and applied as binary bit tiers; the engine has no detach API, so
--      opposite-signed bit Modifiers cancel the previous amount.
-- ===========================================================================

local GH_CIV            = "CIVILIZATION_GENTLE_HOUSE";
local GH_GOLD_PER_POP   = 40;
local GH_MAX_PARTNERS   = 20;
local GH_BITS           = 14;                 -- 2^0 .. 2^13, covers 0..16383
local GH_COPIES         = 32;
local GH_MAX_BONUS      = 16383;
local GH_LAST_QUEST_KEY = "GH_LastQuestKey";

if ExposedMembers == nil then ExposedMembers = {}; end
ExposedMembers.GH = ExposedMembers.GH or {};

local function Log(msg)
    print("[GentleHouse] " .. tostring(msg));
end

local function IsGentleHouse(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetCivilizationTypeName() == GH_CIV;
end

local GH_NICOLE = "LEADER_NICOLE";

local function IsNicole(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NICOLE;
end

local function TotalPopulation(playerID)
    local p = Players[playerID];
    if p == nil then return 0; end
    local cities = p:GetCities();
    if cities == nil then return 0; end
    local total = 0;
    for _, city in cities:Members() do
        total = total + city:GetPopulation();
    end
    return total;
end

-- Called by the UI-side bridge (Events.QuestChanged is a UI-context event).
function ExposedMembers.GH.OnQuestCompleted(cityStateID, completedPlayerID)
    if not IsGentleHouse(completedPlayerID) then return; end
    local turn = Game.GetCurrentGameTurn();
    local key = tostring(turn) .. ":" .. tostring(cityStateID) .. ":" .. tostring(completedPlayerID);
    if Game:GetProperty(GH_LAST_QUEST_KEY) == key then return; end
    Game:SetProperty(GH_LAST_QUEST_KEY, key);
    local pop = TotalPopulation(completedPlayerID);
    local gold = pop * GH_GOLD_PER_POP;
    Players[completedPlayerID]:GetTreasury():ChangeGoldBalance(gold);
    Log("quest completed: citystate=" .. tostring(cityStateID) ..
        " player=" .. tostring(completedPlayerID) .. " pop=" .. pop .. " gold=+" .. gold);
end

-- One count per PARTNER civilization that currently has a running deal item.
-- DealManager.GetPlayerDeals covers the diplomatic deal system only, so
-- Trader-run trade routes are naturally excluded.
local function CountActiveDealPartners(ghID)
    if DealManager == nil then return 0; end
    local turn = Game.GetCurrentGameTurn();
    local players = Game.GetPlayers();
    if players == nil then return 0; end
    local count = 0;
    for _, other in pairs(players) do
        local otherID = other:GetID();
        if otherID ~= ghID and not other:IsBarbarian() and other:IsAlive() then
            local deals = DealManager.GetPlayerDeals(ghID, otherID);
            if deals ~= nil then
                local found = false;
                for _, deal in ipairs(deals) do
                    if not found and deal ~= nil and deal.Items ~= nil then
                        for item in deal:Items() do
                            local dur = item:GetDuration();
                            if dur ~= nil and dur > 0 then
                                local enacted = item:GetEnactedTurn();
                                if enacted == nil then enacted = 0; end
                                if (turn - enacted) < dur then
                                    found = true;
                                    break;
                                end
                            end
                        end
                    end
                end
                if found then count = count + 1; end
            end
        end
    end
    return count;
end

-- Pick a not-yet-used ID for this bit/sign (GH_COPIES copies per bit), so we
-- never rely on whether AttachModifierByID stacks the same ID twice.
local function BitID(k, negative)
    local sign = negative and "n" or "p";
    local key = "GH_Copy_" .. tostring(k) .. "_" .. sign;
    local used = Game:GetProperty(key);
    if used == nil then used = 0; end
    used = used + 1;
    Game:SetProperty(key, used);
    local copy = ((used - 1) % GH_COPIES) + 1;
    return string.format("GH_GOLD_BIT%s_%02d_%d", negative and "_NEG" or "", k, copy);
end

-- Express |delta| in binary and attach one Modifier per set bit, with the
-- sign of delta.  A negative delta is applied as negative-amount Modifiers,
-- which additively cancel the previously attached positive ones.
local function ApplyDelta(playerID, delta)
    local p = Players[playerID];
    local negative = delta < 0;
    local mag = math.abs(delta);
    if mag > GH_MAX_BONUS then mag = GH_MAX_BONUS; end
    for k = 0, GH_BITS - 1 do
        if mag % 2 == 1 then
            p:AttachModifierByID(BitID(k, negative));
        end
        mag = math.floor(mag / 2);
        if mag == 0 then break; end
    end
end

local function SyncGoldBonus(playerID, target)
    local key = "GH_GoldBonus_" .. tostring(playerID);
    local current = Game:GetProperty(key);
    if current == nil then current = 0; end
    if current == target then return current; end
    ApplyDelta(playerID, target - current);
    Game:SetProperty(key, target);
    return current;
end

-- Net income as shown in the top bar, minus the bonus we already attached, so
-- the percentage is applied to the civilization's own net income (not to a
-- city's Gold yield, and never compounded on itself).
local function GetNetGoldBase(playerID, currentBonus)
    local ok, gross, maint = pcall(function()
        local t = Players[playerID]:GetTreasury();
        return t:GetGoldYield(), t:GetTotalMaintenance();
    end);
    if not ok or gross == nil then return 0, 0, 0; end
    if maint == nil then maint = 0; end
    local net = gross - maint;
    local base = net - currentBonus;
    -- If the flat Modifier is NOT folded into GetGoldYield, net is already
    -- the unmodified net income; subtracting currentBonus would undercount.
    if base < 0 then base = net; end
    return base, gross, maint;
end

local function OnPlayerTurnStarted(playerID)
    if not IsGentleHouse(playerID) then return; end
    local ok, n = pcall(CountActiveDealPartners, playerID);
    if not ok then
        Log("deal scan failed: " .. tostring(n));
        return;
    end
    if n > GH_MAX_PARTNERS then n = GH_MAX_PARTNERS; end
    local key = "GH_GoldBonus_" .. tostring(playerID);
    local current = Game:GetProperty(key);
    if current == nil then current = 0; end
    local base, gross, maint = GetNetGoldBase(playerID, current);
    local factor = 1.05 ^ n;
    local target = math.floor(base * (factor - 1) + 0.5);
    if target < 0 then target = 0; end
    if target > GH_MAX_BONUS then target = GH_MAX_BONUS; end
    local ok2, err = pcall(SyncGoldBonus, playerID, target);
    if not ok2 then
        Log("modifier sync failed: " .. tostring(err));
        return;
    end
    Log("turn " .. tostring(Game.GetCurrentGameTurn()) .. " player=" ..
        tostring(playerID) .. " partners=" .. n ..
        " gross=" .. tostring(gross) .. " maintenance=" .. tostring(maint) ..
        " netBase=" .. tostring(base) .. " factor=" .. string.format("%.4f", factor) ..
        " goldBonus=" .. current .. " -> " .. target ..
        " (top-bar " .. tostring(base + current) .. " -> " .. tostring(base + target) .. ")");
end

-- ===========================================================================
--  Leader ability "Cunning of the Hares": buy the Wonder currently under
--  construction for 2 x remaining Production in Gold.
--  Official Lua API context split (verified against BuildQueue definitions):
--    UI-only:      GetCurrentProductionTypeHash(), GetBuildingCost(index),
--                  GetBuildingProgress(index)
--    Gameplay-only: CurrentlyBuilding() -> buildingIndex, AddProgress(),
--                   FinishProgress()
--  So the InGame UI context computes the exact remaining Production and passes
--  the Wonder's BuildingType + remaining to this gameplay script, which
--  validates, charges Gold, and applies the progress.
-- ===========================================================================

local GH_WONDER_GOLD_PER_PROD = 2;

-- 《狡兔智慧》是妮可的领袖能力，只有妮可执掌狡兔屋时才允许金币买奇观。
function ExposedMembers.GH.BuyWonder(playerID, cityID, wonderType, uiRemaining)
    if not IsNicole(playerID) then return false; end
    local p = Players[playerID];
    if p == nil then return false; end
    local cities = p:GetCities();
    if cities == nil then return false; end
    local pCity = cities:FindID(cityID);
    if pCity == nil then return false; end
    local bq = pCity:GetBuildQueue();
    if bq == nil then return false; end

    local bRow = wonderType ~= nil and GameInfo.Buildings[wonderType] or nil;
    if bRow == nil or bRow.IsWonder ~= true then
        Log("wonder buy rejected: not a wonder " .. tostring(wonderType));
        return false;
    end
    -- CurrentlyBuilding() returns a buildingIndex number in the annotated API,
    -- but at runtime may return the BuildingType string (e.g. BUILDING_STONEHENGE).
    -- Accept both representations so the validated UI wonder matches.
    local okIdx, idx = pcall(function() return bq:CurrentlyBuilding(); end);
    local idxMatches = false;
    if type(idx) == "string" then
        idxMatches = (idx == bRow.BuildingType);
    elseif type(idx) == "number" then
        idxMatches = (idx == bRow.Index or idx == bRow.Hash);
    end
    if not okIdx or not idxMatches then
        Log("wonder buy rejected: not building " .. tostring(wonderType) ..
            " (CurrentlyBuilding=" .. tostring(idx) .. " type=" .. type(idx) .. ")");
        return false;
    end

    local cost = bRow.Cost or 0;
    local remaining = math.floor(tonumber(uiRemaining) or 0);
    if remaining <= 0 or remaining > cost then
        Log("wonder buy rejected: invalid remaining=" .. tostring(remaining) .. " cost=" .. tostring(cost));
        return false;
    end
    local price = remaining * GH_WONDER_GOLD_PER_PROD;
    local treasury = p:GetTreasury();
    if treasury == nil or treasury:GetGoldBalance() < price then
        Log("wonder buy rejected: not enough gold " ..
            tostring(treasury ~= nil and treasury:GetGoldBalance() or 0) .. " < " .. tostring(price));
        return false;
    end

    treasury:ChangeGoldBalance(-price);
    local ok2, err = pcall(function()
        bq:AddProgress(remaining);
    end);
    if not ok2 then
        treasury:ChangeGoldBalance(price);
        Log("wonder buy failed: " .. tostring(err));
        return false;
    end
    -- Only force completion if the wonder is still the active production item;
    -- otherwise AddProgress may have already completed it and moved the queue on.
    if bq.FinishProgress ~= nil then
        local okStill, still = pcall(function() return bq:CurrentlyBuilding(); end);
        local stillMatches = false;
        if type(still) == "string" then
            stillMatches = (still == bRow.BuildingType);
        elseif type(still) == "number" then
            stillMatches = (still == bRow.Index or still == bRow.Hash);
        end
        if okStill and stillMatches then
            pcall(function() bq:FinishProgress(); end);
        end
    end
    Log("wonder buy: player=" .. tostring(playerID) .. " city=" .. tostring(pCity:GetID()) ..
        " building=" .. tostring(bRow.BuildingType) .. " remaining=" .. tostring(remaining) ..
        " gold=-" .. tostring(price) .. " -> " .. tostring(treasury:GetGoldBalance()));
    return true, price, remaining, bRow.BuildingType;
end

-- ===========================================================================
--  Leader ability "Domain Expansion" (complete a district -> refund its base
--  Production cost as Gold; one refund per city+district type).
--  Called from the UI bridge (Events.CityProductionCompleted is a UI-context
--  event).  District enumeration via pCity:GetDistricts() is available here
--  in Gameplay too -- membership only, no CityCulture needed.
--  Amount = GameInfo.Districts[districtType].Cost (official base cost).
--  Dedupe key is a city property so a district can only pay once per city.
-- ===========================================================================
function ExposedMembers.GH.OnCityDistrictCompleted(playerID, cityID, districtType)
    if not IsGentleHouse(playerID) then return false; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return false; end
    local pCity = pPlayer:GetCities():FindID(cityID);
    if pCity == nil then return false; end
    local row = GameInfo.Districts[districtType];
    if row == nil or row.Cost == nil then
        Log("district refund skipped: unknown district " .. tostring(districtType));
        return false;
    end
    local key = "GH_DistrictRefund_" .. tostring(cityID) .. "_" .. tostring(districtType);
    if pCity:GetProperty(key) ~= nil then
        Log("district refund skipped: already paid " .. tostring(districtType) .. " city=" .. tostring(cityID));
        return false;
    end
    local amount = math.floor(row.Cost + 0.5);
    if amount <= 0 then return false; end
    pCity:SetProperty(key, 1);
    pPlayer:GetTreasury():ChangeGoldBalance(amount);
    Log("district refund: player=" .. tostring(playerID) .. " city=" .. tostring(cityID) ..
        " district=" .. tostring(districtType) .. " gold=+" .. tostring(amount) ..
        " -> " .. tostring(pPlayer:GetTreasury():GetGoldBalance()));
    return true;
end

-- ===========================================================================
--  Leader ability "The Industry's Go-To": trading post in a City-State
--  -> send 1 free Envoy there (once per City-State per player).
--  Called from the UI bridge on NOTIFICATION_TRADING_POST_CREATED.
--  Official Lua: Players[playerID]:GetInfluence():GiveFreeTokenToPlayer(csID)
--  (AlexanderScenario.lua / WarMachineScenario.lua).
-- ===========================================================================
function ExposedMembers.GH.OnTradingPostInCityState(playerID, cityStateID)
    if not IsGentleHouse(playerID) then return false; end
    local pPlayer = Players[playerID];
    if pPlayer == nil or cityStateID == nil or cityStateID == playerID then return false; end
    local key = "GH_TradingPostEnvoy_" .. tostring(cityStateID);
    if Game:GetProperty(key) ~= nil then return false; end
    local influence = pPlayer:GetInfluence();
    if influence == nil or influence.GiveFreeTokenToPlayer == nil then return false; end
    Game:SetProperty(key, 1);
    local ok, err = pcall(function() influence:GiveFreeTokenToPlayer(cityStateID); end);
    if not ok then
        Log("trading post envoy failed: " .. tostring(err));
        return false;
    end
    Log("trading post envoy: player=" .. tostring(playerID) .. " citystate=" .. tostring(cityStateID));
    return true;
end

-- ===========================================================================
--  Leader ability "Erosive Energy Field": units of other civilizations,
--  City-States and Barbarians inside Gentle House territory lose 5 Combat
--  Strength and 1 Movement.
--  Engine chain (official PiratesScenario_UnitCommands.lua / StartScript.lua):
--    pUnit:GetAbility():GetAbilityCount(abilityName)
--    pUnit:GetAbility():ChangeAbilityCount(abilityName, +/-1)
--  "Unit Ability Earned / Revoked - Attaching / Detaching modifiers" makes
--  the UnitAbilityModifiers (-5 Strength, -1 Movement) attach/detach on that
--  exact unit, so the debuff is exact for plot ownership and unit ownership
--  (no trait requirement-set ambiguity, works for civs, CS and barbarians).
--  Events: full resync at game turn start and every player turn start; single
--  unit sync on OnUnitMoved and UnitCreated (territory changes, new units).
-- ===========================================================================
local GH_EROSIVE_ABILITY = "ABILITY_GH_EROSIVE_FIELD";

local function GetGentleHouseID()
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return -1; end
    for _, id in ipairs(PlayerManager.GetAliveIDs()) do
        if IsGentleHouse(id) then return id; end
    end
    return -1;
end

local function SyncErosiveUnit(pUnit, ghID)
    if pUnit == nil or ghID < 0 then return false; end
    local unitOwner = pUnit:GetOwner();
    if unitOwner == nil then return false; end
    local ok, result = pcall(function()
        local ability = pUnit:GetAbility();
        if ability == nil then return false; end
        local inField = false;
        if unitOwner ~= ghID then
            local x, y = pUnit:GetX(), pUnit:GetY();
            if x ~= nil and y ~= nil then
                local pPlot = Map.GetPlot(x, y);
                if pPlot ~= nil then
                    inField = (pPlot:GetOwner() == ghID);
                end
            end
        end
        local count = ability:GetAbilityCount(GH_EROSIVE_ABILITY) or 0;
        if inField and count == 0 then
            ability:ChangeAbilityCount(GH_EROSIVE_ABILITY, 1);
            Log("erosive field ON: unit=" .. tostring(pUnit:GetID()) .. " owner=" .. tostring(unitOwner));
            return true;
        elseif not inField and count > 0 then
            ability:ChangeAbilityCount(GH_EROSIVE_ABILITY, -count);
            Log("erosive field OFF: unit=" .. tostring(pUnit:GetID()) .. " owner=" .. tostring(unitOwner));
            return true;
        end
        return false;
    end);
    if not ok then
        Log("erosive field sync failed: " .. tostring(result));
    end
    return false;
end

local function SyncAllErosiveUnits()
    local ghID = GetGentleHouseID();
    if ghID < 0 then return; end
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return; end
    for _, playerID in ipairs(PlayerManager.GetAliveIDs()) do
        local p = Players[playerID];
        if p ~= nil and p.GetUnits ~= nil then
            local units = p:GetUnits();
            if units ~= nil then
                for _, pUnit in units:Members() do
                    SyncErosiveUnit(pUnit, ghID);
                end
            end
        end
    end
end

local function OnErosiveUnitEvent(iPlayerID, iUnitID)
    local ghID = GetGentleHouseID();
    if ghID < 0 or iPlayerID == nil or iUnitID == nil then return; end
    local p = Players[iPlayerID];
    if p == nil or p.GetUnits == nil then return; end
    local units = p:GetUnits();
    if units == nil or units.FindID == nil then return; end
    SyncErosiveUnit(units:FindID(iUnitID), ghID);
end

function OnErosiveGameTurnStarted()
    SyncAllErosiveUnits();
end

function OnErosivePlayerTurnStarted(playerID)
    SyncAllErosiveUnits();
end

if GameEvents ~= nil then
    if GameEvents.OnGameTurnStarted ~= nil then
        GameEvents.OnGameTurnStarted.Add(OnErosiveGameTurnStarted);
    end
    if GameEvents.OnUnitMoved ~= nil then
        GameEvents.OnUnitMoved.Add(OnErosiveUnitEvent);
    end
    if GameEvents.UnitCreated ~= nil then
        GameEvents.UnitCreated.Add(OnErosiveUnitEvent);
    end
end

GameEvents.PlayerTurnStarted.Add(OnPlayerTurnStarted);
GameEvents.PlayerTurnStarted.Add(OnErosivePlayerTurnStarted);

-- ===========================================================================
--  Billy Kid - Leader ability "Starlight Shines Here":
--   * Flashy Debut - unlock the Refining technology at the start of the game.
--     (Reveal Oil + Valid Oil Well improvement are data-layer Modifiers in
--      Data/GentleHouse_BillyAbility.xml.)
--   * Hidden: when Billy leads the Cunning Hares, the start position is bound
--     to Oil (see AssignStartingPlots patch below).
-- ===========================================================================
local GH_BILLY = "LEADER_BILLY";

local function IsBilly(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_BILLY;
end

-- Grant TECH_REFINING to a Billy player, once.  TECH_REFINING is an
-- Expansion 2 (XP2) technology; in rule sets where it does not exist we skip
-- silently so the standard/XP1 rule sets do not error.
local function GrantBillyRefining(playerID)
    if not IsBilly(playerID) then return; end
    local flag = "GH_BillyRefining_" .. tostring(playerID);
    if Game:GetProperty(flag) == "1" then return; end
    local pTechs = Players[playerID]:GetTechs();
    if pTechs == nil then return; end
    local tech = GameInfo.Technologies["TECH_REFINING"];
    if tech == nil then
        Log("billy refining: TECH_REFINING not in this rule set, skipped");
        Game:SetProperty(flag, "1");
        return;
    end
    if not pTechs:HasTech(tech.Index) then
        pTechs:SetResearchProgress(tech.Index, pTechs:GetResearchCost(tech.Index));
    end
    Game:SetProperty(flag, "1");
    Log("billy refining: granted to player=" .. tostring(playerID));
end

local function OnBillyTurnStarted(playerID)
    GrantBillyRefining(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnBillyTurnStarted);
end

-- ===========================================================================
--  Billy Kid - "Lost-Tech Construct" (part): each Oil Well improvement rewards
--  one Relic.
--  The engine has no "improvement completed -> grant Relic" hook, so on every
--  Billy turn we scan every owned plot by coordinates (Player:GetImprovements()
--  is NOT available in Gameplay scripts -- it threw
--  "function expected instead of nil") and for each IMPROVEMENT_OIL_WELL not yet
--  rewarded we attach the one-shot GH_BILLY_OIL_WELL_RELIC modifier
--  (MODIFIER_PLAYER_GRANT_RELIC, RunOnce, Permanent; official pattern: goody
--  hut / emergency reward / Apostle Martyr).  Rewarded well plots are stored
--  in a game property as "x,y;" tokens so demolishing & rebuilding a well is
--  never double-counted.
-- ===========================================================================
local function GetOilWellIndex()
    local row = GameInfo.Improvements["IMPROVEMENT_OIL_WELL"];
    if row == nil then return -1; end
    return row.Index;
end

local function BillyOwnedOilWells(playerID)
    local wells = {};
    local pMap = Map or (Game and Game.GetMap and Game.GetMap());
    if pMap == nil then return wells; end
    local oilWell = GetOilWellIndex();
    if oilWell < 0 then return wells; end
    local w, h = pMap:GetGridSize();
    for x = 0, w - 1 do
        for y = 0, h - 1 do
            local pPlot = pMap:GetPlot(x, y);
            if pPlot ~= nil and pPlot:GetImprovementType() == oilWell and pPlot:GetOwner() == playerID then
                wells[#wells + 1] = tostring(x) .. "," .. tostring(y);
            end
        end
    end
    return wells;
end

local function RewardBillyOilWells(playerID, wells)
    if not IsBilly(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    if wells == nil or #wells == 0 then return; end
    local key = "GH_BillyOilWells_" .. tostring(playerID);
    local raw = Game:GetProperty(key);
    local rewarded = {};
    if raw ~= nil and raw ~= "" then
        for token in string.gmatch(raw, "([^;]+)") do
            rewarded[token] = true;
        end
    end
    local count = 0;
    for _, token in ipairs(wells) do
        if not rewarded[token] then
            rewarded[token] = true;
            pPlayer:AttachModifierByID("GH_BILLY_OIL_WELL_RELIC");
            count = count + 1;
            Log("billy oil well relic: player=" .. tostring(playerID) .. " plot=" .. token);
        end
    end
    if count > 0 then
        local parts = {};
        for token, _ in pairs(rewarded) do
            parts[#parts + 1] = token;
        end
        table.sort(parts);
        Game:SetProperty(key, table.concat(parts, ";"));
        Log("billy oil well relic: attached " .. tostring(count) .. " modifier(s)");
    end
end

local function OnBillyOilWells(playerID)
    if not IsBilly(playerID) then return; end
    RewardBillyOilWells(playerID, BillyOwnedOilWells(playerID));
end

-- Called from the UI bridge (Events.ImprovementAddedToMap / Events.PlayerTurnActivated
-- on the UI side, where Player:GetImprovements() exists).  wells = { "x,y", ... }
function ExposedMembers.GH.OnBillyOilWells(playerID, wells)
    RewardBillyOilWells(playerID, wells);
end

local function OnBillyOilWellsTurnStarted(playerID)
    OnBillyOilWells(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnBillyOilWellsTurnStarted);
end

-- ===========================================================================
--  Billy Kid - "Lost-Tech Construct" (part): every completed Industrial Zone
--  provides 1 Relic slot.
--  Civ VI cannot put a Great Work slot directly on a District, so a dedicated
--  InternalOnly building (BUILDING_GH_BILLY_IZ_RELIC, defined with
--  PrereqDistrict=DISTRICT_INDUSTRIAL_ZONE and one Building_GreatWorks Relic
--  slot) is granted to each Billy city that owns a completed Industrial Zone.
--  Ordinary Industrial Zone buildings (Workshop, Factory, Power Plant, ...)
--  receive no slot.  The existing Cunning Hares Agency +1 Relic slot stays
--  untouched; this new slot is independent of it.
--  Granting is idempotent (HasBuilding) and runs on Billy's turn start, when
--  an Industrial Zone is constructed, and when a save is loaded.  This also
--  back-fills existing saves that already contain finished Industrial Zones.
-- ===========================================================================
local GH_BILLY_IZ_RELIC_BUILDING = "BUILDING_GH_BILLY_IZ_RELIC";
local GH_BILLY_IZ_DISTRICT = "DISTRICT_INDUSTRIAL_ZONE";

local function SyncBillyIndustrialZoneRelicSlots(playerID)
    if not IsBilly(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local building = GameInfo.Buildings[GH_BILLY_IZ_RELIC_BUILDING];
    local district = GameInfo.Districts[GH_BILLY_IZ_DISTRICT];
    if building == nil or district == nil then
        Log("billy iz relic slot: definition missing building=" .. GH_BILLY_IZ_RELIC_BUILDING
            .. " district=" .. GH_BILLY_IZ_DISTRICT);
        return;
    end
    local granted = 0;
    local failed = 0;
    local cities = pPlayer:GetCities();
    if cities == nil then return; end
    for _, city in cities:Members() do
        local pDistrict = city:GetDistricts():GetDistrict(district.Index);
        if pDistrict ~= nil and pDistrict:IsComplete() then
            local buildings = city:GetBuildings();
            if buildings ~= nil and not buildings:HasBuilding(building.Index) then
                local ok, err = pcall(function()
                    city:GetBuildQueue():CreateBuilding(building.Index);
                end);
                if ok then
                    granted = granted + 1;
                    Log("billy iz relic slot: granted city=" .. tostring(city:GetID())
                        .. " name=" .. tostring(city:GetName())
                        .. " player=" .. tostring(playerID));
                else
                    failed = failed + 1;
                    Log("billy iz relic slot: CreateBuilding failed city=" .. tostring(city:GetID())
                        .. " player=" .. tostring(playerID) .. " err=" .. tostring(err));
                end
            end
        end
    end
    if granted > 0 or failed > 0 then
        Log("billy iz relic slot: sync player=" .. tostring(playerID)
            .. " granted=" .. tostring(granted) .. " failed=" .. tostring(failed));
    end
end

local function OnBillyIndustrialZoneConstructed(playerID, eDistrictType, iX, iY)
    if not IsBilly(playerID) then return; end
    local district = GameInfo.Districts[GH_BILLY_IZ_DISTRICT];
    if district == nil or eDistrictType ~= district.Index then return; end
    SyncBillyIndustrialZoneRelicSlots(playerID);
end

-- ===========================================================================
--  Billy Kid - "Lost-Tech Construct" (part): each unlocked government tier
--  doubles all Relic yields.
--  "Unlocked" follows the standard government-tier table: a tier counts once
--  the player has completed the PrereqCivic of any government of that tier.
--  Chiefdom has no tier and is intentionally not counted.  Standard Civ VI
--  (and the installed HD ruleset) has Tier1..Tier4, hence 4 possible doublings.
--  All four yields use native ScalingFactor=200 per tier: the percentage is
--  applied on top of each Relic's base yield plus the leader's flat +4 Science
--  / +2 Production, and multiple percentage modifiers multiply together.  Flat
--  YieldChange modifiers for the same GreatWorkObjectType/YieldType do NOT
--  stack in Civ VI, so Science/Production must use ScalingFactor too.
--  Faith/Tourism scaling and the legacy flat Science/Production tier modifiers
--  are tracked by GH_BillyRelicGovernmentTier_<playerID>; the new Science and
--  Production ScalingFactor tiers are tracked separately by
--  GH_BillyRelicScaleTier_<playerID>.  That second property is what back-fills
--  already-unlocked tiers (including a save that recorded only Tier1) without
--  re-attaching the Faith/Tourism tier modifiers those saves already have.
-- ===========================================================================
local GH_BILLY_RELIC_GOV_TIER_CAP = 4;
local GH_BILLY_RELIC_GOV_STATE = "GH_BillyRelicGovernmentTier_";
local GH_BILLY_RELIC_SCALE_STATE = "GH_BillyRelicScaleTier_";

local function BillyUnlockedGovernmentTierCount(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil then return 0; end
    local pCulture = pPlayer:GetCulture();
    if pCulture == nil then return 0; end
    local unlocked = {};
    local count = 0;
    for row in GameInfo.Governments() do
        if row.Tier ~= nil and row.Tier ~= ""
            and row.PrereqCivic ~= nil and row.PrereqCivic ~= "" then
            local tierInfo = GameInfo.GovernmentTiers[row.Tier];
            local tier = tierInfo ~= nil and tierInfo.Sorting or 0;
            if tier >= 1 and tier <= GH_BILLY_RELIC_GOV_TIER_CAP and not unlocked[tier] then
                local civic = GameInfo.Civics[row.PrereqCivic];
                if civic ~= nil and pCulture:HasCivic(civic.Index) then
                    unlocked[tier] = true;
                    count = count + 1;
                end
            end
        end
    end
    return count;
end

local function SyncBillyRelicGovernmentTiers(playerID)
    if not IsBilly(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local unlocked = BillyUnlockedGovernmentTierCount(playerID);
    if unlocked > GH_BILLY_RELIC_GOV_TIER_CAP then unlocked = GH_BILLY_RELIC_GOV_TIER_CAP; end
    -- Game:GetProperty returns ZERO values (not nil) when the property does not
    -- exist.  Passing that directly to tonumber() raises "value expected" and
    -- aborts the whole tier-grant path, so read it into a local first.
    local legacyKey = GH_BILLY_RELIC_GOV_STATE .. tostring(playerID);
    local savedLegacyTier = Game:GetProperty(legacyKey);
    local legacyTier = 0;
    if savedLegacyTier ~= nil and savedLegacyTier ~= "" then
        legacyTier = math.floor(tonumber(savedLegacyTier) or 0);
    end
    -- Faith/Tourism keep their original per-tier ScalingFactor modifiers.  Old
    -- saves already have these attached up to legacyTier, so only grant the
    -- newly unlocked tiers.  The legacy flat Science/Production tier modifiers
    -- are intentionally not attached anymore.
    for tier = legacyTier + 1, unlocked do
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_TIER" .. tostring(tier) .. "_FAITH");
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_TIER" .. tostring(tier) .. "_TOURISM");
        legacyTier = tier;
        Game:SetProperty(legacyKey, tostring(legacyTier));
        Log("billy relic government tier: granted faith/tourism tier=" .. tostring(tier)
            .. " player=" .. tostring(playerID));
    end

    local scaleKey = GH_BILLY_RELIC_SCALE_STATE .. tostring(playerID);
    local savedScaleTier = Game:GetProperty(scaleKey);
    local scaleTier = 0;
    if savedScaleTier ~= nil and savedScaleTier ~= "" then
        scaleTier = math.floor(tonumber(savedScaleTier) or 0);
    end
    -- Science/Production now also use ScalingFactor=200, which is applied on
    -- top of the leader's existing flat +4/+2 Relic bonuses and multiplies
    -- across tiers.  This loop back-fills all tiers already unlocked (including
    -- old Tier1 saves) without duplicating the Faith/Tourism tier modifiers.
    for tier = scaleTier + 1, unlocked do
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_SCALE_T" .. tostring(tier) .. "_SCIENCE");
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_SCALE_T" .. tostring(tier) .. "_PRODUCTION");
        scaleTier = tier;
        Game:SetProperty(scaleKey, tostring(scaleTier));
        Log("billy relic government tier: granted science/production scaling tier=" .. tostring(tier)
            .. " player=" .. tostring(playerID));
    end
end

local function OnBillyRelicSystemsTurnStarted(playerID)
    SyncBillyIndustrialZoneRelicSlots(playerID);
    SyncBillyRelicGovernmentTiers(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnBillyRelicSystemsTurnStarted);
end
if GameEvents ~= nil and GameEvents.OnDistrictConstructed ~= nil then
    GameEvents.OnDistrictConstructed.Add(OnBillyIndustrialZoneConstructed);
end
if Events ~= nil and Events.CivicCompleted ~= nil and Events.CivicCompleted.Add ~= nil then
    Events.CivicCompleted.Add(function(playerID, civicID, isCanceled)
        if isCanceled then return; end
        SyncBillyRelicGovernmentTiers(playerID);
    end);
end
if Events ~= nil and Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
    Events.LoadGameViewStateDone.Add(function()
        local localPlayer = Game.GetLocalPlayer();
        if localPlayer == nil or localPlayer < 0 then return; end
        SyncBillyIndustrialZoneRelicSlots(localPlayer);
        SyncBillyRelicGovernmentTiers(localPlayer);
    end);
end

-- ===========================================================================
--  Billy Kid - "Starlight - Heroic Moment": if Billy earns a Historic Moment
--  this turn, all of Billy's units gain +1 Movement this turn.
--  UI bridge (GentleHouse_QuestBridge.lua) listens for
--  NOTIFICATION_PRIDE_MOMENT_RECORDED and calls
--  ExposedMembers.GH.OnBillyHistoricMoment(playerID), which sets a per-player
--  flag.  Gameplay grants each of the player's units +1 Movement with the
--  official unit API ChangeExtraMoves(1) (DLC/AustraliaScenario usage).  At the
--  start of Billy's next turn the +1 is taken back with ChangeExtraMoves(-1)
--  and the unit IDs are remembered in a game property, so the bonus lasts
--  exactly one turn.  NOTE: if a boosted unit dies before the next turn the
--  -1 is skipped (unit no longer exists).
-- ===========================================================================
local GH_BILLY_MOMENT_FLAG = "GH_BillyHistoricMoment_";
local GH_BILLY_MOMENT_UNITS = "GH_BillyMomentUnits_";

local function UnitStillAlive(pPlayer, unitID)
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return nil; end
    return units:FindID(unitID);
end

local function RevertBillyMomentUnits(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local key = GH_BILLY_MOMENT_UNITS .. tostring(playerID);
    local raw = Game:GetProperty(key);
    if raw == nil or raw == "" then return; end
    for token in string.gmatch(raw, "([^;]+)") do
        local unitID = tonumber(token);
        if unitID ~= nil then
            local pUnit = UnitStillAlive(pPlayer, unitID);
            if pUnit ~= nil then
                local ok, err = pcall(function() pUnit:ChangeExtraMoves(-1); end);
                if ok then
                    Log("heroic moment: -1 move reverted unit=" .. tostring(unitID));
                else
                    Log("heroic moment: Revert ChangeExtraMoves failed: " .. tostring(err));
                end
            end
        end
    end
    Game:SetProperty(key, "");
end

local function GrantBillyMomentUnits(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local units = pPlayer:GetUnits();
    if units == nil then return; end
    local ids = {};
    for _, pUnit in units:Members() do
        local ok, err = pcall(function() pUnit:ChangeExtraMoves(1); end);
        if ok then
            ids[#ids + 1] = tostring(pUnit:GetID());
        else
            Log("heroic moment: ChangeExtraMoves(1) failed: " .. tostring(err));
        end
    end
    Game:SetProperty(GH_BILLY_MOMENT_UNITS .. tostring(playerID), table.concat(ids, ";"));
    Log("heroic moment: +1 move granted to " .. tostring(#ids) .. " unit(s) player=" .. tostring(playerID));
end

function ExposedMembers.GH.OnBillyHistoricMoment(playerID)
    if not IsBilly(playerID) then return false; end
    Game:SetProperty(GH_BILLY_MOMENT_FLAG .. tostring(playerID), "1");
    Log("heroic moment: flag set player=" .. tostring(playerID));
    return true;
end

local function ReadBillyMomentFlag(playerID)
    local raw = Game:GetProperty(GH_BILLY_MOMENT_FLAG .. tostring(playerID));
    return raw ~= nil and tostring(raw) == "1";
end

local function OnBillyHeroicMomentTurnStarted(playerID)
    if not IsBilly(playerID) then return; end
    Log("heroic moment: turn-start hook fired player=" .. tostring(playerID) ..
        " flag=" .. tostring(ReadBillyMomentFlag(playerID)));
    RevertBillyMomentUnits(playerID);
    local key = GH_BILLY_MOMENT_FLAG .. tostring(playerID);
    if ReadBillyMomentFlag(playerID) then
        Game:SetProperty(key, "0");
        GrantBillyMomentUnits(playerID);
    end
end

-- ---------------------------------------------------------------------------
--  Runtime extra move: the +1 Movement of "Heroic Moment" is applied as
--  "remaining movement" (UnitManager.ChangeMovesRemaining / RestoreMovement),
--  NOT as a permanent ChangeExtraMoves.  The engine resets remaining movement
--  at the start of the next turn by itself, so no revert bookkeeping is needed.
--  Each boosted unit is remembered (unitID -> +1) only to make sure the bonus
--  is delivered at most once per unit per turn.
-- ---------------------------------------------------------------------------
local GH_BILLY_MOVED_BONUS = "GH_BillyMomentMoveBonus_";

local function BillyBoostedUnits(playerID)
    local raw = Game:GetProperty(GH_BILLY_MOVED_BONUS .. tostring(playerID));
    if raw == nil or raw == "" then return {}; end
    local set = {};
    for token in string.gmatch(tostring(raw), "([^;]+)") do
        local id = tonumber(token);
        if id ~= nil then set[id] = true; end
    end
    return set;
end

local function SaveBillyBoostedUnits(playerID, set)
    local ids = {};
    for id in pairs(set) do ids[#ids + 1] = tostring(id); end
    table.sort(ids);
    Game:SetProperty(GH_BILLY_MOVED_BONUS .. tostring(playerID), table.concat(ids, ";"));
end

local function ApplyRuntimeExtraMove(playerID, pUnit)
    local name = "?";
    if pUnit.GetType ~= nil then
        local unitType = pUnit:GetType();
        local info = unitType ~= nil and GameInfo.Units[unitType] or nil;
        if info ~= nil then name = info.UnitType; end
    end
    local remaining = -1;
    if pUnit.GetMovesRemaining ~= nil then remaining = pUnit:GetMovesRemaining(); end
    local done = false;
    if UnitManager ~= nil and UnitManager.ChangeMovesRemaining ~= nil then
        local ok, err = pcall(function() UnitManager.ChangeMovesRemaining(pUnit, 1); end);
        if ok then done = true;
        else Log("heroic moment: ChangeMovesRemaining failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    if not done and UnitManager ~= nil and UnitManager.RestoreMovement ~= nil then
        local ok, err = pcall(function() UnitManager.RestoreMovement(pUnit); end);
        if ok then done = true;
        else Log("heroic moment: RestoreMovement failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    if not done and UnitManager ~= nil and UnitManager.RestoreMovementToFormation ~= nil then
        local ok, err = pcall(function() UnitManager.RestoreMovementToFormation(pUnit); end);
        if ok then done = true;
        else Log("heroic moment: RestoreMovementToFormation failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    if not done and pUnit.SetMovesRemaining ~= nil and pUnit.GetMaxMoves ~= nil then
        local ok, err = pcall(function() pUnit:SetMovesRemaining(math.max(pUnit:GetMaxMoves(), remaining) + 1); end);
        if ok then done = true;
        else Log("heroic moment: SetMovesRemaining failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    Log("heroic moment: runtime extra move unit=" .. name .. " id=" .. tostring(pUnit:GetID()) ..
        " remainingBefore=" .. tostring(remaining) .. " applied=" .. tostring(done));
    return done;
end

local function GrantBillyHeroicMoment(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end
    local units = pPlayer:GetUnits();
    if units == nil then return; end
    local boosted = BillyBoostedUnits(playerID);
    local changed = false;
    for _, pUnit in units:Members() do
        local id = pUnit:GetID();
        if not boosted[id] then
            if ApplyRuntimeExtraMove(playerID, pUnit) then
                boosted[id] = true;
                changed = true;
            end
        end
    end
    if changed then
        SaveBillyBoostedUnits(playerID, boosted);
    end
    Log("heroic moment: grant hook finished player=" .. tostring(playerID));
end

function ExposedMembers.GH.GrantBillyHeroicMomentNow(playerID)
    if not IsBilly(playerID) then return false; end
    GrantBillyHeroicMoment(playerID);
    return true;
end

function ExposedMembers.GH.OnBillyUnitMoveForMoment(playerID, unitID)
    if not IsBilly(playerID) then return false; end
    if not ReadBillyMomentFlag(playerID) then return false; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return false; end
    local pUnit = UnitStillAlive(pPlayer, unitID);
    if pUnit == nil then return false; end
    local boosted = BillyBoostedUnits(playerID);
    if boosted[unitID] then return false; end
    if ApplyRuntimeExtraMove(playerID, pUnit) then
        boosted[unitID] = true;
        SaveBillyBoostedUnits(playerID, boosted);
    end
    return true;
end

local function OnBillyHeroicMomentRegister()
    if GameEvents ~= nil and GameEvents.PlayerTurnStartComplete ~= nil then
        GameEvents.PlayerTurnStartComplete.Add(OnBillyHeroicMomentTurnStarted);
    end
    if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
        GameEvents.PlayerTurnStarted.Add(OnBillyHeroicMomentTurnStarted);
    end
end
OnBillyHeroicMomentRegister();

-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Fast Charge":
--  Convert city [ICON_Power] Power directly into [ICON_Production] Production
--  (1 Power = 300 Production) for the city's current production item,
--  followed by a 5-turn cooldown.  Available Power may be less than the amount
--  needed to finish the whole item, in which case it injects as much Production
--  as the city's Power can pay for (capped at the item's remaining Production).
--  Engine boundary: XP2 CityPower exposes only read accessors
--  (GetFreePower / GetTemporaryPower / GetRequiredPower /
--  GetGeneratedPowerSources); there is NO Lua API to deduct Power from a city,
--  and those accessors are bound only on the UI city object (not the gameplay
--  city object).  So "available Power" = the UI-computed city supply
--  (free + temporary) minus what has already been spent this turn.
--  The UI-side button computes the exact remaining Production and available
--  Power and passes both to ExposedMembers.GH.FastCharge; this gameplay script
--  validates, adds the progress, finishes the item if fully paid for, and
--  records the cooldown.
-- ===========================================================================
local GH_ANBY = "LEADER_ANBY";
local GH_FAST_CHARGE_PER_POWER = 300;
local GH_FAST_CHARGE_COOLDOWN = 5;

local function IsAnby(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_ANBY;
end

local function FastChargeReadyTurn(playerID)
    local key = "GH_AnbyFastChargeReady_" .. tostring(playerID);
    local v = Game:GetProperty(key);
    if type(v) == "number" then return v; end
    return 0;
end

local function FastChargeSpentPower(playerID, turn)
    local key = "GH_AnbyFastChargeSpent_" .. tostring(playerID) .. "_" .. tostring(turn);
    local v = Game:GetProperty(key);
    if type(v) == "number" then return v; end
    return 0;
end

-- Scalar getters avoid passing tables across UI/Gameplay Lua contexts.
function ExposedMembers.GH.GetAnbyFastChargeReadyTurn(playerID)
    if not IsAnby(playerID) then return 0; end
    return FastChargeReadyTurn(playerID);
end

function ExposedMembers.GH.GetAnbyFastChargeSpentPower(playerID)
    if not IsAnby(playerID) then return 0; end
    return FastChargeSpentPower(playerID, Game.GetCurrentGameTurn());
end

function ExposedMembers.GH.FastCharge(playerID, cityID, uiRemaining, uiAvailable)
    if not IsAnby(playerID) then
        Log("fast charge rejected: not Anby player=" .. tostring(playerID));
        return false;
    end
    local turn = Game.GetCurrentGameTurn();
    local readyTurn = FastChargeReadyTurn(playerID);
    if turn < readyTurn then
        Log("fast charge rejected: cooldown until " .. tostring(readyTurn));
        return false;
    end
    local p = Players[playerID];
    if p == nil or p.GetCities == nil then return false; end
    local pCity = p:GetCities():FindID(cityID);
    if pCity == nil then return false; end
    local bq = pCity:GetBuildQueue();
    if bq == nil then return false; end
    local okCur, cur = pcall(function() return bq:CurrentlyBuilding(); end);
    if not okCur or cur == nil then
        Log("fast charge rejected: no active production city=" .. tostring(cityID));
        return false;
    end

    local remaining = math.floor(tonumber(uiRemaining) or 0);
    if remaining <= 0 then return false; end
    local fullNeeded = math.ceil(remaining / GH_FAST_CHARGE_PER_POWER);

    -- CityPower's GetFreePower/GetTemporaryPower accessors are only bound on the
    -- UI city object, not on the gameplay city object.  The UI button already
    -- computed the city's current supply, so pass it across as a validated
    -- scalar (same pattern as BuyWonder passing uiRemaining).
    local uiPower = tonumber(uiAvailable);
    local available = -1;
    if uiPower ~= nil and uiPower > 0 then
        available = math.floor(uiPower) - FastChargeSpentPower(playerID, turn);
    else
        if pCity.GetPower ~= nil then
            local ok, pCityPower = pcall(function() return pCity:GetPower(); end);
            if ok and pCityPower ~= nil and pCityPower.GetFreePower ~= nil then
                local ok2, free, temporary = pcall(function()
                    return pCityPower:GetFreePower(), pCityPower:GetTemporaryPower();
                end);
                if ok2 and free ~= nil then
                    if temporary == nil then temporary = 0; end
                    available = (free + temporary) - FastChargeSpentPower(playerID, turn);
                end
            end
        end
        Log("fast charge: gameplay power API unavailable, uiAvailable=" .. tostring(uiAvailable));
    end
    if available == nil or available <= 0 then
        Log("fast charge rejected: available=" .. tostring(available) .. " fullNeeded=" .. tostring(fullNeeded));
        return false;
    end

    local spend = math.min(math.floor(available), fullNeeded);
    if spend <= 0 then return false; end
    local prodGain = math.min(remaining, spend * GH_FAST_CHARGE_PER_POWER);

    local ok3, err = pcall(function() bq:AddProgress(prodGain); end);
    if not ok3 then
        Log("fast charge failed: " .. tostring(err));
        return false;
    end
    -- Only force completion when we paid for the whole remaining Production and
    -- AddProgress has not already advanced the queue to the next item.
    if prodGain >= remaining and bq.FinishProgress ~= nil then
        local okStill, still = pcall(function() return bq:CurrentlyBuilding(); end);
        if okStill and still == cur then
            pcall(function() bq:FinishProgress(); end);
        end
    end

    Game:SetProperty("GH_AnbyFastChargeReady_" .. tostring(playerID), turn + GH_FAST_CHARGE_COOLDOWN);
    Game:SetProperty("GH_AnbyFastChargeSpent_" .. tostring(playerID) .. "_" .. tostring(turn),
        FastChargeSpentPower(playerID, turn) + spend);
    Log("fast charge: player=" .. tostring(playerID) .. " city=" .. tostring(cityID) ..
        " prod=+" .. tostring(prodGain) .. " power=-" .. tostring(spend) ..
        " availableBefore=" .. tostring(available) .. " readyTurn=" .. tostring(turn + GH_FAST_CHARGE_COOLDOWN));
    return true, spend, prodGain;
end

-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Well-Trained":
--  Military units gain +1 [ICON_Strength] Combat Strength each turn under
--  Anby's command, up to +5.  Implemented as five custom promotions (each
--  carrying +1 Combat Strength via MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH);
--  UnitExperience:SetPromotion grants them without spending promotion points.
--  A per-unit property stores the first turn observed so the stack count is
--  saved with the unit and survives save/load.
-- ===========================================================================
local GH_ANBY_TRAINED_MAX = 5;
local GH_ANBY_TRAINED_FIRST_TURN_KEY = "GH_AnbyTrainedFirstTurn";
local GH_ANBY_TRAINED_PROMOTIONS = {};

local function GetAnbyTrainedPromotions()
    if GH_ANBY_TRAINED_PROMOTIONS[1] == nil and GameInfo ~= nil and GameInfo.UnitPromotions ~= nil then
        for i = 1, GH_ANBY_TRAINED_MAX do
            local row = GameInfo.UnitPromotions["PROMOTION_GH_ANBY_TRAINED_" .. tostring(i)];
            if row ~= nil then
                GH_ANBY_TRAINED_PROMOTIONS[i] = row.Index;
            end
        end
    end
    return GH_ANBY_TRAINED_PROMOTIONS;
end

local function IsAnbyMilitaryUnit(pUnit)
    if pUnit == nil or GameInfo == nil or GameInfo.Units == nil then return false; end
    local info = GameInfo.Units[pUnit:GetType()];
    if info == nil then return false; end
    return (info.Combat or 0) > 0 or (info.RangedCombat or 0) > 0;
end

local function ApplyAnbyWellTrained(playerID)
    if not IsAnby(playerID) then return; end
    local turn = Game.GetCurrentGameTurn();
    local p = Players[playerID];
    if p == nil or p.GetUnits == nil then return; end
    local units = p:GetUnits();
    if units == nil or units.Members == nil then return; end
    local promos = GetAnbyTrainedPromotions();
    if promos[1] == nil then return; end

    for _, pUnit in units:Members() do
        if IsAnbyMilitaryUnit(pUnit) and pUnit.GetProperty ~= nil
           and pUnit.SetProperty ~= nil and pUnit.GetExperience ~= nil then
            local firstTurn = pUnit:GetProperty(GH_ANBY_TRAINED_FIRST_TURN_KEY);
            if type(firstTurn) ~= "number" then
                firstTurn = turn;
                pUnit:SetProperty(GH_ANBY_TRAINED_FIRST_TURN_KEY, firstTurn);
            end
            local stacks = math.min(GH_ANBY_TRAINED_MAX, math.max(0, turn - firstTurn));
            local exp = pUnit:GetExperience();
            if exp ~= nil and exp.HasPromotion ~= nil and exp.SetPromotion ~= nil then
                for k = 1, stacks do
                    if promos[k] ~= nil and not exp:HasPromotion(promos[k]) then
                        exp:SetPromotion(promos[k]);
                        Log("well trained: player=" .. tostring(playerID) ..
                            " unit=" .. tostring(pUnit:GetID()) ..
                            " tier=" .. tostring(k) .. " turn=" .. tostring(turn));
                    end
                end
            end
        end
    end
end

local function OnAnbyWellTrainedTurn(playerID)
    ApplyAnbyWellTrained(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnAnbyWellTrainedTurn);
end
if Events ~= nil and Events.PlayerTurnActivated ~= nil then
    Events.PlayerTurnActivated.Add(OnAnbyWellTrainedTurn);
end

-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Charged Field":
--  At the start of the turn, units standing inside Anby's own territory gain
--  +2 Movement for that turn.
--  Data layer: ABILITY_GH_CHARGED_FIELD (Inactive) with
--  MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT Amount=2 via UnitAbilityModifiers —
--  the exact chain already proven in-game by "Erosive Energy Field" (-1 move).
--  Gameplay Lua grants/revokes that ability at each turn start according to
--  Map.GetPlot(x,y):GetOwner() == playerID, so the check is a turn-start
--  snapshot and the bonus lasts the whole turn.  The ability count is set
--  (not accumulated), so the several turn-start hooks stay idempotent.
--  (The official policy "Logistics" chain
--   EFFECT_ADJUST_UNIT_FRIENDLY_TERRITORY_START_MOVEMENT on TraitModifiers
--   was tried first and does not fire: in-game warrior still 2/2 in capital.)
-- ===========================================================================
local GH_ANBY_FIELD_ABILITY = "ABILITY_GH_CHARGED_FIELD";

local function SyncAnbyChargedFieldUnit(pUnit, playerID)
    if pUnit == nil then return false; end
    local ok, result = pcall(function()
        local ability = pUnit:GetAbility();
        if ability == nil then return false; end
        local inField = false;
        local x, y = pUnit:GetX(), pUnit:GetY();
        if x ~= nil and y ~= nil then
            local pPlot = Map.GetPlot(x, y);
            if pPlot ~= nil then inField = (pPlot:GetOwner() == playerID); end
        end
        local count = ability:GetAbilityCount(GH_ANBY_FIELD_ABILITY) or 0;
        if inField and count == 0 then
            ability:ChangeAbilityCount(GH_ANBY_FIELD_ABILITY, 1);
            return true;
        elseif not inField and count > 0 then
            ability:ChangeAbilityCount(GH_ANBY_FIELD_ABILITY, -count);
            return true;
        end
        return false;
    end);
    if not ok then
        Log("charged field: sync failed: " .. tostring(result));
        return false;
    end
    return result == true;
end

-- Idempotent: every turn-start hook re-evaluates the whole unit list; the
-- ability count is set (not accumulated), so repeated hooks never stack.
local function SyncAnbyChargedField(playerID)
    if not IsAnby(playerID) then return; end
    local turn = Game.GetCurrentGameTurn();
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end
    local units = pPlayer:GetUnits();
    if units == nil then return; end
    local synced = 0;
    for _, pUnit in units:Members() do
        if SyncAnbyChargedFieldUnit(pUnit, playerID) then synced = synced + 1; end
    end
    Log("charged field: turn=" .. tostring(turn) .. " player=" .. tostring(playerID) ..
        " synced=" .. tostring(synced));
end

function ExposedMembers.GH.SyncAnbyChargedFieldNow(playerID)
    if not IsAnby(playerID) then return false; end
    SyncAnbyChargedField(playerID);
    return true;
end

local function OnAnbyChargedFieldTurn(playerID)
    SyncAnbyChargedField(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStartComplete ~= nil then
    GameEvents.PlayerTurnStartComplete.Add(OnAnbyChargedFieldTurn);
end
if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnAnbyChargedFieldTurn);
end
if Events ~= nil and Events.PlayerTurnActivated ~= nil then
    Events.PlayerTurnActivated.Add(OnAnbyChargedFieldTurn);
end

-- ===========================================================================
--  Nekomiya Mana leader ability "Blade Claw Assault" - "Predator Bloodline"
--  When one of Neko's military units kills an enemy combat unit in combat,
--  50% chance the killed enemy is converted into a Builder and captured.
--  * Event: GameEvents.OnCombatOccurred(attackerPlayerID, attackerUnitID,
--    defenderPlayerID, defenderUnitID) - a gameplay-context event (used by
--    the official CivRoyale/Pirates scenario scripts).  The killed unit
--    still exists as an object but reports IsDead()/IsDelayedDeath().
--  * NOTE: by the time the event fires, the killed unit's GetX()/GetY() is
--    invalid (-9999) because it has already been removed, so the Builder is
--    placed at the surviving winner's plot (falls back to the killed unit's
--    plot if it is still a valid coordinate).
--  * "Enemy combat unit" = not a civilian: GetCombat()>0 or GetRangedCombat()>0
--    (with a pcall fallback to GameInfo.Units[type]).  "Converted into a
--    Builder and captured" = create a Builder owned by Neko's player.
-- ===========================================================================
local GH_PREDATOR_LEADER = "LEADER_NEKO";
local GH_PREDATOR_CHANCE = 50;            -- percent
local GH_PREDATOR_UNIT = "UNIT_BUILDER";

local function IsPredatorLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_PREDATOR_LEADER;
end

local function IsPredatorCombatUnit(pUnit)
    if pUnit == nil then return false; end
    local ok, combat, ranged = pcall(function()
        return pUnit:GetCombat(), pUnit:GetRangedCombat();
    end);
    if ok and combat ~= nil and ranged ~= nil then
        if combat > 0 or ranged > 0 then return true; end
        return false;
    end
    local okType, unitType = pcall(function() return pUnit:GetType(); end);
    if okType and unitType ~= nil then
        local info = GameInfo.Units[unitType];
        if info ~= nil and ((info.Combat or 0) > 0 or (info.RangedCombat or 0) > 0) then
            return true;
        end
    end
    return false;
end

local function IsPredatorKilled(pUnit)
    if pUnit == nil then return false; end
    local ok, dead = pcall(function() return pUnit:IsDead(); end);
    if ok and dead then return true; end
    local ok2, delayed = pcall(function() return pUnit:IsDelayedDeath(); end);
    if ok2 and delayed then return true; end
    return false;
end

local function FindPredatorUnit(playerID, unitID)
    if playerID == nil or playerID < 0 then return nil; end
    if unitID == nil or unitID < 0 then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil then return nil; end
    return units:FindID(unitID);
end

local function TryPredatorConvert(pWinnerPlayer, pWinnerUnit, pKilledUnit)
    if pWinnerPlayer == nil or pKilledUnit == nil then return; end
    if not IsPredatorCombatUnit(pKilledUnit) then return; end
    local roll = math.random(1, 100);
    if roll > GH_PREDATOR_CHANCE then
        Log("Predator Bloodline: roll=" .. tostring(roll) .. " no capture");
        return;
    end
    local unitInfo = GameInfo.Units[GH_PREDATOR_UNIT];
    if unitInfo == nil then return; end
    local units = pWinnerPlayer:GetUnits();
    if units == nil then return; end
    local x, y = nil, nil;
    local okKill, kx, ky = pcall(function() return pKilledUnit:GetX(), pKilledUnit:GetY(); end);
    if okKill and kx ~= nil and ky ~= nil and kx >= 0 and ky >= 0 then
        x, y = kx, ky;
    end
    if x == nil or y == nil then
        if pWinnerUnit == nil then return; end
        local okWin, wx, wy = pcall(function() return pWinnerUnit:GetX(), pWinnerUnit:GetY(); end);
        if not okWin or wx == nil or wy == nil or wx < 0 or wy < 0 then return; end
        x, y = wx, wy;
    end
    local newUnit = units:Create(unitInfo.Index, x, y);
    if newUnit ~= nil then
        Log("Predator Bloodline: captured at " .. tostring(x) .. "," .. tostring(y) .. " roll=" .. tostring(roll));
    else
        Log("Predator Bloodline: create failed at " .. tostring(x) .. "," .. tostring(y));
    end
end

local function OnPredatorCombat(attackerPlayerID, attackerUnitID, defenderPlayerID, defenderUnitID)
    -- Attacker (Neko) killed the defender (enemy combat unit)
    if IsPredatorLeader(attackerPlayerID) and not IsPredatorLeader(defenderPlayerID) then
        local pDefender = FindPredatorUnit(defenderPlayerID, defenderUnitID);
        if IsPredatorKilled(pDefender) then
            local pWinner = FindPredatorUnit(attackerPlayerID, attackerUnitID);
            TryPredatorConvert(Players[attackerPlayerID], pWinner, pDefender);
        end
        return;
    end
    -- Defender (Neko) killed the attacker (enemy combat unit)
    if IsPredatorLeader(defenderPlayerID) and not IsPredatorLeader(attackerPlayerID) then
        local pAttacker = FindPredatorUnit(attackerPlayerID, attackerUnitID);
        if IsPredatorKilled(pAttacker) then
            local pWinner = FindPredatorUnit(defenderPlayerID, defenderUnitID);
            TryPredatorConvert(Players[defenderPlayerID], pWinner, pAttacker);
        end
        return;
    end
end

if GameEvents ~= nil and GameEvents.OnCombatOccurred ~= nil then
    GameEvents.OnCombatOccurred.Add(OnPredatorCombat);
    Log("Predator Bloodline: OnCombatOccurred registered");
end

-- ===========================================================================
--  Nekomiya Mana leader ability "Blade Claw Assault" - "Predator Bloodline"
--  When one of Neko's military units kills an enemy combat unit in combat,
--  50% chance the killed enemy is converted into a Builder and captured.
--  * Event: GameEvents.OnCombatOccurred(attackerPlayerID, attackerUnitID,
--    defenderPlayerID, defenderUnitID) - a gameplay-context event (used by
--    the official CivRoyale/Pirates scenario scripts).  The killed unit
--    still exists as an object but reports IsDead()/IsDelayedDeath().
--  * NOTE: by the time the event fires, the killed unit's GetX()/GetY() is
--    invalid (-9999) because it has already been removed, so the Builder is
--    placed at the surviving winner's plot (falls back to the killed unit's
--    plot if it is still a valid coordinate).
--  * "Enemy combat unit" = not a civilian: GetCombat()>0 or GetRangedCombat()>0
--    (with a pcall fallback to GameInfo.Units[type]).  "Converted into a
--    Builder and captured" = create a Builder owned by Neko's player.
-- ===========================================================================
local GH_PREDATOR_LEADER = "LEADER_NEKO";
local GH_PREDATOR_CHANCE = 50;            -- percent
local GH_PREDATOR_UNIT = "UNIT_BUILDER";

local function IsPredatorLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_PREDATOR_LEADER;
end

local function IsPredatorCombatUnit(pUnit)
    if pUnit == nil then return false; end
    local ok, combat, ranged = pcall(function()
        return pUnit:GetCombat(), pUnit:GetRangedCombat();
    end);
    if ok and combat ~= nil and ranged ~= nil then
        if combat > 0 or ranged > 0 then return true; end
        return false;
    end
    local okType, unitType = pcall(function() return pUnit:GetType(); end);
    if okType and unitType ~= nil then
        local info = GameInfo.Units[unitType];
        if info ~= nil and ((info.Combat or 0) > 0 or (info.RangedCombat or 0) > 0) then
            return true;
        end
    end
    return false;
end

local function IsPredatorKilled(pUnit)
    if pUnit == nil then return false; end
    local ok, dead = pcall(function() return pUnit:IsDead(); end);
    if ok and dead then return true; end
    local ok2, delayed = pcall(function() return pUnit:IsDelayedDeath(); end);
    if ok2 and delayed then return true; end
    return false;
end

local function FindPredatorUnit(playerID, unitID)
    if playerID == nil or playerID < 0 then return nil; end
    if unitID == nil or unitID < 0 then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil then return nil; end
    return units:FindID(unitID);
end

local function TryPredatorConvert(pWinnerPlayer, pWinnerUnit, pKilledUnit)
    if pWinnerPlayer == nil or pKilledUnit == nil then return; end
    if not IsPredatorCombatUnit(pKilledUnit) then return; end
    local roll = math.random(1, 100);
    if roll > GH_PREDATOR_CHANCE then
        Log("Predator Bloodline: roll=" .. tostring(roll) .. " no capture");
        return;
    end
    local unitInfo = GameInfo.Units[GH_PREDATOR_UNIT];
    if unitInfo == nil then return; end
    local units = pWinnerPlayer:GetUnits();
    if units == nil then return; end
    local x, y = nil, nil;
    local okKill, kx, ky = pcall(function() return pKilledUnit:GetX(), pKilledUnit:GetY(); end);
    if okKill and kx ~= nil and ky ~= nil and kx >= 0 and ky >= 0 then
        x, y = kx, ky;
    end
    if x == nil or y == nil then
        if pWinnerUnit == nil then return; end
        local okWin, wx, wy = pcall(function() return pWinnerUnit:GetX(), pWinnerUnit:GetY(); end);
        if not okWin or wx == nil or wy == nil or wx < 0 or wy < 0 then return; end
        x, y = wx, wy;
    end
    local newUnit = units:Create(unitInfo.Index, x, y);
    if newUnit ~= nil then
        Log("Predator Bloodline: captured at " .. tostring(x) .. "," .. tostring(y) .. " roll=" .. tostring(roll));
    else
        Log("Predator Bloodline: create failed at " .. tostring(x) .. "," .. tostring(y));
    end
end

local function OnPredatorCombat(attackerPlayerID, attackerUnitID, defenderPlayerID, defenderUnitID)
    -- Attacker (Neko) killed the defender (enemy combat unit)
    if IsPredatorLeader(attackerPlayerID) and not IsPredatorLeader(defenderPlayerID) then
        local pDefender = FindPredatorUnit(defenderPlayerID, defenderUnitID);
        if IsPredatorKilled(pDefender) then
            local pWinner = FindPredatorUnit(attackerPlayerID, attackerUnitID);
            TryPredatorConvert(Players[attackerPlayerID], pWinner, pDefender);
        end
        return;
    end
    -- Defender (Neko) killed the attacker (enemy combat unit)
    if IsPredatorLeader(defenderPlayerID) and not IsPredatorLeader(attackerPlayerID) then
        local pAttacker = FindPredatorUnit(attackerPlayerID, attackerUnitID);
        if IsPredatorKilled(pAttacker) then
            local pWinner = FindPredatorUnit(defenderPlayerID, defenderUnitID);
            TryPredatorConvert(Players[defenderPlayerID], pWinner, pAttacker);
        end
        return;
    end
end

if GameEvents ~= nil and GameEvents.OnCombatOccurred ~= nil then
    GameEvents.OnCombatOccurred.Add(OnPredatorCombat);
    Log("Predator Bloodline: OnCombatOccurred registered");
end

-- 30g. 《辉光武装》/ Radiant Armament shared gameplay API
-- ===========================================================================
--  Starlight - Billy Kid: "Radiant Armament" / "辉光武装"
--  Gold purchase of the next normal promotion.
-- ===========================================================================

if ExposedMembers == nil then ExposedMembers = {}; end
ExposedMembers.GH = ExposedMembers.GH or {};

local GH_RA_LEADER = "LEADER_STARBILLY";
local GH_RA_PURCHASES_KEY = "GH_RadiantArmamentGoldPurchases";

local function LogRadiantArmament(message)
    print("[GentleHouse] [RadiantArmament] " .. tostring(message));
end

local function IsStarBilly(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_RA_LEADER;
end

local function GetPurchaseCount(pUnit)
    if pUnit == nil or pUnit.GetProperty == nil then return 0; end
    local ok, raw = pcall(function() return pUnit:GetProperty(GH_RA_PURCHASES_KEY); end);
    if not ok then return 0; end
    local count = tonumber(raw) or 0;
    if count < 0 then count = 0; end
    return math.floor(count);
end

-- Some rulesets expose GetLevel only to UI scripts.  Gameplay-side code can
-- still price the next promotion from GetExperienceForNextLevel(); when the
-- level reader is unavailable, use 0 and rely on the XP threshold for maxing.
local function GetExperienceLevel(exp)
    if exp == nil or exp.GetLevel == nil then return 0; end
    local ok, value = pcall(function() return exp:GetLevel(); end);
    if not ok then return 0; end
    return tonumber(value) or 0;
end

local function GetUnit(playerID, unitID)
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil, nil; end
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return pPlayer, nil; end
    return pPlayer, units:FindID(unitID);
end

local function GetCostInfo(playerID, unitID)
    local info = {
        eligible = false,
        reason = "invalid",
        cost = 0,
        xpNeed = 0,
        currentXP = 0,
        purchases = 0,
        multiplier = 0,
        level = 0,
        gold = 0,
    };
    local pPlayer, pUnit = GetUnit(playerID, unitID);
    if pPlayer == nil then info.reason = "no_player"; return info; end
    if not IsStarBilly(playerID) then info.reason = "not_starbilly"; return info; end
    local treasury = pPlayer:GetTreasury();
    if treasury ~= nil and treasury.GetGoldBalance ~= nil then
        local okGold, gold = pcall(function() return treasury:GetGoldBalance(); end);
        if okGold and gold ~= nil then info.gold = tonumber(gold) or 0; end
    end
    if pUnit == nil then info.reason = "missing_unit"; return info; end
    if pUnit:GetOwner() ~= playerID then info.reason = "not_owned"; return info; end

    local unitDef = GameInfo.Units[pUnit:GetType()];
    if unitDef == nil or unitDef.PromotionClass == nil
       or unitDef.PromotionClass == "" or unitDef.PromotionClass == "PROMOTION_CLASS_NONE" then
        info.reason = "no_promotion";
        return info;
    end
    -- Apostles and Spies use the separate random-promotion picker.  They are
    -- deliberately handled by the vanilla action, not this Gold button.
    if (tonumber(unitDef.NumRandomChoices) or 0) > 0 then
        info.reason = "random_promotion";
        return info;
    end
    local exp = pUnit:GetExperience();
    if exp == nil then info.reason = "no_experience"; return info; end

    local xpNeed = tonumber(exp:GetExperienceForNextLevel()) or 0;
    local currentXP = tonumber(exp:GetExperiencePoints()) or 0;
    local level = GetExperienceLevel(exp);
    info.xpNeed = xpNeed;
    info.currentXP = currentXP;
    info.level = level;
    info.purchases = GetPurchaseCount(pUnit);

    local canPromote = false;
    if exp.CanPromote ~= nil then
        local ok, value = pcall(function() return exp:CanPromote(); end);
        if ok then canPromote = value == true; end
    end
    if xpNeed <= 0 then
        info.reason = "maxed";
        return info;
    end
    if canPromote or currentXP >= xpNeed then
        info.reason = "already_ready";
        return info;
    end
    local maxLevel = tonumber(GlobalParameters.EXPERIENCE_MAX_LEVEL) or 6;
    if level >= maxLevel then
        info.reason = "maxed";
        return info;
    end

    info.eligible = true;
    info.reason = "eligible";
    -- First purchase: x2.  Every later Gold promotion on this unit doubles
    -- the multiplier again: x4, x8, x16...
    info.multiplier = 2 ^ (info.purchases + 1);
    info.cost = math.floor(xpNeed * info.multiplier + 0.5);
    return info;
end

function ExposedMembers.GH.GetRadiantArmamentInfo(playerID, unitID)
    return GetCostInfo(playerID, unitID);
end

function ExposedMembers.GH.PurchaseRadiantArmament(playerID, unitID)
    local info = GetCostInfo(playerID, unitID);
    local result = {
        success = false,
        ready = false,
        reason = info.reason,
        cost = info.cost,
        xpNeed = info.xpNeed,
        currentXP = info.currentXP,
        purchases = info.purchases,
        multiplier = info.multiplier,
        unitID = unitID,
    };
    if not info.eligible then return result; end

    local pPlayer, pUnit = GetUnit(playerID, unitID);
    if pPlayer == nil or pUnit == nil then result.reason = "missing_unit"; return result; end
    local treasury = pPlayer:GetTreasury();
    if treasury == nil or treasury.ChangeGoldBalance == nil then
        result.reason = "no_treasury";
        return result;
    end
    if info.gold < info.cost then
        result.reason = "not_enough_gold";
        return result;
    end
    local exp = pUnit:GetExperience();
    if exp == nil or exp.ChangeExperience == nil then
        result.reason = "no_experience";
        return result;
    end
    local delta = info.xpNeed - info.currentXP;
    if delta <= 0 then
        result.reason = "already_ready";
        return result;
    end

    -- Pay first.  If the XP change fails, refund immediately.
    local paid, payError = pcall(function() treasury:ChangeGoldBalance(-info.cost); end);
    if not paid then
        LogRadiantArmament("gold deduction failed player=" .. tostring(playerID)
            .. " unit=" .. tostring(unitID) .. " err=" .. tostring(payError));
        result.reason = "payment_failed";
        return result;
    end
    if exp.SetExperienceLocked ~= nil then
        pcall(function() exp:SetExperienceLocked(false); end);
    end
    local changed, xpError = pcall(function() exp:ChangeExperience(delta); end);
    if not changed then
        pcall(function() treasury:ChangeGoldBalance(info.cost); end);
        LogRadiantArmament("xp grant failed, refunded player=" .. tostring(playerID)
            .. " unit=" .. tostring(unitID) .. " err=" .. tostring(xpError));
        result.reason = "xp_failed";
        return result;
    end

    local purchases = info.purchases + 1;
    pcall(function() pUnit:SetProperty(GH_RA_PURCHASES_KEY, purchases); end);
    result.success = true;
    result.reason = "purchased";
    result.purchases = purchases;
    result.newXP = tonumber(exp:GetExperiencePoints()) or 0;
    result.newLevel = GetExperienceLevel(exp);
    if result.newLevel <= 0 then result.newLevel = info.level; end
    if exp.CanPromote ~= nil then
        local ok, value = pcall(function() return exp:CanPromote(); end);
        if ok then result.ready = value == true; end
    end
    if not result.ready and result.newXP >= info.xpNeed then result.ready = true; end
    LogRadiantArmament("purchased player=" .. tostring(playerID)
        .. " unit=" .. tostring(unitID)
        .. " level=" .. tostring(info.level)
        .. " xpNeed=" .. tostring(info.xpNeed)
        .. " partialXP=" .. tostring(info.currentXP)
        .. " cost=" .. tostring(info.cost)
        .. " multiplier=" .. tostring(info.multiplier)
        .. " purchases=" .. tostring(purchases)
        .. " ready=" .. tostring(result.ready));
    return result;
end

-- ===========================================================================
--  Neko - "Curious Left Tail" (part): all owned water tiles gain
--  +2 Food, +1 Production, +1 Science and +1 Culture per era.
--  All stacks are attached by Lua on load/turn start as the player's era
--  advances and tracked in a game property.  The first sync (first turn start
--  or load) attaches the tier-1 stack, so the bonus is active from the start
--  of the game and existing saves are back-filled.  The modifier is
--  MODIFIER_PLAYER_ADJUST_PLOT_YIELD with a TerrainClass=Water requirement,
--  covering every owned water plot (not only worked plots, with no city
--  population limit).
-- ===========================================================================
local GH_NEKO_WATER_ERA_LEADER = "LEADER_NEKO";
local GH_NEKO_WATER_ERA_STATE = "GH_NekoCuriousLeftWaterEra_";
local GH_NEKO_WATER_ERA_MAX = 12;

local function IsNekoWaterEraLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NEKO_WATER_ERA_LEADER;
end

local function SyncNekoCuriousLeftWaterEra(playerID)
    if not IsNekoWaterEraLeader(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local okEra, rawEra = pcall(function() return pPlayer:GetEra(); end);
    if not okEra then
        Log("neko curious left water era: GetEra failed " .. tostring(rawEra));
        return;
    end
    local era = math.floor(tonumber(rawEra) or 0);
    local target = era + 1;
    if target < 1 then target = 1; end
    if target > GH_NEKO_WATER_ERA_MAX then target = GH_NEKO_WATER_ERA_MAX; end
    local key = GH_NEKO_WATER_ERA_STATE .. tostring(playerID);
    -- Game:GetProperty returns ZERO values (not nil) when the property does not
    -- exist; read into a local before tonumber().
    local saved = Game:GetProperty(key);
    local applied = 0;
    if saved ~= nil and saved ~= "" then
        applied = math.floor(tonumber(saved) or 0);
    end
    if applied < 0 then applied = 0; end
    if target <= applied then return; end
    for stack = applied + 1, target do
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_FOOD");
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_PRODUCTION");
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_SCIENCE");
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_CULTURE");
        applied = stack;
        Game:SetProperty(key, tostring(applied));
        Log("neko curious left water era: granted stack=" .. tostring(stack)
            .. " era=" .. tostring(era) .. " player=" .. tostring(playerID));
    end
end

local function OnNekoCuriousLeftTurnStarted(playerID)
    SyncNekoCuriousLeftWaterEra(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnNekoCuriousLeftTurnStarted);
end
if Events ~= nil and Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
    Events.LoadGameViewStateDone.Add(function()
        local okPlayers, allPlayers = pcall(function() return Game.GetPlayers(); end);
        if okPlayers and allPlayers ~= nil then
            for _, pPlayer in pairs(allPlayers) do
                if pPlayer ~= nil then
                    SyncNekoCuriousLeftWaterEra(pPlayer:GetID());
                end
            end
        else
            local localPlayer = Game.GetLocalPlayer();
            if localPlayer ~= nil and localPlayer >= 0 then
                SyncNekoCuriousLeftWaterEra(localPlayer);
            end
        end
    end);
end
if Events ~= nil and Events.PlayerEraChanged ~= nil and Events.PlayerEraChanged.Add ~= nil then
    Events.PlayerEraChanged.Add(function(playerID, era)
        SyncNekoCuriousLeftWaterEra(playerID);
    end);
end

Log("neko curious left water era: hooks registered");

-- ===========================================================================
--  Neko - "Lucky Right Tail" (part): cities with a completed Harbor can buy
--  Settler, Builder, Trader and Archaeologist with Gold at half price.
--  The four purchase-cost modifiers carry the city requirement
--  GH_REQSET_NEKO_CITY_HAS_HARBOR, so they apply only in cities that have
--  completed the Harbor district (buildings in it are irrelevant).  They are
--  attached once per Neko player by Lua so existing saves are back-filled.
-- ===========================================================================
local GH_NEKO_LUCKY_PURCHASE_STATE = "GH_NekoLuckyRightPurchase_";
local GH_NEKO_LUCKY_PURCHASE_IDS = {
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_SETTLER",
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_BUILDER",
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_TRADER",
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_ARCHAEOLOGIST",
};

local function IsNekoLuckyRightLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == "LEADER_NEKO";
end

local function SyncNekoLuckyRightPurchase(playerID)
    if not IsNekoLuckyRightLeader(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local key = GH_NEKO_LUCKY_PURCHASE_STATE .. tostring(playerID);
    local saved = Game:GetProperty(key);
    -- GetProperty may return the value as either a number or a string; compare
    -- numerically so a stored 1 is recognized in either form.
    if saved ~= nil and (tonumber(saved) or 0) >= 1 then return; end
    for _, modifierID in ipairs(GH_NEKO_LUCKY_PURCHASE_IDS) do
        pPlayer:AttachModifierByID(modifierID);
    end
    Game:SetProperty(key, "1");
    Log("neko lucky right purchase discount: attached player=" .. tostring(playerID));
end

local function OnNekoLuckyRightTurnStarted(playerID)
    SyncNekoLuckyRightPurchase(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnNekoLuckyRightTurnStarted);
end
if Events ~= nil and Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
    Events.LoadGameViewStateDone.Add(function()
        local okPlayers, allPlayers = pcall(function() return Game.GetPlayers(); end);
        if okPlayers and allPlayers ~= nil then
            for _, pPlayer in pairs(allPlayers) do
                if pPlayer ~= nil then
                    SyncNekoLuckyRightPurchase(pPlayer:GetID());
                end
            end
        else
            local localPlayer = Game.GetLocalPlayer();
            if localPlayer ~= nil and localPlayer >= 0 then
                SyncNekoLuckyRightPurchase(localPlayer);
            end
        end
    end);
end

Log("neko lucky right purchase discount: hooks registered");

-- ===========================================================================
--  Neko - "Predator Bloodline" (part): Harbor build-charge production.
--  A Builder standing on the tile of one of the player's Harbor districts can
--  spend ONE of its remaining build charges to advance the owning city's
--  current production by 5% of that item's total cost.  All production
--  categories (units, districts, buildings/wonders, projects) are handled by
--  the UI, which resolves the current item's total cost and remaining cost;
--  gameplay re-validates the unit, Harbor tile, city, production queue and
--  charge count before applying AddProgress.  The added amount is clamped to
--  the remaining cost, so any excess from the 5% is discarded and never spills
--  into the next production item.  After a successful use the Builder's
--  remaining movement is set to zero.
--
--  The standard Lua API exposes Unit:GetBuildCharges() but no setter.  To
--  spend exactly one charge, the script activates the next unused hidden unit
--  ability (20 are defined); each carries
--  MODIFIER_UNIT_ADJUST_BUILDER_CHARGES (-1) on the unit's own collection.
--  The charge count is read before and after activation and the use is
--  rejected/rolled back unless it drops by exactly one.  Used ability stacks
--  are stored on the unit, so consumed charges persist through save/load
--  without a separate bookkeeping property.
-- ===========================================================================
local GH_NEKO_PREDATOR_CHARGE_MAX = 20;
local GH_NEKO_PREDATOR_CHARGE_PERCENT = 5;
local GH_NEKO_PREDATOR_CHARGE_PREFIX = "ABILITY_GH_NEKO_PREDATOR_CHARGE_";

local function IsNekoPredatorChargeLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == "LEADER_NEKO";
end

local function FindNekoPredatorChargeUnit(playerID, unitID)
    if playerID == nil or playerID < 0 then return nil; end
    if unitID == nil or unitID < 0 then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return nil; end
    return units:FindID(unitID);
end

local function IsNekoPredatorChargeBuilder(pUnit)
    if pUnit == nil then return false; end
    local okType, unitType = pcall(function() return pUnit:GetType(); end);
    if not okType or unitType == nil then return false; end
    local info = GameInfo.Units[unitType];
    if info == nil then return false; end
    -- Base-game Builders (and any civilian builder-type unit with build
    -- charges) qualify.  Military Engineers (SUPPORT) and Roman Legions
    -- (LAND_COMBAT) are deliberately not Builders.
    if info.FormationClass ~= "FORMATION_CLASS_CIVILIAN" then return false; end
    return (info.BuildCharges or 0) > 0;
end

local function GetNekoPredatorChargeCount(pUnit)
    if pUnit == nil then return nil; end
    local ok, charges = pcall(function() return pUnit:GetBuildCharges(); end);
    if not ok or charges == nil then return nil; end
    return math.floor(tonumber(charges) or 0);
end

local function FindNekoPredatorHarborCity(playerID, pUnit)
    if playerID == nil or pUnit == nil then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetCities == nil then return nil; end
    local harbor = GameInfo.Districts["DISTRICT_HARBOR"];
    if harbor == nil then return nil; end
    local okXY, ux, uy = pcall(function() return pUnit:GetX(), pUnit:GetY(); end);
    if not okXY or ux == nil or uy == nil or ux < 0 or uy < 0 then return nil; end
    local cities = pPlayer:GetCities();
    if cities == nil then return nil; end
    for _, pCity in cities:Members() do
        local okDistrict, pDistrict = pcall(function()
            return pCity:GetDistricts():GetDistrict(harbor.Index);
        end);
        if okDistrict and pDistrict ~= nil then
            local okDXY, dx, dy = pcall(function()
                return pDistrict:GetX(), pDistrict:GetY();
            end);
            if okDXY and dx == ux and dy == uy then
                return pCity;
            end
        end
    end
    return nil;
end

local function ConsumeNekoPredatorCharge(pUnit, chargesBefore)
    local okAbility, ability = pcall(function() return pUnit:GetAbility(); end);
    if okAbility and ability ~= nil
       and ability.GetAbilityCount ~= nil and ability.ChangeAbilityCount ~= nil then
        local foundSlot = false;
        for index = 1, GH_NEKO_PREDATOR_CHARGE_MAX do
            local abilityName = GH_NEKO_PREDATOR_CHARGE_PREFIX .. string.format("%02d", index);
            local okGet, count = pcall(function() return ability:GetAbilityCount(abilityName); end);
            if okGet and (tonumber(count) or 0) == 0 then
                foundSlot = true;
                local okChange, changeErr = pcall(function()
                    ability:ChangeAbilityCount(abilityName, 1);
                end);
                if not okChange then
                    Log("neko predator charge: ChangeAbilityCount failed ability=" ..
                        tostring(abilityName) .. " err=" .. tostring(changeErr));
                    break;
                end
                local after = GetNekoPredatorChargeCount(pUnit);
                if after ~= nil and after == chargesBefore - 1 then
                    return true, { mode = "ability", ability = abilityName };
                end
                pcall(function() ability:ChangeAbilityCount(abilityName, -1); end);
                Log("neko predator charge: ability did not reduce one charge ability=" ..
                    tostring(abilityName) .. " before=" .. tostring(chargesBefore) ..
                    " after=" .. tostring(after));
                break;
            end
        end
        if not foundSlot then
            Log("neko predator charge: no unused hidden ability slot (max=" ..
                tostring(GH_NEKO_PREDATOR_CHARGE_MAX) .. ")");
        end
    else
        Log("neko predator charge: Unit:GetAbility unavailable err=" .. tostring(ability));
    end

    -- The standard Lua API has no build-charge setter.  These paths are
    -- defensive fallbacks for custom GameCore builds that may expose one.
    if pUnit.ChangeBuildCharges ~= nil then
        local ok, err = pcall(function() pUnit:ChangeBuildCharges(-1); end);
        if ok then
            local after = GetNekoPredatorChargeCount(pUnit);
            if after ~= nil and after == chargesBefore - 1 then
                return true, { mode = "unit.ChangeBuildCharges" };
            end
            Log("neko predator charge: unit.ChangeBuildCharges did not reduce one charge before=" ..
                tostring(chargesBefore) .. " after=" .. tostring(after));
        else
            Log("neko predator charge: unit.ChangeBuildCharges failed err=" .. tostring(err));
        end
    end
    if pUnit.SetBuildCharges ~= nil then
        local ok, err = pcall(function() pUnit:SetBuildCharges(chargesBefore - 1); end);
        if ok then
            local after = GetNekoPredatorChargeCount(pUnit);
            if after ~= nil and after == chargesBefore - 1 then
                return true, { mode = "unit.SetBuildCharges", previous = chargesBefore };
            end
            Log("neko predator charge: unit.SetBuildCharges did not reduce one charge before=" ..
                tostring(chargesBefore) .. " after=" .. tostring(after));
        else
            Log("neko predator charge: unit.SetBuildCharges failed err=" .. tostring(err));
        end
    end
    if UnitManager ~= nil and UnitManager.ChangeBuildCharges ~= nil then
        local ok, err = pcall(function() UnitManager.ChangeBuildCharges(pUnit, -1); end);
        if ok then
            local after = GetNekoPredatorChargeCount(pUnit);
            if after ~= nil and after == chargesBefore - 1 then
                return true, { mode = "UnitManager.ChangeBuildCharges" };
            end
            Log("neko predator charge: UnitManager.ChangeBuildCharges did not reduce one charge before=" ..
                tostring(chargesBefore) .. " after=" .. tostring(after));
        else
            Log("neko predator charge: UnitManager.ChangeBuildCharges failed err=" .. tostring(err));
        end
    end
    return false, nil;
end

local function RestoreNekoPredatorCharge(pUnit, spendInfo)
    if pUnit == nil or spendInfo == nil then return; end
    local mode = spendInfo.mode;
    if mode == "ability" then
        pcall(function() pUnit:GetAbility():ChangeAbilityCount(spendInfo.ability, -1); end);
    elseif mode == "unit.ChangeBuildCharges" and pUnit.ChangeBuildCharges ~= nil then
        pcall(function() pUnit:ChangeBuildCharges(1); end);
    elseif mode == "unit.SetBuildCharges" and pUnit.SetBuildCharges ~= nil then
        pcall(function() pUnit:SetBuildCharges(spendInfo.previous); end);
    elseif mode == "UnitManager.ChangeBuildCharges" then
        if UnitManager ~= nil and UnitManager.ChangeBuildCharges ~= nil then
            pcall(function() UnitManager.ChangeBuildCharges(pUnit, 1); end);
        end
    end
end

local function ClearNekoPredatorMovement(pUnit)
    if pUnit == nil then return false; end
    local okGet, rawMoves = pcall(function() return pUnit:GetMovesRemaining(); end);
    if not okGet or rawMoves == nil then return false; end
    local movesLeft = tonumber(rawMoves) or 0;
    if movesLeft <= 0 then return true; end
    if pUnit.ChangeMovesRemaining ~= nil then
        pcall(function() pUnit:ChangeMovesRemaining(-movesLeft); end);
    end
    local okAfter, afterRaw = pcall(function() return pUnit:GetMovesRemaining(); end);
    local after = tonumber(afterRaw) or 0;
    if okAfter and after <= 0 then return true; end
    if UnitManager ~= nil and UnitManager.ChangeMovesRemaining ~= nil then
        local left = movesLeft;
        if okAfter and after > 0 then left = after; end
        pcall(function() UnitManager.ChangeMovesRemaining(pUnit, -left); end);
    end
    local okFinal, finalRaw = pcall(function() return pUnit:GetMovesRemaining(); end);
    local finalLeft = tonumber(finalRaw) or 0;
    if okFinal and finalLeft <= 0 then return true; end
    Log("neko predator charge: could not clear movement unit=" .. tostring(pUnit:GetID()) ..
        " moves=" .. tostring(movesLeft) .. " left=" .. tostring(finalRaw));
    return false;
end

-- UI-facing state.  The UI hides the fish button for anything that is not an
-- owned Builder; for a Builder it shows the button disabled with one of the
-- reason strings computed on the UI side.
function ExposedMembers.GH.GetNekoPredatorChargeState(playerID, unitID)
    if not IsNekoPredatorChargeLeader(playerID) then return nil; end
    local pUnit = FindNekoPredatorChargeUnit(playerID, unitID);
    if pUnit == nil then return nil; end
    local state = {
        isBuilder = IsNekoPredatorChargeBuilder(pUnit),
        charges = GetNekoPredatorChargeCount(pUnit) or 0,
        onHarbor = false,
        cityID = -1,
    };
    if state.isBuilder then
        local pCity = FindNekoPredatorHarborCity(playerID, pUnit);
        if pCity ~= nil then
            state.onHarbor = true;
            state.cityID = pCity:GetID();
        end
    end
    return state;
end

function ExposedMembers.GH.SpendNekoPredatorCharge(playerID, unitID, uiTotalCost, uiRemaining, uiNextMayMatchCurrent)
    local function Reject(reason, detail)
        Log("neko predator charge rejected: " .. tostring(reason) ..
            " player=" .. tostring(playerID) .. " unit=" .. tostring(unitID) ..
            (detail ~= nil and (" " .. tostring(detail)) or ""));
        return { ok = false, reason = reason };
    end

    if not IsNekoPredatorChargeLeader(playerID) then
        return Reject("not_neko");
    end
    local pUnit = FindNekoPredatorChargeUnit(playerID, unitID);
    if pUnit == nil then return Reject("no_unit"); end
    if not IsNekoPredatorChargeBuilder(pUnit) then return Reject("not_builder"); end
    local pCity = FindNekoPredatorHarborCity(playerID, pUnit);
    if pCity == nil then return Reject("not_harbor"); end
    local chargesBefore = GetNekoPredatorChargeCount(pUnit);
    if chargesBefore == nil or chargesBefore <= 0 then return Reject("no_charges"); end
    local total = math.floor(tonumber(uiTotalCost) or 0);
    local remaining = math.floor(tonumber(uiRemaining) or 0);
    if total <= 0 or remaining <= 0 then
        return Reject("invalid_production", "total=" .. tostring(total) .. " remaining=" .. tostring(remaining));
    end
    if remaining > total then remaining = total; end
    local bq = pCity:GetBuildQueue();
    if bq == nil then return Reject("no_build_queue"); end
    local okCur, current = pcall(function() return bq:CurrentlyBuilding(); end);
    if not okCur or current == nil then return Reject("no_production"); end

    -- Spend the charge first so a failure to pay can never grant production.
    local spent, spendInfo = ConsumeNekoPredatorCharge(pUnit, chargesBefore);
    if not spent then return Reject("charge_failed"); end

    local gain = math.floor(total * GH_NEKO_PREDATOR_CHARGE_PERCENT / 100);
    if gain < 1 then gain = 1; end
    if gain > remaining then gain = remaining; end

    local okAdd, addErr = pcall(function() bq:AddProgress(gain); end);
    if not okAdd then
        RestoreNekoPredatorCharge(pUnit, spendInfo);
        return Reject("progress_failed", "err=" .. tostring(addErr));
    end

    local completed = (gain >= remaining);
    -- Only force-complete if AddProgress did not complete the item by itself.
    -- Also skip forcing when the next queued item is the same production type:
    -- CurrentlyBuilding() would be identical before and after an automatic
    -- advance, so forcing could wrongly finish the next queue entry too.
    if completed and uiNextMayMatchCurrent ~= true and bq.FinishProgress ~= nil then
        local okStill, still = pcall(function() return bq:CurrentlyBuilding(); end);
        if okStill and still == current then
            pcall(function() bq:FinishProgress(); end);
        end
    end

    local movesCleared = ClearNekoPredatorMovement(pUnit);
    local chargesAfter = GetNekoPredatorChargeCount(pUnit);
    if chargesAfter == nil then chargesAfter = chargesBefore - 1; end

    Log("neko predator charge: player=" .. tostring(playerID) ..
        " unit=" .. tostring(unitID) .. " city=" .. tostring(pCity:GetID()) ..
        " total=" .. tostring(total) .. " remaining=" .. tostring(remaining) ..
        " gain=" .. tostring(gain) .. " charges=" .. tostring(chargesBefore) ..
        "->" .. tostring(chargesAfter) .. " completed=" .. tostring(completed) ..
        " movesCleared=" .. tostring(movesCleared) ..
        " mode=" .. tostring(spendInfo and spendInfo.mode));
    return {
        ok = true,
        gain = gain,
        chargesLeft = chargesAfter,
        completed = completed,
        movementCleared = movesCleared == true,
    };
end

Log("gameplay script loaded");
