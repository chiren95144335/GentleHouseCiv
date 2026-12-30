-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Fast Charge" button.
--  Attached into the official CityPanel action bar (/InGame/CityPanel/ActionStack).
--  Visible only when the local player is led by LEADER_ANBY and one of their
--  own cities is selected.  Enabled when:
--    * the 5-turn cooldown has expired,
--    * the city has an active production item,
--    * the city has available Power (>= 1).
--  Clicking calls ExposedMembers.GH.FastCharge (gameplay context) with the
--  UI-computed available Power; it spends up to ceil(remaining / 300) Power,
--  adds 300 Production per Power, finishes the item if fully paid for, and
--  starts the 5-turn cooldown.
-- ===========================================================================

local GH_ANBY = "LEADER_ANBY";
local GH_PROD_PER_POWER = 300;
local GH_COOLDOWN = 5;
local m_Attached = false;
local OnFastChargeClicked;

local function IsLocalAnby()
    local iPlayer = Game.GetLocalPlayer();
    if iPlayer == nil or iPlayer < 0 then return false; end
    local cfg = PlayerConfigurations[iPlayer];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_ANBY;
end

local function GetSelectedCity()
    if UI == nil or UI.GetHeadSelectedCity == nil then return nil; end
    local pCity = UI.GetHeadSelectedCity();
    if pCity == nil then return nil; end
    return pCity:GetOwner(), pCity:GetID(), pCity;
end

-- UI-only authoritative BuildQueue getters (see official CitySupport.lua).
-- Returns remaining Production and localized name for any production category.
local function GetCurrentProduction(pCity)
    if pCity == nil then return nil; end
    local bq = pCity:GetBuildQueue();
    if bq == nil or bq.GetCurrentProductionTypeHash == nil then return nil; end
    local ok, hash = pcall(function() return bq:GetCurrentProductionTypeHash(); end);
    if not ok or hash == nil or hash == 0 then return nil; end

    local row = GameInfo.Buildings[hash];
    if row ~= nil then
        local ok2, cost, progress = pcall(function()
            return bq:GetBuildingCost(row.Index), bq:GetBuildingProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end

    row = GameInfo.Districts[hash];
    if row ~= nil then
        local ok2, cost, progress = pcall(function()
            return bq:GetDistrictCost(row.Index), bq:GetDistrictProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end

    row = GameInfo.Units[hash];
    if row ~= nil then
        local costFn = "GetUnitCost";
        if MilitaryFormationTypes ~= nil and bq.GetCurrentProductionTypeModifier ~= nil then
            local okF, form = pcall(function() return bq:GetCurrentProductionTypeModifier(); end);
            if okF and form == MilitaryFormationTypes.CORPS_MILITARY_FORMATION then
                costFn = "GetUnitCorpsCost";
            elseif okF and form == MilitaryFormationTypes.ARMY_MILITARY_FORMATION then
                costFn = "GetUnitArmyCost";
            end
        end
        local ok2, cost, progress = pcall(function()
            return bq[costFn](bq, row.Index), bq:GetUnitProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end

    row = GameInfo.Projects[hash];
    if row ~= nil then
        local ok2, cost, progress = pcall(function()
            return bq:GetProjectCost(row.Index), bq:GetProjectProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end
    return nil;
end

-- XP2 CityPower is read-only; supply = free (renewable) + temporary (allocated).
-- Subtract any Power already spent this turn by an earlier Fast Charge.
local function GetAvailablePower(iPlayer, pCity)
    if pCity == nil or pCity.GetPower == nil then return nil; end
    local ok, pCityPower = pcall(function() return pCity:GetPower(); end);
    if not ok or pCityPower == nil or pCityPower.GetFreePower == nil then return nil; end
    local ok2, free, temporary = pcall(function()
        return pCityPower:GetFreePower(), pCityPower:GetTemporaryPower();
    end);
    if not ok2 or free == nil then return nil; end
    if temporary == nil then temporary = 0; end
    local spent = 0;
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.GetAnbyFastChargeSpentPower ~= nil then
        local ok3, v = pcall(ExposedMembers.GH.GetAnbyFastChargeSpentPower, iPlayer);
        if ok3 and type(v) == "number" then spent = v; end
    end
    return free + temporary - spent;
end

local function GetCooldownLeft(iPlayer)
    local ready = 0;
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.GetAnbyFastChargeReadyTurn ~= nil then
        local ok, v = pcall(ExposedMembers.GH.GetAnbyFastChargeReadyTurn, iPlayer);
        if ok and type(v) == "number" then ready = v; end
    end
    local turn = 0;
    if Game ~= nil then
        if Game.GetProperty ~= nil then
            local ok, v = pcall(Game.GetProperty, Game, "GH_AnbyFastChargeReady_" .. tostring(iPlayer));
            if ok and type(v) == "number" then ready = v; end
        end
        if Game.GetCurrentGameTurn ~= nil then
            local ok2, t = pcall(Game.GetCurrentGameTurn);
            if ok2 and type(t) == "number" then turn = t; end
        end
    end
    return math.max(0, ready - turn);
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_FastChargeCheck == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/CityPanel/ActionStack");
    if stack == nil then return; end
    Controls.GH_FastChargeCheck:ChangeParent(stack);
    Controls.GH_FastChargeCheck:RegisterCheckHandler(OnFastChargeClicked);
    Controls.GH_FastChargeCheck:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
end

function Refresh()
    EnsureAttached();
    if not m_Attached then return; end
    local cb = Controls.GH_FastChargeCheck;
    if cb == nil then return; end
    if not IsLocalAnby() then
        cb:SetHide(true);
        return;
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iPlayer ~= Game.GetLocalPlayer() or pCity == nil then
        cb:SetHide(true);
        return;
    end
    cb:SetHide(false);
    cb:SetSelected(false);

    local left = GetCooldownLeft(iPlayer);
    if left > 0 then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_COOLDOWN", tostring(left)));
        return;
    end
    local remaining, prodName = GetCurrentProduction(pCity);
    if remaining == nil or remaining <= 0 then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_NONE"));
        return;
    end
    local needed = math.ceil(remaining / GH_PROD_PER_POWER);
    local available = GetAvailablePower(iPlayer, pCity) or 0;
    if available <= 0 then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_LOW_POWER",
            tostring(needed)));
        return;
    end
    local spend = math.min(math.floor(available), needed);
    local prodGain = math.min(remaining, spend * GH_PROD_PER_POWER);
    cb:SetDisabled(false);
    cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_READY",
        tostring(spend), prodName or "", tostring(prodGain), tostring(available)));
end

OnFastChargeClicked = function()
    if Controls ~= nil and Controls.GH_FastChargeCheck ~= nil then
        Controls.GH_FastChargeCheck:SetSelected(false);
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iCity == nil or pCity == nil then Refresh(); return; end
    local remaining = GetCurrentProduction(pCity);
    if remaining == nil or remaining <= 0 then Refresh(); return; end
    local available = GetAvailablePower(iPlayer, pCity) or 0;
    print("[GentleHouse] fast charge UI click: player=" .. tostring(iPlayer) ..
        " city=" .. tostring(iCity) .. " remaining=" .. tostring(remaining) ..
        " available=" .. tostring(available));
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.FastCharge ~= nil then
        local ok, err = pcall(ExposedMembers.GH.FastCharge, iPlayer, iCity, remaining, available);
        if not ok then
            print("[GentleHouse] fast charge UI bridge failed: " .. tostring(err));
        end
    else
        print("[GentleHouse] fast charge UI bridge missing ExposedMembers.GH.FastCharge");
    end
    Refresh();
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "CitySelectionChanged",
        "CityProductionChanged",
        "CityProductionCompleted",
        "CityPowerChanged",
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

Events.LoadGameViewStateDone.Add(Initialize);
