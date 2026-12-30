-- ===========================================================================
--  Gentle House: UI-side bridge.
--  Events.QuestChanged is a UI-context event; forward it to the gameplay script
--  via the shared ExposedMembers table so Gold can be granted on the game side.
-- ===========================================================================
local function OnQuestChanged(cityStateID, completedQuestPlayerID)
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnQuestCompleted ~= nil then
        ExposedMembers.GH.OnQuestCompleted(cityStateID, completedQuestPlayerID);
    end
end
Events.QuestChanged.Add(OnQuestChanged);

-- Domain Expansion: a district was completed in one of our cities.  The city
-- captures its district memberships (including the city center) before and
-- after; the single new non-city-center type is the one just built, and the
-- gameplay script pays out that district's base Production cost as Gold.
local mDistrictSeen = {};

local function CollectDistrictTypes(pCity)
    local set = {};
    local districts = pCity:GetDistricts();
    if districts ~= nil then
        for _, d in districts:Members() do
            local t = d:GetType();
            if t ~= nil then set[t] = true; end
        end
    end
    return set;
end

local function CityKey(playerID, cityID)
    return tostring(playerID) .. ":" .. tostring(cityID);
end

local function OnCityProductionCompleted(playerID, cityID)
    if ExposedMembers == nil or ExposedMembers.GH == nil
       or ExposedMembers.GH.OnCityDistrictCompleted == nil then
        return;
    end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local pCity = pPlayer:GetCities():FindID(cityID);
    if pCity == nil then return; end
    local now = CollectDistrictTypes(pCity);
    local key = CityKey(playerID, cityID);
    local before = mDistrictSeen[key];
    mDistrictSeen[key] = now;
    if before == nil then
        -- first completion seen for this city; nothing to diff against yet
        return;
    end
    for districtType in pairs(now) do
        local row = GameInfo.Districts[districtType];
        if row ~= nil and row.CityCenter ~= 1 and not before[districtType] then
            ExposedMembers.GH.OnCityDistrictCompleted(playerID, cityID, districtType);
        end
    end
end

if Events ~= nil and Events.CityProductionCompleted ~= nil then
    Events.CityProductionCompleted.Add(OnCityProductionCompleted);
end

-- ===========================================================================
--  Leader ability "The Industry's Go-To": after establishing a trading post
--  in a City-State, send 1 free Envoy there.
--  UI-context: poll active trading posts on every turn and on trade-route
--  capacity / activity changes.  For each City-State where the local player
--  holds a trading post (city:GetTrade():HasActiveTradingPost(playerID)),
--  notify the gameplay side once per City-State (Game property dedupe there).
-- ===========================================================================
local function CityStateTradingPosts(playerID)
    local list = {};
    local pPlayer = Players[playerID];
    if pPlayer == nil then return list; end
    for cityStateID, other in pairs(Players) do
        if other ~= nil and cityStateID ~= playerID then
            local inf = other:GetInfluence();
            if inf ~= nil and inf:CanReceiveInfluence() then
                local cap = other:GetCities():GetCapitalCity();
                if cap ~= nil and cap.GetTrade ~= nil then
                    local trade = cap:GetTrade();
                    if trade ~= nil and trade.HasActiveTradingPost ~= nil
                       and trade:HasActiveTradingPost(playerID) then
                        table.insert(list, cityStateID);
                    end
                end
            end
        end
    end
    return list;
end

local function OnTradePostsCheck()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return; end
    if ExposedMembers == nil or ExposedMembers.GH == nil
       or ExposedMembers.GH.OnTradingPostInCityState == nil then return; end
    local list = CityStateTradingPosts(playerID);
    for _, cityStateID in ipairs(list) do
        ExposedMembers.GH.OnTradingPostInCityState(playerID, cityStateID);
    end
end

if Events ~= nil then
    if Events.TradeRouteCapacityChanged ~= nil then
        Events.TradeRouteCapacityChanged.Add(OnTradePostsCheck);
    end
    if Events.TradeRouteActivityChanged ~= nil then
        Events.TradeRouteActivityChanged.Add(OnTradePostsCheck);
    end
    if Events.PlayerTurnActivated ~= nil then
        Events.PlayerTurnActivated.Add(OnTradePostsCheck);
    end
    if Events.PlayerTurnStarted ~= nil then
        Events.PlayerTurnStarted.Add(OnTradePostsCheck);
    end
end

-- Billy Kid "Lost-Tech Construct": hand the local player's owned Oil Wells
-- ("x,y" tokens) to the gameplay script, which grants one Relic per well.
-- Player:GetImprovements() only exists on the UI side, so the scan lives here
-- and is pushed on improvement changes / turn activation.
local function BillyOilWellList()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return nil; end
    local cfg = PlayerConfigurations[playerID];
    if cfg == nil or cfg:GetLeaderTypeName() ~= "LEADER_BILLY" then return nil; end
    local oilWell = GameInfo.Improvements["IMPROVEMENT_OIL_WELL"];
    if oilWell == nil then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return nil; end
    local pImprovements = pPlayer:GetImprovements();
    if pImprovements == nil then return nil; end
    local plots = pImprovements:GetImprovementPlots();
    if plots == nil then return nil; end
    local wells = {};
    for _, plotID in ipairs(plots) do
        local pPlot = Map.GetPlotByIndex(plotID);
        if pPlot ~= nil and pPlot:GetImprovementType() == oilWell.Index then
            wells[#wells + 1] = tostring(pPlot:GetX()) .. "," .. tostring(pPlot:GetY());
        end
    end
    return wells;
end

local function PushBillyOilWells()
    local wells = BillyOilWellList();
    if wells == nil then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnBillyOilWells ~= nil then
        ExposedMembers.GH.OnBillyOilWells(Game.GetLocalPlayer(), wells);
    end
end

if Events ~= nil then
    if Events.ImprovementAddedToMap ~= nil then
        Events.ImprovementAddedToMap.Add(PushBillyOilWells);
    end
    if Events.PlayerTurnActivated ~= nil then
        Events.PlayerTurnActivated.Add(PushBillyOilWells);
    end
    if Events.PlayerTurnStarted ~= nil then
        Events.PlayerTurnStarted.Add(PushBillyOilWells);
    end
end

-- Billy Kid "Starlight - Heroic Moment": a Historic Moment was recorded for
-- the local player this turn.  Gameplay events have no "moment recorded"
-- hook, so listen on the UI side for NOTIFICATION_PRIDE_MOMENT_RECORDED and
-- forward to the gameplay script, which grants +1 Movement for the turn.
local function IsLocalBilly()
    local localPlayer = Game.GetLocalPlayer();
    local cfg = PlayerConfigurations[localPlayer];
    return localPlayer, cfg ~= nil and cfg:GetLeaderTypeName() == "LEADER_BILLY";
end

local function OnPrideMomentNotification(playerID, notificationID)
    if playerID == nil then return; end
    local localPlayer, isBilly = IsLocalBilly();
    if not isBilly or playerID ~= localPlayer then return; end
    local momentInfo = GameInfo.Notifications["NOTIFICATION_PRIDE_MOMENT_RECORDED"];
    if momentInfo == nil then return; end
    local pNotification = NotificationManager.Find(playerID, notificationID);
    if pNotification == nil then return; end
    if pNotification:GetType() ~= momentInfo.Hash then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnBillyHistoricMoment ~= nil then
        ExposedMembers.GH.OnBillyHistoricMoment(localPlayer);
        -- 立刻给所有单位 +1 剩余移动力（本回合立即生效）
        if ExposedMembers.GH.GrantBillyHeroicMomentNow ~= nil then
            ExposedMembers.GH.GrantBillyHeroicMomentNow(localPlayer);
        end
    end
end

if Events ~= nil and Events.NotificationAdded ~= nil then
    Events.NotificationAdded.Add(OnPrideMomentNotification);
end

-- 兜底：在历史时刻之后才出现的单位（例如本回合刚造好/刚买的单位）也获得 +1 剩余移动力。
-- 单位移动完毕时，若历史时刻标记仍在，则补发一次（每个单位每回合最多一次）。
local function OnBillyUnitMoveForMoment(playerID, unitID)
    local localPlayer, isBilly = IsLocalBilly();
    if not isBilly or playerID ~= localPlayer or unitID == nil then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnBillyUnitMoveForMoment ~= nil then
        ExposedMembers.GH.OnBillyUnitMoveForMoment(localPlayer, unitID);
    end
end

if Events ~= nil and Events.UnitMoveComplete ~= nil then
    Events.UnitMoveComplete.Add(OnBillyUnitMoveForMoment);
end

-- 安比《充能电场》：UI 侧回合激活钩子。
-- Gameplay 的回合开始钩子可能早于引擎恢复单位移动力，故在 UI 上下文
-- 回合激活后再推送一次；Gameplay 侧按 (回合, 单位ID) 记录，重复调用幂等。
local function OnAnbyChargedFieldActivated()
    local localPlayer = Game.GetLocalPlayer();
    if localPlayer == nil or localPlayer < 0 then return; end
    local cfg = PlayerConfigurations[localPlayer];
    if cfg == nil or cfg:GetLeaderTypeName() ~= "LEADER_ANBY" then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.SyncAnbyChargedFieldNow ~= nil then
        ExposedMembers.GH.SyncAnbyChargedFieldNow(localPlayer);
    end
end

if Events ~= nil and Events.PlayerTurnActivated ~= nil then
    Events.PlayerTurnActivated.Add(OnAnbyChargedFieldActivated);
end
