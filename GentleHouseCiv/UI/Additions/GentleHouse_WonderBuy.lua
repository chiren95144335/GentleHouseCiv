-- ===========================================================================
--  Gentle House: "Cunning of the Hares" - Gold wonder purchase button.
--  Attached into the official CityPanel action bar
--  (/InGame/CityPanel/ActionStack), next to Purchase Tile, Manage Citizens,
--  Purchase with Gold, Purchase with Faith and Change Production.
--  Visible ONLY when the local player is led by LEADER_NICOLE (this is her
--  leader ability "Cunning of the Hares", so Anby and Billy never see it) and
--  one of her own cities is selected; enabled only while that city builds a Wonder.
--  Price = 2 x remaining Production (computed in UI context, where
--  GetCurrentProductionTypeHash / GetBuildingCost / GetBuildingProgress live).
--  Payment and progress changes happen in the gameplay script via
--  ExposedMembers.GH.BuyWonder.
-- ===========================================================================

local GH_NICOLE = "LEADER_NICOLE";
local GOLD_PER_PROD = 2;
local m_Attached = false;
local OnBuyWonderClicked;

local function IsLocalNicole()
    local iPlayer = Game.GetLocalPlayer();
    if iPlayer == nil or iPlayer < 0 then return false; end
    local cfg = PlayerConfigurations[iPlayer];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NICOLE;
end

local function GetSelectedCity()
    if UI == nil or UI.GetHeadSelectedCity == nil then return nil; end
    local pCity = UI.GetHeadSelectedCity();
    if pCity == nil then return nil; end
    return pCity:GetOwner(), pCity:GetID(), pCity;
end

-- UI-context authoritative production info (official BuildQueue API).
local function GetWonderInfo(pCity)
    if pCity == nil then return nil; end
    local bq = pCity:GetBuildQueue();
    if bq == nil or bq.GetCurrentProductionTypeHash == nil then return nil; end
    local ok, hash = pcall(function() return bq:GetCurrentProductionTypeHash(); end);
    if not ok or hash == nil or hash == 0 then return nil; end
    local bRow = GameInfo.Buildings[hash];
    if bRow == nil or bRow.IsWonder ~= true then return nil; end
    local ok2, cost, progress = pcall(function()
        return bq:GetBuildingCost(bRow.Index), bq:GetBuildingProgress(bRow.Index);
    end);
    if not ok2 or cost == nil or cost <= 0 then return nil; end
    if progress == nil or progress < 0 then progress = 0; end
    local remaining = cost - progress;
    if remaining <= 0 then return nil; end
    return bRow, remaining, remaining * GOLD_PER_PROD;
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_WonderBuyCheck == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/CityPanel/ActionStack");
    if stack == nil then return; end
    Controls.GH_WonderBuyCheck:ChangeParent(stack);
    Controls.GH_WonderBuyCheck:RegisterCheckHandler(OnBuyWonderClicked);
    Controls.GH_WonderBuyCheck:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
end

function Refresh()
    EnsureAttached();
    if not m_Attached then return; end
    local cb = Controls.GH_WonderBuyCheck;
    if cb == nil then return; end
    if not IsLocalNicole() then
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
    local bRow, remaining, price = GetWonderInfo(pCity);
    if bRow == nil then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_WONDER_BUY_TOOLTIP_NONE"));
        return;
    end
    cb:SetDisabled(false);
    cb:SetToolTipString(Locale.Lookup("LOC_GH_WONDER_BUY_TOOLTIP",
        tostring(price), Locale.Lookup(bRow.Name), tostring(remaining)));
end

OnBuyWonderClicked = function()
    if Controls ~= nil and Controls.GH_WonderBuyCheck ~= nil then
        Controls.GH_WonderBuyCheck:SetSelected(false);
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iCity == nil or pCity == nil then Refresh(); return; end
    local bRow, remaining, price = GetWonderInfo(pCity);
    if bRow == nil then Refresh(); return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.BuyWonder ~= nil then
        pcall(ExposedMembers.GH.BuyWonder, iPlayer, iCity, bRow.BuildingType, remaining);
    end
    Refresh();
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "CitySelectionChanged",
        "CityProductionChanged",
        "CityProductionCompleted",
        "PlayerTurnActivated",
        "TreasuryChanged",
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
