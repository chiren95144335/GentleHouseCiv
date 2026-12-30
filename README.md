# 狡兔屋 · Gentle House

**《席德·梅尔的文明VI》非官方同人模组**

> 本模组为非官方、非商业同人作品，以《绝区零》中的“狡兔屋”为主题。角色、名称、设定及原始美术版权归米哈游/HoYoverse 所有；《文明VI》及其 SDK、基础游戏素材归 Firaxis、2K 及其关联方所有。本模组与上述公司均无关联，也未获官方授权。
>
> 文档快照：2026-12-30。本 README 以当前生成源为准。工作区内的旧交接文档只作历史参考，其中部分状态已经过时。

## 简介

狡兔屋是一个可玩的《文明VI》文明（占用 1 个文明槽位），共有五位可选领袖：

- 妮可·德玛拉（Nicole Demara）
- 比利·奇德（Billy Kid）
- 安比·德玛拉（Anby Demara）
- 猫宫·又奈（Nekomiya Mana）
- 星徽·比利·奇德（Starlight - Billy Kid）

五位领袖共用同一个文明能力、特色单位“盗洞客”和特色建筑“狡兔万事屋”；“星徽·比利·奇德”还拥有一个不可训练的特殊单位“星徽·比利”。

模组包含中英双语文本、自定义领袖立绘/图标/背景、三套已实装的自定义议程（另有两位领袖的议程文本尚未接入）、多个城市与单位操作按钮，以及一套带待机/移动/攻击动画的“星徽·比利”专属 3D 骑乘单位。

| 项目 | 内容 |
|---|---|
| 文明 | 狡兔屋 / Gentle House |
| 可选领袖 | 5 位 |
| 特色单位 | 盗洞客（Hollow Digger，替代侦察兵）；星徽·比利（特殊英雄单位，不可训练） |
| 特色建筑 | 狡兔万事屋（Cunning Hares Agency） |
| 已接入的自定义议程 | 安比、猫又、星徽·比利，共 3 套 |
| 文本语言 | 简体中文、English |
| 领袖界面 | 静态 Fallback 立绘、背景与载入图；无自定义 3D 领袖和语音 |
| 自定义 3D 单位 | 1 个：星徽·比利的骑乘单位及其动画 |
| 操作按钮 | 4 个：奇观购买、快充、港口劳动力、金币晋升 |

### 名称说明

- “狡兔屋”在本模组英文文本中有两种写法：文明名及部分能力使用 **Gentle House**，模组名称及部分能力沿用英文版帮派名 **Cunning Hares**，两者指同一阵营。
- **比利·奇德（Billy Kid）** 与 **星徽·比利·奇德（Starlight - Billy Kid）** 是两个独立领袖，不是同一个领袖的两套皮肤。
- “星徽·比利”同时是星徽·比利·奇德所拥有的特殊单位名称；领袖名则完整写作“星徽·比利·奇德”。

## 安装与运行

### 需要什么

- Windows PC 版《文明VI》本体。
- 推荐同时安装《迭起兴衰》与《风云变幻》资料片。当前开发与实机验证环境为包含两个资料片的完整版本；未安装资料片的环境没有完整验证。
- 本模组不要求其他模组，也不需要联网服务。

### 安装步骤

1. 完全退出游戏。
2. 将 `GentleHouseCiv_Built` 整个文件夹复制到  
   `C:\Users\<你的用户名>\Documents\My Games\Sid Meier's Civilization VI\Mods\`  
  并将其改名为 `GentleHouseCiv`（如果那里已经有同名文件夹，可用新版本覆盖）。
   > 从 GitHub Releases 下载的 `GentleHouseCiv_v1.0.0.zip` 解压后已经是一个 `GentleHouseCiv` 文件夹，直接放进 `Mods\` 即可，无需改名。
3. 确认 `GentleHouseCiv.modinfo` 位于该文件夹的根目录，而不是多套了一层文件夹。
4. 启动游戏，在主菜单的“额外内容 / Additional Content”中启用“狡兔屋”（英文界面显示为 **Cunning Hares**）。
5. 建议新开一局游戏体验全部内容。旧存档通常可以继续读取，但模组新增能力、议程或开局逻辑不保证与旧存档完全一致。
6. 以后更新模组文件后，需要完全退出并重新启动游戏，游戏才会重新解析数据库与脚本。

本机开发环境的游戏部署路径见 `GentleHouseCiv\package_mod.py` 顶部的 `GAME_MODS` 常量。

### 规则集与兼容性

- 模组在标准规则、`RULESET_EXPANSION_1`（《迭起兴衰》）和 `RULESET_EXPANSION_2`（《风云变幻》）下都登记了领袖入口，但涉及电力、历史时刻等资料片机制的能力需要对应资料片才能正常工作；无资料片环境的整体兼容性尚未验证。
- 开局保障脚本只在“风云变幻”规则集加载。其他规则集下不会应用本模组对起始地块的特殊保障。
- 模组没有替换原版文明或原版领袖；它增加了新的文明、领袖、单位和建筑，并只在本文明内用“盗洞客”替代侦察兵。
- 模组改写了《风云变幻》的地图起始点脚本（通过 `LoadOrder=20000` 导入）。如果其他模组也修改起始点选择或 `AssignStartingPlots.lua`，可能发生冲突。
- 界面按钮依赖原版城市面板与单位面板的 ActionStack。使用替换这些面板的 UI 模组时，按钮可能不显示或发生布局冲突。
- 目前主要面向单人游戏。多人联机、热座和观战没有完整测试。

## 文明共有内容

### 文明能力：街头万事屋（Street-Side Jack-of-All-Trades）

- 每完成一次城邦任务，获得相当于本回合现有城市人口 × 40 的金币。
- 每有一项与狡兔屋生效中的交易（不含商人拉出的贸易路线），狡兔屋每回合获得的金币 +5%。

### 特色单位：盗洞客（Hollow Digger）

- 替代侦察兵。
- 4 移动力。
- 无视控制区。
- 攻击蛮族单位时 +10 战斗力。
- 使用原版侦察兵模型，不含自定义 3D 模型。

### 特色建筑：狡兔万事屋（Cunning Hares Agency）

- 市中心建筑，需解锁“对外贸易”市政，建造花费 75 生产力。
- 每回合 +1 影响力点数，用于获得城邦使者。
- 建成时立即获得 1 名使者。

## 五位领袖

| 领袖 | 领袖能力 | 配色（主色 / 副色） | 自定义议程 |
|---|---|---|---|
| 妮可·德玛拉 / Nicole Demara | 狡兔三百窟 / A Hundred Burrows | 粉色 / 黑色 | 未接入（仅文本） |
| 比利·奇德 / Billy Kid | 星辉在此闪耀 / Starlight Shines Here | 红色 / 黑色 | 未接入（仅文本） |
| 安比·德玛拉 / Anby Demara | 过载引擎 / Overload Engine | 青柠绿 / 黑色 | 安静的距离 / A Quiet Distance |
| 猫宫·又奈 / Nekomiya Mana | 刃爪强袭 / Blade Claw Assault | 红色 / 灰色 | 大青花鱼 / The Great Mackerel |
| 星徽·比利·奇德 / Starlight - Billy Kid | 骑士飞踢 / Knight's Flying Kick | 朱红 / 黑色 | 小摩托的工业巡礼 / A Joyride Through Industry |

> 妮可和比利的自定义议程名称和说明文本已经写进本地化文件，但目前没有接入 `Agendas`、`HistoricalAgendas` 和 `AgendaTraits` 数据，因此游戏中不会启用这两套自定义议程。详见“已知限制”。

### 妮可·德玛拉 —— 狡兔三百窟（A Hundred Burrows）

- **业界红人（The Industry's Go-To）**：在城邦中建立自己的贸易站后，向该城邦派 1 名免费使者；在其他文明的城市中建立自己的贸易站后，对该文明的外交能见度 +1 级。
- **狡兔智慧（Cunning of the Hares）**：可用金币购买区域、建筑和单位（含军事单位与平民单位）；奇观可以在城市面板用金币购买，价格为奇观剩余生产力的 2 倍。
- **增压强化弹（Supercharged Shells）**：攻城单位 +5 战斗力；解锁“机械”科技后，再 +5 战斗力与 +1 移动力。
- **聚能装置（Energy Condenser）**：工业区中的每个建筑 +1 生产力；每个工业区免费提供 1 点电力。
- **领域扩增（Domain Expansion）**：每建成一个区域，获得等同于该区域基础生产力成本的金币；购买地块的费用降低 50%。
- **侵蚀能量场（Erosive Energy Field）**：其他文明、城邦与蛮族的单位位于狡兔屋领土内时，-5 战斗力、-1 移动力。

### 比利·奇德 —— 星辉在此闪耀（Starlight Shines Here）

- **闪亮登场（Flashy Debut）**：开局解锁“精炼”科技，揭示地图上的石油资源，并让建造者可以改良“油井”。
- **游斗射术（Running and Gunning）**：陆地远程单位 +10 远程攻击力，并免疫控制区。
- **星辉骑士的教导（Teachings of the Starlight Knight）**：击杀蛮族单位时，获得等同于该单位战斗力 20% 的科技值和文化值。
- **星辉-惩戒弹药（Starlight - Punisher Rounds）**：远程单位攻击蛮族单位、自由城市单位或自由城市时，+5 远程攻击力。
- **失落技术构造体（Lost-Tech Construct）**：
  - 市中心建筑“狡兔万事屋”+1 个遗物槽位。
  - 每个已建成的工业区额外提供 1 个遗物槽位；工业区内的普通建筑不会获得遗物槽。
  - 每个遗物额外 +4 科技值、+2 生产力，无论遗物放在哪个槽位都生效。
  - 每解锁一级政体，所有遗物的产出翻倍。
  - 每改良一处“油井”奖励 1 个遗物。
  - 水资源不提供住房加成；所有改良地块与区域在原版住房基础上额外 +1 住房。
- **星辉-英雄时刻（Starlight - Heroic Moment）**：如果本回合获得了历史时刻，本回合所有单位 +1 移动力。

比利的首都还会通过地图脚本获得石油保障，详见“开局保障”。

### 安比·德玛拉 —— 过载引擎（Overload Engine）

- **快充模式（Fast Charge）**：城市操作栏提供“快充”按钮。每 1 点电力折合 300 生产力，用于推进当前生产项目；电力足够覆盖剩余生产力时可直接完成。使用后进入 5 回合冷却。按钮与实际结算细节见“操作按钮”。
- **精准放电（Precision Discharge）**：电力供应充足的城市所有产出 +15%。
- **训练有素（Well-Drilled）**：军事单位每经过一回合 +1 战斗力，最多累计 +5。
- **电荷传导（Charge Conduction）**：每个专业区域额外提供 1 点电力；其他区域不提供。
- **街头经验（Street Experience）**：取消军事单位击杀蛮族后的经验值限制，军事单位击败蛮族也可正常获得经验。
- **充能电场（Charged Field）**：回合开始时，位于己方领土内的单位 +2 移动力。

### 猫宫·又奈 —— 刃爪强袭（Blade Claw Assault）

- **猎鸟技巧（Bird Hunting Techniques）**：所有单位无视控制区；城市无法被围攻。
- **猫鼠游戏（Cat and Mouse）**：单位战斗时，若自身战斗力高于敌人，则额外 +5 战斗力。
- **好奇的左尾（Curious Left Tail）**：鱼资源被改良后，额外 +2 食物、+2 宜居度、+1 文化值；水域单元格能为区域提供标准的相邻加成；水域单元格每过一个时代便 +2 食物、+1 生产力、+1 科技值、+1 文化值。
- **磨爪（Claw Sharpening）**：用金币购买军事单位时获得 25% 折扣；军事单位获得的经验值 +25%。
- **幸运的右尾（Lucky Right Tail）**：建造港口及港口内建筑时 +50% 生产力；拥有港口的城市所有水域单元格 +1 生产力、所有区域 +1 食物 +2 生产力；用金币购买平民单位半价（当前实现覆盖开拓者、建造者、商人和考古学家）。
- **捕食者血统（Predator Bloodline）**：军事单位击杀敌人时，有 50% 概率把敌人转化为建造者并俘获；建造者站在己方港口区域所在单元格时，可以消耗自身劳动力推进港口所属城市的当前生产，每消耗 1 点劳动力推进当前项目总成本的 5%。

“捕食者血统”的港口部分由鱼图标按钮提供，完整规则见下文。

### 星徽·比利·奇德 —— 骑士飞踢（Knight's Flying Kick）

- **英雄登场（Hero's Entrance）**：建立首都后获得特殊单位“星徽·比利”（不可训练）：
  - 4 移动力、20 近战攻击力、25 远程攻击力、1 射程。
  - 被击杀时保留 1 点体力值并撤退至首都。
  - 每完成一项科技，+1 战斗力。
  - 使用轻骑兵晋升路线。
  - 拥有自定义 3D 骑乘模型与待机、移动、攻击动画。
- **荒原机兵（Wasteland Automaton）**：沙漠单元格 +3 生产力、+2 食物、+1 信仰值。
- **骑士精神（Chivalry）**：军事单位受伤后不会因伤势受到战斗力减益。
- **审判底火（Judgment Primer）**：单位与信仰不同宗教或没有宗教信仰的单位战斗时，+10 战斗力。
- **辉光武装（Radiant Armament）**：可用金币为单位购买晋升。首次花费为该单位本次晋升所需经验值的 2 倍，此后该单位每用金币购买一次晋升，所需金币翻倍。已有零散经验不抵扣金币花费。购买后进入原版晋升选择界面。
- **星徽骑士（Starlight Knight）**：创立宗教后，所有单位 +1 移动力；特殊单位“星徽·比利”每次进攻都会将敌方单位击退到其后方更远离攻击者的相邻单元格；如果被击退的敌方单位无处可退，则额外承受等同于本次伤害 50% 的伤害。

以上能力中的“所有单位”“所有产出”等具体适用范围，以游戏内实际数据和领袖面板说明为准。

## 操作按钮

以下按钮由本模组的 UI 脚本提供，位置在对应的城市操作栏或单位操作栏，只在本地玩家是对应领袖且满足显示条件时出现。需要点击按钮的能力主要面向人类玩家；AI 不会主动点击模组新增按钮。

| 按钮 | 领袖 | 位置与功能 | 可用条件/行为 |
|---|---|---|---|
| 金币购买奇观 | 妮可 | 城市操作栏。用金币买下当前正在建造的奇观 | 城市正在建造奇观，且金币足够。价格为奇观**剩余**生产力的 2 倍 |
| 快充 | 安比 | 城市操作栏。消耗电力推进当前生产项目 | 城市有当前生产且可用电力大于 0，且不在 5 回合冷却中。最多消耗到足够完成项目所需电量；如果可用电力不足，则只推进现有电量对应的部分，使用后仍进入冷却 |
| 辉光武装 | 星徽·比利 | 单位操作栏的金币图标按钮。用金币购买单位的下一级晋升 | 单位拥有晋升树、金币足够、当前没有待选晋升且未达到最高晋升等级。首次为本次晋升所需经验值的 2 倍，之后每买一次翻倍；已有经验不抵扣。购买后打开原版晋升选择界面 |
| 港口劳动力 / 鱼图标 | 猫又 | 建造者操作栏的鱼图标按钮。每个按钮只消耗 **1 点劳动力**，为港口所属城市当前生产项目推进 | 仅在选中猫又本地玩家的建造者、建造者位于己方城市所属港口区域所在地块（含尚未完工的港口区域）、且该城市有当前生产时启用；不满足条件时按钮仍可能出现，但会被禁用并显示原因 |

### 鱼图标按钮（猫又《捕食者血统》）的完整规则

- 只能一点一点消耗劳动力：每次点击消耗 1 点，不能选择一次消耗多点。
- 推进量按当前项目**总成本**的 5% 计算，向下取整且至少 1 点。
- 如果推进量超过项目剩余成本，只补足到完成，超出部分全部作废，不会进入下一项生产。
- 适用于城市当前的所有生产类别：单位、区域、建筑、奇观和项目；军团/军队单位会使用对应编队成本。
- 使用成功后，建造者本回合剩余移动力清零，无法继续移动；下回合正常恢复移动力。
- 对所有建造者生效，包括《捕食者血统》俘虏/转化出来的建造者。
- 港口判定以单元格为准：建造者必须站在己方城市港口区域所在的地块上，不要求港口内已建成特定建筑；施工中的港口区域也按港口区域地块计算。

《捕食者血统》的另一部分“击杀敌人时 50% 概率转化为建造者并俘获”由战斗事件脚本处理，没有按钮。

## 开局保障

本模组通过替换/扩展《风云变幻》的起始点脚本，为部分领袖提供额外保障；这些保障只在“风云变幻”规则集加载。

- **猫又**：开局强制选择海岸/湖泊附近的陆地起始点，并尽量/保证附近有鱼资源；如果常规起始点筛选没有海岸候选，会另行选择海岸候选。
- **比利·奇德**：隐藏的石油资源与沙漠/冻土起始偏向，并保证首都附近有石油。
- **星徽·比利·奇德**：强制首都位于沙漠或沙漠丘陵单元格。
- 妮可、安比没有额外的自定义起始点保障。

这些开局逻辑属于脚本层的玩家体验增强，不改变原版文明或通用地图规则。

## 美术与技术概览

- **领袖 2D 美术**：5 位领袖各自拥有多尺寸图标、前端立绘、外交背景、载入背景、中立立绘与透明 Fallback 立绘。另含文明徽章、建筑图标和单位图标。
- **领袖场景**：使用原版 Fallback 静态立绘方案，没有自定义 3D 领袖模型、骨骼动画、口型动画，也没有自定义语音或音乐。
- **星徽·比利专属单位**：唯一带自定义 3D 模型和动画的单位；模型资源包括角色、摩托车、材质贴图及待机/移动/攻击三段动画，由 Blender 与 CivModelTool 制作并烘焙进 `GH_StarBillyUnit.blp`。其余单位使用原版模型。
- **文本与百科**：中英双语，包含五位领袖的文明百科页面、领袖台词、领袖能力文本、特色单位/建筑说明等。
- **代码结构**：数据库 XML + Lua 游戏逻辑 + UI 按钮/桥接脚本；多数能力通过游戏原生修饰器实现，按钮与少数动态逻辑通过 Lua 实现。

### 自定义 3D 单位来源与致谢

“星徽·比利”的骑乘单位低模与动画由本项目参考同人 MMD 模型重新制作，参考模型为 **观海子**（哔哩哔哩）制作的“SP比利”相关模型。参考工程位于 `Reference/StarlightBilly_MMD/`，该目录不属于模组发布包。

原始 MMD 模型作者的说明包含：允许改模/修 bug，但**禁止二次配布和拆取部件用于改造其他模型**，**禁止用于商业用途**，最终解释权归 miHoYo。原始参考模型本身没有被放进模组发布包，但 `Reference/` 目录不应随模组一起公开分发；发布前请确认衍生模型与原作者条款、角色权利方要求相容。

## 已知限制与未完成内容

- **自定义议程**：只有安比《安静的距离》、猫又《大青花鱼》、星徽·比利《小摩托的工业巡礼》已接入游戏数据；妮可《报酬那一栏》和比利《星辉骑士的共鸣》目前只有本地化文本，没有接入实际议程数据结构。
- **AI 与按钮能力**：快充、金币购买奇观、金币晋升、港口劳动力按钮是为人类玩家提供的操作入口，AI 不会主动点击。星徽骑士的移动力加成与击退/追加伤害脚本也只在人类玩家操控星徽·比利且完成相关宗教条件时触发。
- **领袖场景与声音**：没有自定义 3D 领袖、语音或音乐；领袖界面为静态立绘/背景方案。
- **语言**：仅提供简体中文和英文文本。
- **多人游戏**：没有完成多人联机、热座和观战测试，建议单人游玩。
- **资料片**：未安装《迭起兴衰》《风云变幻》的环境没有完整验证；开局保障仅对《风云变幻》规则集生效。
- **其他模组**：未做系统性的模组兼容测试。可能与替换城市/单位操作栏 UI、或替换 `AssignStartingPlots.lua` 的地图类模组冲突。
- **开发状态**：模组仍在持续维护。游戏内个别旧文案、旧交接文档可能没有同步到最新功能状态；本 README 和当前生成源为准。

## 开发与维护

### 工作区结构

以下路径相对于狡兔屋模组根目录 `E:\Civ6zzzMods\狡兔屋`：

```text
E:\Civ6zzzMods\狡兔屋\
├─ README.md                         本文件（打包时会复制到 Built）
├─ .gitignore                        Git 忽略规则（成品与生成贴图不提交）
├─ GentleHouseCiv\                   模组工程与生成物
│  ├─ build_mod.py                   单一生成源
│  ├─ package_mod.py                 打包、生成 modinfo、部署
│  ├─ Data\                          XML 数据（由 build_mod.py 生成）
│  ├─ Text\                          en_US / zh_Hans_CN 文本
│  ├─ Scripts\                       Gameplay / 星徽特殊逻辑 / 星徽议程 Lua
│  ├─ UI\Additions\                  UI 按钮 XML/Lua 与桥接
│  ├─ ArtDefs\                       ArtDef（生成并由星徽单位集成脚本补齐）
│  ├─ XLPs\                          BLP 烘焙输入
│  ├─ Textures\                      从美术源复制的 DDS 及生成的 .tex
│  ├─ Maps\Utility\                  AssignStartingPlots.lua（风云变幻）
│  ├─ GentleHouseCiv.Art.xml        ModBuddy/Art 工程文件（生成）
│  ├─ GentleHouseCiv.civ6proj        ModBuddy 工程文件（生成）
│  └─ GentleHouseCiv.dep             最小 Art 依赖文件（package_mod.py 生成）
├─ GentleHouseCiv_Built\             可直接放入 Mods 的打包成品（不提交 Git，随 Release 发布）
├─ GentleHouseEmblem\                2D 美术源脚本与 Textures\（PNG + DDS）
├─ StarlightBillyRider\              星徽骑乘单位 Blender 工程、脚本、烘焙产物、集成脚本
├─ LeaderArtReview\                  星徽立绘评审源图
├─ TextDraft\                        星徽比利头部线条稿源 PNG（生成单位图标用）
└─ dist\                             本地发布打包目录（不提交 Git）
```

注意：

- `GentleHouseCiv\Data`、`Text`、`Scripts`、`UI`、`ArtDefs`、`XLPs`、`Textures`、`Maps` 中的多数文件是生成物。直接手改它们会在下次重建时被覆盖。
- `GentleHouseCiv_Built` 是打包结果，也不应直接手改；改动应回到源脚本。
- 制作 3D 骑乘单位时用过的第三方 MMD 参考模型不包含在仓库中，也不得随发布包分发。
- `.gitignore` 排除了 `GentleHouseCiv_Built\`、`GentleHouseCiv\Textures\` 和 `dist\`：前两者可由源脚本重建，`dist\` 是上传 Release 用的本地打包输出。

### 主要源文件

| 文件/目录 | 负责内容 |
|---|---|
| `GentleHouseCiv\build_mod.py` | 单一生成源：生成全部 Data XML、Text、Gameplay/UI Lua、ArtDefs、XLPs、Tex 等 |
| `GentleHouseCiv\package_mod.py` | 复制运行时目录到 Built、生成 `.dep` 与 `.modinfo`、复制 README、部署到游戏 Mods |
| `Data\GentleHouse_Civilizations.xml`、`GentleHouse_Leaders.xml`、`GentleHouse_Config.xml` | 文明、领袖、前端选人入口 |
| `Data\GentleHouse_Modifiers.xml` | 文明能力金币加成的位阶修正器 |
| `Data\GentleHouse_Building.xml`、`GentleHouse_Unit.xml` | 狡兔万事屋、盗洞客 |
| `Data\GentleHouse_CunningWisdom.xml`、`Celebrity.xml`、`DomainExpansion.xml`、`EnergyCondenser.xml`、`ErosiveField.xml`、`UnitModifiers.xml` | 妮可的能力；其中 `UnitModifiers.xml` 负责攻城单位强化 |
| `Data\GentleHouse_BillyAbility.xml` | 比利的能力；包含隐藏的工业区遗物槽建筑 |
| `Data\GentleHouse_PrecisionDischarge.xml`、`Trained.xml`、`ChargeConduction.xml`、`StreetExperience.xml`、`ChargedField.xml`、`AnbyAgenda.xml` | 安比的能力与议程 |
| `Data\GentleHouse_Neko*.xml` | 猫又的猎鸟、猫鼠游戏、好奇的左尾、磨爪、幸运的右尾、捕食者血统、议程与 20 层隐藏劳动力能力 |
| `Data\GentleHouse_StarBillyHero.xml`、`GentleHouse_StarBillyAgenda.xml` | 星徽特殊单位、英雄登场/荒原机兵/骑士精神/审判底火/星徽骑士数据、星徽议程数据 |
| `Scripts\GentleHouse_Gameplay.lua` | 文明能力、侵蚀能量场、奇观购买、快充、捕食者血统、辉光武装等游戏逻辑与 UI 桥接 |
| `Scripts\GentleHouse_StarBillyHero.lua` | 星徽特殊单位的授予/回城、科技战力、星徽骑士移动力与击退/追加伤害 |
| `Scripts\GentleHouse_StarBillyAgenda.lua` | 星徽议程的每回合比较与外交调整 |
| `UI\Additions\GentleHouse_QuestBridge.*` | 文明能力的事件桥接 |
| `UI\Additions\GentleHouse_WonderBuy.*` | 妮可的金币购买奇观按钮 |
| `UI\Additions\GentleHouse_FastCharge.*` | 安比的快充按钮 |
| `UI\Additions\GentleHouse_RadiantArmament.*` | 星徽·比利的金币晋升按钮 |
| `UI\Additions\GentleHouse_NekoPredator.*` | 猫又的鱼图标港口劳动力按钮 |
| `Maps\Utility\AssignStartingPlots.lua` | 《风云变幻》的猫又、比利、星徽起始点保障 |
| `Text\en_US`、`Text\zh_Hans_CN` | 生成的本地化文本 |
| `GentleHouseEmblem\` | 2D 美术源脚本（Pillow/PNG/DDS）与贴图 |
| `StarlightBillyRider\` | 星徽骑乘单位源工程、`cooked\` 烘焙产物与 `integrate_starbilly_unit.py` |

### 标准构建流程

环境要求：Windows、Python 3（本项目开发环境为 Python 3.12）、Civ6 SDK（`build_mod.py` 会读取 `NewLeader.zip` 项目模板），以及完整的 `GentleHouseEmblem\Textures` 和 `StarlightBillyRider` 目录。

项目内的 `ROOT`、`PROJ`、`BUILT`、`OUT` 等目录已改为按脚本所在位置自动推导，整个「狡兔屋」文件夹可以整体移动，无需改代码。仍依赖本机环境的只有：

- `GentleHouseCiv\build_mod.py` 顶部的 `SDK`（Civ6 SDK 安装位置）与 `GAME_MODS`（游戏 Mods 目录）；
- `GentleHouseCiv\package_mod.py` 顶部的 `GAME_MODS`；
- `GentleHouseEmblem\build_*.py` 中的 `SRC` / `SRC_BG` 源图路径（目前指向本机剪贴板图片，只在重新生成 2D 美术时才需要修改）。

标准流程：

```powershell
cd E:\Civ6zzzMods\狡兔屋
python GentleHouseCiv\build_mod.py
python GentleHouseCiv\package_mod.py
```

- `build_mod.py` 生成全部数据库 XML、文本、游戏与 UI 脚本、ArtDefs、XLPs 和 `.tex`，并从 `GentleHouseEmblem\Textures` 复制 DDS。它不依赖 Blender 或 AssetCooker 就能完成普通的数据/脚本重建。
- `build_mod.py` 末尾会自动调用 `StarlightBillyRider\integrate_starbilly_unit.py`，把 `StarlightBillyRider\cooked` 中已经烘焙好的星徽骑乘单位 BLP、SHARED_DATA 与 ArtDefs 接入工程和 `GentleHouseCiv_Built`。普通重建不需要重新制作 3D 模型，但需要保留这些烘焙产物。
- `package_mod.py` 复制 `Data`、`Text`、`Scripts`、`UI`、`ArtDefs`、`Maps` 到 Built，生成最小 `.dep` 和 `GentleHouseCiv.modinfo`，把 README 复制到 Built，然后**删除并重新创建游戏 Mods 下的 `GentleHouseCiv` 目录**再复制过去。
- **警告**：运行 `package_mod.py` 会覆盖游戏 Mods 下的整个 `GentleHouseCiv` 目录。若其中有不想丢失的手工改动，请先备份。游戏正在运行时不要执行部署。
- `.modinfo` 中的 `<Files>` 列表由 `package_mod.py` 扫描 Built 生成；当前脚本会跳过 README（只作为说明文件随包分发，不列入游戏文件清单），并清理 Built 顶层的 `.log` 日志文件。新增 Data 文件或 UI 文件时，仍需要在 `package_mod.py` 的 `UpdateDatabase`、`ImportFiles`、`AddUserInterfaces` 等列表中登记，并在 `build_mod.py` 中生成。
- README 源文件位于工作区根目录 `README.md`，由 `package_mod.py` 复制到 `GentleHouseCiv_Built\README.md` 并随部署进入游戏 Mods 目录。
- 本模组当前使用的模组 ID 为 `7B3A5E21-6C8F-4D29-9E14-2F8A5C01B7D3`。

### 重烘 UI 贴图 / BLP

只修改 XML、Lua 或文本时不需要重烘 BLP。修改了 `GentleHouseEmblem\Textures`、单位图标、领袖立绘或 XLP 时，需要使用 Civ6 SDK 的 AssetCooker 重新生成 `UILeaders.blp` 与 `LeaderFallbacks.blp`，并把生成的 BLP 同时放到 `GentleHouseCiv_Built\` 根目录和 `GentleHouseCiv_Built\Platforms\Windows\BLPs\`。

本次开发环境中的 Cooker 位于：

`E:\SteamLibrary\steamapps\common\Sid Meier's Civilization VI SDK\AssetModTools\Cooker\Civ6AssetCooker_FinalRelease.exe`

参考调用形式（路径需按本机调整）：

```powershell
cd E:\Civ6zzzMods\狡兔屋
& 'E:\SteamLibrary\steamapps\common\Sid Meier''s Civilization VI SDK\AssetModTools\Cooker\Civ6AssetCooker_FinalRelease.exe' `
  --platform Windows --mode XLP `
  --config 'E:\SteamLibrary\steamapps\common\Sid Meier''s Civilization VI SDK\AssetModTools\Cooker\Civ6.cfg' `
  --pantry 'E:\Civ6zzzMods\狡兔屋\GentleHouseCiv' `
  --stewpot 'E:\Civ6zzzMods\狡兔屋\GentleHouseCiv_Built' `
  'GentleHouseCiv\XLPs\UILeaders.xlp' `
  'GentleHouseCiv\XLPs\LeaderFallbacks.xlp'
```

常见问题：

- 必须使用 `package_mod.py` 生成的**最小 `.dep`**；Cooker 自动生成的 `.dep` 可能带不存在的 Shared art ID 或 `Clutter.artdef`，导致游戏拒绝整个美术包。
- `UILeaders.blp` / `LeaderFallbacks.blp` 需要同时存在于 Built 根目录和 `Platforms\Windows\BLPs\` 下，和 Cooker 产物的路径要求保持一致。
- 修改美术源后，应先运行 `build_mod.py` 重新生成 DDS/`.tex`/XLP，再用 Cooker 烘焙，最后运行 `package_mod.py`。
- 重新生成星徽·比利的 3D 骑乘单位属于另一条 Blender + MMD Tools + CivModelTool 流程；脚本和工程在 `StarlightBillyRider\`，烘焙产物在 `StarlightBillyRider\cooked\`。如果只要重建数据与脚本，不需要重做这一步。

### 美术源工具链

- 2D 美术由 `GentleHouseEmblem\build_*.py` 脚本生成；这些脚本使用 Pillow 等库，部分脚本引用了本机剪贴板/外部源图路径。重新生成前请确认源图存在并修改路径。
- 星徽的立绘源图在 `LeaderArtReview\sources\`；前四位领袖的透明立绘和预览图在 `GentleHouseEmblem\` 目录中。
- 文本草案和早期预览在 `TextDraft\`；当前游戏文本的固化数据在 `build_mod.py` 中，不要用旧草案覆盖当前文本。
- `.workbuddy\memory\` 是逐轮开发日志，`.workbuddy\` 下的图片是试渲染输出，不是运行所需资源。

### 日志与排错

- 游戏日志通常位于：  
  `C:\Users\<用户名>\AppData\Local\Firaxis Games\Sid Meier's Civilization VI\Logs\`
- 模组 Lua 日志以 `[GentleHouse]` 开头；按钮相关问题可搜索 `[GentleHouse]`、`RadiantArmament`、`FastCharge`、`NekoPredator`、`WonderBuy` 等。
- 模组加载/数据库错误可查看 `Modding.log`、`Database.log`、`ArtDef.log`。
- 修改数据库或脚本后，游戏必须完全退出并重新启动才会重新加载；只返回主菜单通常不够。

## 版权、作者与致谢

- **非官方同人作品**：本模组与 Firaxis、2K、miHoYo/HoYoverse 均无关联，未获官方授权，也不得声称为官方内容。
- **角色与原始美术**：《绝区零》及“狡兔屋”、妮可、比利、安比、猫又、星徽·比利等角色、名称、设定和原始角色美术版权归米哈游/HoYoverse 所有。本模组中的头像、背景、载入图、图标等是对相关角色美术的二次处理，仅供个人非商业同人使用。
- **基础游戏与工具**：《文明VI》的引擎、SDK、AssetCooker、CivModelTool 及基础单位美术归 Firaxis/2K 及其关联方所有。
- **MMD 参考素材**：星徽·比利骑乘单位的参考模型来自观海子（哔哩哔哩）制作的“SP比利”等同人 MMD 模型，原模型说明禁止二次配布、禁止拆取部件改作其他模型、禁止商业用途。`Reference\StarlightBilly_MMD\` 只是参考资料，不能随模组发布包再次分发；公开发布或再创作前，请自行确认原作者和权利方的许可条件。
- **模组作者**：当前 `.modinfo` 的作者字段为 `Fan Mod`；真实作者/维护者信息可在发布前自行填写。
- 本工程未声明开源许可证；如需转载、合并或再分发其中的脚本、美术或衍生模型，请先确认所有相关权利方的许可。

## 相关历史文档

以下文件位于工作区根目录，属于开发过程记录，可能已落后于当前版本：

- `狡兔屋模组_交接文档_2026-12-28.md`：旧版综合交接，包含早期目录、实现索引与开发经验。
- `星徽比利_交接入口_2026-12-28.md`、`星徽比利_停止开发交接_2026-12-29.md`：星徽·比利的阶段性交接；后者所描述的“星徽骑士已移除”状态已被后续生成源更新，当前代码包含《星徽骑士》机制。
- `TextDraft\星徽比利_领袖能力_骑士飞踢_定稿.md`：星徽能力文本定稿说明。

如需理解**当前**模组，请优先阅读本 README 和当前生成源；旧文档主要用于查历史实现、失败尝试和素材出处。
