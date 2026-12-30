-- ===========================================================================
--  Gentle House: "Radiant Armament" / "辉光武装"
--  Adds a Gold-coin button to the UnitPanel action bar when the local player
--  is LEADER_STARBILLY.  The gameplay script owns validation, payment, and
--  the XP/level mutation.  On success the normal promotion chooser is opened.
-- ===========================================================================

local GH_RA_LEADER = "LEADER_STARBILLY";
local m_Attached = false;
local m_LastHidden = nil;
local m_Button = nil;
local OnRadiantArmamentClicked;

local function LogRadiantArmamentUI(message)
    print("[GentleHouse] [RadiantArmamentUI] " .. tostring(message));
end

local function IsLocalStarBilly()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_RA_LEADER;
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
    if ContextPtr == nil or Controls == nil or Controls.GH_RadiantArmamentButton == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack/StandardActionsStack");
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/StandardActionsStack"); end
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack"); end
    if stack == nil then return; end
    m_Button = Controls.GH_RadiantArmamentButton;
    m_Button:ChangeParent(stack);
    m_Button:RegisterCallback(Mouse.eLClick, OnRadiantArmamentClicked);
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

function Refresh()
    EnsureAttached();
    if not m_Attached or m_Button == nil then return; end
    if not IsLocalStarBilly() then
        SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_UNAVAILABLE");
        SetVisible(false);
        return;
    end
    SetVisible(true);
    SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_NO_UNIT");

    local playerID = Game.GetLocalPlayer();
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then return; end
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.GetRadiantArmamentInfo == nil then
        LogRadiantArmamentUI("gameplay bridge is missing GetRadiantArmamentInfo");
        return;
    end
    local ok, info = pcall(bridge.GetRadiantArmamentInfo, playerID, pUnit:GetID());
    if not ok or type(info) ~= "table" then
        LogRadiantArmamentUI("GetRadiantArmamentInfo failed err=" .. tostring(info));
        return;
    end
    if not info.eligible then
        if info.reason == "already_ready" then
            SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_ALREADY_READY");
        elseif info.reason == "maxed" then
            SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_MAXED");
        else
            SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_UNAVAILABLE");
        end
        return;
    end
    local cost = tostring(info.cost);
    local xpNeed = tostring(info.xpNeed);
    local multiplier = tostring(info.multiplier);
    if (tonumber(info.gold) or 0) < (tonumber(info.cost) or 0) then
        SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_NOT_ENOUGH_GOLD", cost, xpNeed, multiplier);
        return;
    end
    SetDisabled(false, "LOC_GH_RADIANT_ARMAMENT_READY", cost, xpNeed, multiplier);
end

OnRadiantArmamentClicked = function()
    local playerID = Game.GetLocalPlayer();
    if not IsLocalStarBilly() then return; end
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then Refresh(); return; end
    local unitID = pUnit:GetID();
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.PurchaseRadiantArmament == nil then
        LogRadiantArmamentUI("gameplay bridge is missing PurchaseRadiantArmament");
        return;
    end
    local ok, result = pcall(bridge.PurchaseRadiantArmament, playerID, unitID);
    if not ok or type(result) ~= "table" or not result.success then
        local reason = type(result) == "table" and result.reason or result;
        LogRadiantArmamentUI("purchase failed player=" .. tostring(playerID)
            .. " unit=" .. tostring(unitID) .. " reason=" .. tostring(reason));
        Refresh();
        return;
    end
    Refresh();
    if result.ready == true and LuaEvents ~= nil and LuaEvents.UnitPanel_PromoteUnit ~= nil then
        local pSelected = UI.GetHeadSelectedUnit();
        if pSelected ~= nil and pSelected:GetID() == unitID then
            pcall(function() LuaEvents.UnitPanel_PromoteUnit(); end);
        end
    end
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "UnitSelectionChanged",
        "UnitExperienceChanged",
        "UnitPromoted",
        "UnitPromotionAvailable",
        "TreasuryChanged",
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
