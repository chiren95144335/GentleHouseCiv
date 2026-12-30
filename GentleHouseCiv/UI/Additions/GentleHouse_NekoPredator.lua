-- ===========================================================================
--  Gentle House: Neko "Predator Bloodline" / "捕食者血统" Harbor charge button.
--  Adds a fish-icon button to the UnitPanel action bar.  The button is shown
--  only for an owned Builder of the local LEADER_NEKO player and is disabled
--  with a reason tooltip unless the Builder stands on one of that player's
--  Harbor district tiles, still has a build charge, and the owning city has
--  an active production item.  Each click spends exactly ONE charge; the
--  gameplay script owns validation, charge deduction, production progress,
--  overflow clamping and clearing the unit's remaining movement.
-- ===========================================================================

local GH_NP_LEADER = "LEADER_NEKO";
local GH_NP_PERCENT = 5;
local m_Attached = false;
local m_LastHidden = nil;
local m_Button = nil;
local OnNekoPredatorClicked;

local function LogNekoPredatorUI(message)
    print("[GentleHouse] [NekoPredatorUI] " .. tostring(message));
end

local function IsLocalNeko()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NP_LEADER;
end

local function RequestUnitPanelLayout()
    local unitPanel = ContextPtr:LookUpControl("/InGame/UnitPanel");
    if unitPanel ~= nil and unitPanel.RequestRefresh ~= nil then
        if pcall(function() unitPanel:RequestRefresh(); end) then return; end
    end
    local actions = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack");
    if actions ~= nil then
        actions:CalculateSize();
        actions:ReprocessAnchoring();
    end
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_NekoPredatorButton == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack/StandardActionsStack");
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/StandardActionsStack"); end
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack"); end
    if stack == nil then return; end
    m_Button = Controls.GH_NekoPredatorButton;
    m_Button:ChangeParent(stack);
    m_Button:RegisterCallback(Mouse.eLClick, OnNekoPredatorClicked);
    m_Button:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
    RequestUnitPanelLayout();
end

local function SetVisible(visible)
    if m_Button == nil then return; end
    m_Button:SetHide(not visible);
    if m_LastHidden ~= (not visible) then
        m_LastHidden = not visible;
        RequestUnitPanelLayout();
    end
end

local function SetDisabled(disabled, tooltipKey, ...)
    if m_Button == nil then return; end
    m_Button:SetDisabled(disabled == true);
    if tooltipKey ~= nil and tooltipKey ~= "" then
        local text = Locale.Lookup(tooltipKey, ...);
        m_Button:SetToolTipString(text);
    end
end

-- The BuildQueue cost/progress getters are UI-only.  Return both the total
-- cost and the remaining cost for every production category (building or
-- wonder, district, unit including corps/army costs, and project).
local function QueueEntryCoreKey(entry)
    if entry == nil then return nil; end
    local v = entry.BuildingType;
    if v ~= nil and v ~= 0 then return "B:" .. tostring(v); end
    v = entry.DistrictType;
    if v ~= nil and v ~= 0 then return "D:" .. tostring(v); end
    v = entry.UnitType;
    if v ~= nil and v ~= 0 then return "U:" .. tostring(v); end
    v = entry.ProjectType;
    if v ~= nil and v ~= 0 then return "P:" .. tostring(v); end
    return nil;
end

local function GetNextQueueMayMatchCurrent(bq)
    if bq == nil or bq.GetAt == nil then return true; end
    local ok, currentEntry, nextEntry = pcall(function()
        return bq:GetAt(0), bq:GetAt(1);
    end);
    if not ok or currentEntry == nil then return true; end
    if nextEntry == nil then return false; end
    local currentKey = QueueEntryCoreKey(currentEntry);
    local nextKey = QueueEntryCoreKey(nextEntry);
    if currentKey == nil or nextKey == nil then return true; end
    return currentKey == nextKey;
end

local function GetCityProductionInfo(pCity)
    if pCity == nil then return nil; end
    local bq = pCity:GetBuildQueue();
    if bq == nil or bq.GetCurrentProductionTypeHash == nil then return nil; end
    local okHash, hash = pcall(function() return bq:GetCurrentProductionTypeHash(); end);
    if not okHash or hash == nil or hash == 0 then return nil; end
    local nextMayMatch = GetNextQueueMayMatchCurrent(bq);

    local function BuildInfo(total, progress, name)
        local totalValue = math.floor(tonumber(total) or 0);
        if totalValue <= 0 then return nil; end
        local remaining = math.floor(totalValue - (tonumber(progress) or 0));
        if remaining < 0 then remaining = 0; end
        return {
            total = totalValue,
            remaining = remaining,
            name = Locale.Lookup(name or ""),
            nextMayMatch = nextMayMatch,
        };
    end

    local row = GameInfo.Buildings[hash];
    if row ~= nil then
        local ok, cost, progress = pcall(function()
            return bq:GetBuildingCost(row.Index), bq:GetBuildingProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end

    row = GameInfo.Districts[hash];
    if row ~= nil then
        local ok, cost, progress = pcall(function()
            return bq:GetDistrictCost(row.Index), bq:GetDistrictProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end

    row = GameInfo.Units[hash];
    if row ~= nil then
        local costFn = "GetUnitCost";
        if MilitaryFormationTypes ~= nil and bq.GetCurrentProductionTypeModifier ~= nil then
            local okForm, form = pcall(function() return bq:GetCurrentProductionTypeModifier(); end);
            if okForm and form == MilitaryFormationTypes.CORPS_MILITARY_FORMATION then
                costFn = "GetUnitCorpsCost";
            elseif okForm and form == MilitaryFormationTypes.ARMY_MILITARY_FORMATION then
                costFn = "GetUnitArmyCost";
            end
        end
        local ok, cost, progress = pcall(function()
            return bq[costFn](bq, row.Index), bq:GetUnitProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end

    row = GameInfo.Projects[hash];
    if row ~= nil then
        local ok, cost, progress = pcall(function()
            return bq:GetProjectCost(row.Index), bq:GetProjectProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end
    return nil;
end

local function GetChargeState(playerID, unitID)
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.GetNekoPredatorChargeState == nil then return nil; end
    local ok, info = pcall(bridge.GetNekoPredatorChargeState, playerID, unitID);
    if not ok then
        LogNekoPredatorUI("GetNekoPredatorChargeState failed err=" .. tostring(info));
        return nil;
    end
    if type(info) ~= "table" then return nil; end
    return info;
end

function Refresh()
    EnsureAttached();
    if not m_Attached or m_Button == nil then return; end
    if not IsLocalNeko() then
        SetVisible(false);
        return;
    end
    local playerID = Game.GetLocalPlayer();
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then
        SetVisible(false);
        return;
    end
    local state = GetChargeState(playerID, pUnit:GetID());
    if state == nil or not state.isBuilder then
        SetVisible(false);
        return;
    end
    SetVisible(true);
    SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_NOT_HARBOR");

    if not state.onHarbor or state.cityID == nil or state.cityID < 0 then return; end
    local charges = math.floor(tonumber(state.charges) or 0);
    if charges <= 0 then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_NO_CHARGES");
        return;
    end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetCities == nil then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_UNAVAILABLE");
        return;
    end
    local pCity = pPlayer:GetCities():FindID(state.cityID);
    if pCity == nil then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_UNAVAILABLE");
        return;
    end
    local prod = GetCityProductionInfo(pCity);
    if prod == nil or prod.remaining <= 0 then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_NO_PRODUCTION");
        return;
    end
    local gain = math.floor((tonumber(prod.total) or 0) * GH_NP_PERCENT / 100);
    if gain < 1 then gain = 1; end
    if gain > prod.remaining then gain = prod.remaining; end
    SetDisabled(false, "LOC_GH_NEKO_PREDATOR_CHARGE_READY",
        tostring(gain), tostring(prod.name or ""), tostring(prod.total), tostring(charges));
end

OnNekoPredatorClicked = function()
    local playerID = Game.GetLocalPlayer();
    if not IsLocalNeko() then return; end
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then Refresh(); return; end
    local unitID = pUnit:GetID();
    local state = GetChargeState(playerID, unitID);
    if state == nil or not state.isBuilder or not state.onHarbor
       or state.cityID == nil or state.cityID < 0
       or (tonumber(state.charges) or 0) <= 0 then
        Refresh();
        return;
    end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetCities == nil then Refresh(); return; end
    local pCity = pPlayer:GetCities():FindID(state.cityID);
    if pCity == nil then Refresh(); return; end
    local prod = GetCityProductionInfo(pCity);
    if prod == nil or prod.remaining <= 0 then Refresh(); return; end
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.SpendNekoPredatorCharge == nil then
        LogNekoPredatorUI("gameplay bridge is missing SpendNekoPredatorCharge");
        return;
    end
    local ok, result = pcall(bridge.SpendNekoPredatorCharge, playerID, unitID,
        prod.total, prod.remaining, prod.nextMayMatch == true);
    if not ok then
        LogNekoPredatorUI("SpendNekoPredatorCharge failed err=" .. tostring(result));
    elseif type(result) == "table" then
        LogNekoPredatorUI("spend result ok=" .. tostring(result.ok) ..
            " reason=" .. tostring(result.reason) ..
            " gain=" .. tostring(result.gain) ..
            " chargesLeft=" .. tostring(result.chargesLeft) ..
            " movementCleared=" .. tostring(result.movementCleared));
    end
    Refresh();
    RequestUnitPanelLayout();
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "UnitSelectionChanged",
        "UnitChargesChanged",
        "UnitMoved",
        "UnitMoveComplete",
        "UnitMovementPointsChanged",
        "UnitMovementPointsCleared",
        "UnitMovementPointsRestored",
        "UnitAddedToMap",
        "UnitRemovedFromMap",
        "UnitPromoted",
        "CityProductionChanged",
        "CityProductionCompleted",
        "CityProductionQueueChanged",
        "CityProductionUpdated",
        "PlayerTurnActivated",
        "LocalPlayerChanged",
        "GameLoaded",
    };
    if Events ~= nil then
        for _, name in ipairs(EVENT_HOOKS) do
            if Events[name] ~= nil and Events[name].Add ~= nil then
                Events[name].Add(Refresh);
            end
        end
    end
    Refresh();
end

if Events ~= nil and Events.LoadGameViewStateDone ~= nil then
    Events.LoadGameViewStateDone.Add(Initialize);
end
