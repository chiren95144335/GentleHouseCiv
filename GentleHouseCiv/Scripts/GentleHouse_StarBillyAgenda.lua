-- ===========================================================================
--  Starlight - Billy Kid agenda: "A Joyride Through Industry" / 
--  "小摩托的工业巡礼"
--  Likes civilizations with the most Industrial Zones; dislikes civilizations
--  that have none, once industrialization has begun.
--
--  The SQL/XML agenda is attached to LEADER_STARBILLY for display and for the
--  leader's historical agenda.  The engine has no native requirement that
--  compares per-civilization counts of one district type, so the attitude is
--  synchronised here at each of Starlight's turn starts.
--
--  Rules:
--    * compare Starlight and met, alive, non-team major civilizations;
--    * count DISTRICT_INDUSTRIAL_ZONE and its replacements (Hansa, Oppidum);
--    * while nobody has an Industrial Zone, do not judge anybody;
--    * once at least one has one: tied highest count -> +6, zero -> -6;
--    * all other cases are neutral (0).
--
--  AiDiplomacy:AdjustBaseDiplomacy(targetPlayerID, delta) adds to the AI's
--  base diplomacy value for that target.  The applied amount for each target
--  is stored in a Game property so that only the difference is added or
--  removed when the counts change (including after loading a saved game).
-- ===========================================================================

local GH_STARBILLY_LEADER = "LEADER_STARBILLY";
local GH_AGENDA_VALUE     = 6;
local GH_INDUSTRIAL_ZONE  = "DISTRICT_INDUSTRIAL_ZONE";
local GH_AGENDA_PREFIX    = "GH_StarBillyIndustrialTour_";
local GH_INDUSTRIAL_TYPES = nil;
local GH_MISSING_API_LOGGED = false;

local function Log(msg)
    print("[GentleHouse] [StarBillyAgenda] " .. tostring(msg));
end

-- DistrictReplaces lists unique replacements of a district.  A civilization's
-- Hansa / Oppidum is its Industrial Zone for this agenda, even though the
-- literal district type is not DISTRICT_INDUSTRIAL_ZONE.
local function IsIndustrialZoneType(districtType)
    if districtType == nil then return false; end;
    if GH_INDUSTRIAL_TYPES == nil then
        GH_INDUSTRIAL_TYPES = {};
        GH_INDUSTRIAL_TYPES[GH_INDUSTRIAL_ZONE] = true;
        local ok = pcall(function()
            if GameInfo ~= nil and GameInfo.DistrictReplaces ~= nil then
                for row in GameInfo.DistrictReplaces() do
                    if row.ReplacesDistrictType == GH_INDUSTRIAL_ZONE
                       and row.CivUniqueDistrictType ~= nil then
                        GH_INDUSTRIAL_TYPES[row.CivUniqueDistrictType] = true;
                    end
                end
            end
        end);
        if not ok then
            Log("DistrictReplaces scan failed; only the base Industrial Zone will count");
        end
    end
    return GH_INDUSTRIAL_TYPES[districtType] == true;
end

local function CountIndustrialZones(pPlayer)
    if pPlayer == nil then return 0; end;
    local count = 0;
    local cities = pPlayer:GetCities();
    if cities == nil then return 0; end;
    for _, pCity in cities:Members() do
        local districts = pCity:GetDistricts();
        if districts ~= nil then
            for _, pDistrict in districts:Members() do
                local districtType = nil;
                local ok = pcall(function()
                    districtType = pDistrict:GetType();
                end);
                if ok and IsIndustrialZoneType(districtType) then
                    count = count + 1;
                end
            end
        end
    end
    return count;
end

local function AppliedPropertyKey(selfID, targetID)
    return GH_AGENDA_PREFIX .. tostring(selfID) .. "_" .. tostring(targetID);
end

local function ApplyAgendaValue(selfID, ai, targetID, desiredValue)
    local key = AppliedPropertyKey(selfID, targetID);
    local previous = tonumber(Game:GetProperty(key));
    if previous == nil then previous = 0; end;
    if previous == desiredValue then return; end;

    local delta = desiredValue - previous;
    local ok, err = pcall(function()
        ai:AdjustBaseDiplomacy(targetID, delta);
    end);
    if not ok then
        Log("adjust failed player=" .. tostring(selfID) .. " target=" .. tostring(targetID) ..
            " from=" .. tostring(previous) .. " to=" .. tostring(desiredValue) ..
            " err=" .. tostring(err));
        return;
    end

    Game:SetProperty(key, desiredValue);
    Log("player=" .. tostring(selfID) .. " target=" .. tostring(targetID) ..
        " value " .. tostring(previous) .. " -> " .. tostring(desiredValue) ..
        " (delta " .. tostring(delta) .. ")");
end

local function OnStarBillyTurnStarted(playerID)
    if playerID == nil or playerID < 0 then return; end;
    local cfg = PlayerConfigurations[playerID];
    if cfg == nil or cfg:GetLeaderTypeName() ~= GH_STARBILLY_LEADER then return; end;

    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer:IsHuman() then return; end;
    local pDiplomacy = pPlayer:GetDiplomacy();
    if pDiplomacy == nil then return; end;

    local ai = pPlayer:GetDiplomaticAI();
    if ai == nil or ai.AdjustBaseDiplomacy == nil then
        if not GH_MISSING_API_LOGGED then
            GH_MISSING_API_LOGGED = true;
            Log("AiDiplomacy:AdjustBaseDiplomacy is unavailable; agenda has no effect");
        end
        return;
    end

    local selfCount = CountIndustrialZones(pPlayer);
    local entries = {};
    local teams = Game.GetPlayers();
    if teams ~= nil then
        for _, pOther in pairs(teams) do
            local otherID = pOther:GetID();
            if otherID ~= playerID
               and pOther:IsMajor()
               and pOther:IsAlive()
               and pOther:GetTeam() ~= pPlayer:GetTeam()
               and pDiplomacy:HasMet(otherID) then
                entries[#entries + 1] = {
                    id = otherID,
                    count = CountIndustrialZones(pOther),
                };
            end
        end
    end

    -- The leader's own count participates in "the most".  If only Starlight
    -- has an Industrial Zone, nobody else is tied for the highest count.
    local topCount = selfCount;
    for _, entry in ipairs(entries) do
        if entry.count > topCount then topCount = entry.count; end;
    end

    for _, entry in ipairs(entries) do
        local desired = 0;
        if topCount > 0 then
            if entry.count == topCount then
                desired = GH_AGENDA_VALUE;
            elseif entry.count == 0 then
                desired = -GH_AGENDA_VALUE;
            end
        end
        ApplyAgendaValue(playerID, ai, entry.id, desired);
    end
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnStarBillyTurnStarted);
end
