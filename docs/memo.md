# 研究备忘录：三款知识库工具的权限模型、SOP 结构与 AI 问答

本备忘录面向「知识库与 SOP 工作台」的产品设计评审，结论先行：三款工具在 SOP 结构规范上高度趋同，真正的差异在权限继承与例外处理；三款产品的 AI 问答都声称引用来源并遵守页面权限，但「检索不到依据时怎么办」都没有硬约束，这正是自建助手需要补位的地方。

## 一、研究对象

本次研究 Notion、飞书知识库、Confluence Cloud 三款产品，只关注三件事：SOP 类文档按什么结构组织、权限如何分层与继承、AI 问答是否引用来源并遵守页面权限。事实来源限定为三款产品的官方帮助中心、官方模板库与官方产品文章，共登记 24 条来源，访问日期统一为 2026-12-14；不接入任何租户，不采集任何客户数据，也不对产品做压力或越权测试。

三款产品的定位并不相同。Notion 以页面与数据库为核心，团队空间承担部门边界，页面树是权限与内容共用的骨架；飞书知识库以知识空间和目录树组织企业文档，权限叠加在企业云文档策略之上；Confluence 用「空间—页面树」组织内容，另有一套独立于页面树的内容限制。这个差异决定了对比时不能只看「有没有某个功能」，还要看这项能力默认开还是默认关、例外由谁兜底、上限在哪里。

研究范围也明确排除了三类内容：一是价格与套餐细节，只在版本保留期限这类直接影响设计的点上引用套餐差异；二是客户端交互细节，如拖拽、快捷键；三是未公开的接口与内部实现，凡官方文档没写的，一律不写成结论。

选择这三款而不是其他产品，依据三条：企业内实际使用率高、公开发布过完整的权限说明、都提供基于站内内容的 AI 问答。三者恰好代表三种典型思路——页面即权限单元、空间即权限单元、内容限制独立于结构。覆盖这三种思路后再做取舍，比较不容易漏项。

## 二、做法

做法分四步：先定问题清单，再逐条取证，然后把事实落成结构化数据，最后用脚本自检覆盖度。

第一步，把研究拆成 8 组可核对的问题：容器层级（工作区、空间、目录）、页面与目录组织、权限分层、继承与例外、对外分享、版本与审批复审、检索与 AI 问答、台账与数据库视图。每组问题都要求能用「是 / 否 / 有条件」回答，避免写成产品介绍。

第二步，只认官方页面。帮助中心优先于产品文章，产品文章优先于模板库；第三方博客只用来定位官方链接，不作为事实依据。飞书帮助中心是单页应用，正文由浏览器渲染，直接抓取只能得到标题，因此对飞书的事实以官方页面的可见文本与结构化摘要为准，并在来源表中标注机构与访问日期，便于复核。

第三步，把事实落成数据而不是散文。权限矩阵按 3 工具 × 5 维度切成 15 格，每格必须写清四件事：判断（明确支持 / 支持但有约束 / 部分支持）、权限档位名称、要点、限制与坑，并附来源编号；SOP 结构写成 8 章，每章给出用途、应写明内容与一个虚构示例；问答机制按「是否引用来源」「是否遵守页面权限」两轴记录，同时保留机制说明与能力边界。

记录时特意保留「限制与坑」一列。官方文档往往把能力写在前面、把限制写在脚注里，只抄能力会得到一份看起来很美却落不了地的对比表。例如 Notion 的页面级授权与空间授权叠加时取更宽的一档，意味着「本意受限」的内容可能被上层授权放开；飞书的单页权限不能超出父级范围，跨部门临时协作要先放开父级；Confluence 的空间级编辑权限会覆盖单页设置。这些限制直接决定权限模块的验收用例，比功能清单更有价值。

第四步，用脚本把数据渲染成文档并自检。渲染命令生成权限对比、SOP 参考稿、SOP 示例、问答机制、来源登记、来源 CSV、可借鉴点共 8 个文件；自检命令断言章节数、15 格是否填满、来源编号能否解析、文档与数据是否逐字一致，并把每次结果写入检查日志。这样「文档里的结论」和「测试里的结论」来自同一套规则，改数据就必须重新渲染，避免文档悄悄过期。

四步走完，得到五点主要发现。其一，三款工具都是「上层容器 + 内容 + 内容限制」三层，但继承规则三家三样：Notion 子页面继承父页面、冲突时取最宽授权；飞书子页面默认继承父级协作者，且子级权限不能超出父级允许的范围；Confluence 查看限制向下继承、编辑限制不继承。其二，对外分享都是「能力具备、默认受控」，三款都保留管理员总开关，区别只在链接粒度与过期设置。其三，版本与审批能力都不弱，但都停留在内容层面，没有「SOP 到期复审、逾期自动失效」这类业务机制。其四，AI 问答三款都只检索用户有权访问的内容并给出来源链接，但都允许模型自身知识兜底，飞书还提供联网模式，这会突破企业知识边界。其五，Notion 数据库与 Confluence Databases 都能用「字段 + 视图」承载状态、负责人、复审日期，适合做台账，但不是审批流引擎。

权限档位的颗粒度也值得单独说。Notion 给出六档，把「改内容」与「改结构」分开；飞书收敛为管理、编辑、阅读三档，配合部门与用户组授权，日常运营成本最低；Confluence 把查看与编辑拆成两条独立限制，可以只收紧其中一条。档位越多说明能力越细，但也意味着说明成本与误配概率上升，本项目采用只读、评论、编辑、管理四档，是有意为之的折中。

## 三、可借鉴点

B1 三级容器。用「知识空间 → 目录节点 → 文档」替代扁平列表，目录节点带类型（制度 / SOP / 模板 / 台账）。三款工具都证明：分类一旦允许自由文本，半年后必然失控。映射到知识库与 SOP 工作台的目录模块，一期落地。

B2 模板与从模板创建。SOP 必须从模板库新建，模板自身有版本号，实例记录创建时的模板版本；模板升级不回溯改动已发布实例。Confluence 的空间模板与 Notion 的模板库都采用「复制后独立」的语义，这一点对本项目同样成立。

B3 版本历史与恢复。保存每次发布的全文快照与差异，支持对比与回滚。Notion 按套餐保留 7 天、30 天、90 天或无限期，说明保留策略必须可配置；本项目默认不少于 24 个月，并在合同里写清。

B4 可见继承与可编辑继承分离。这是本次研究最重要的结论：飞书要求子级不得超出父级范围，Confluence 明确查看限制继承、编辑限制不继承，两家都在防止「一次误操作把受限内容放开」。本项目应取「可见向下继承且子级不得超出父级」与「可编辑不自动下放」两条，写进权限模块的验收用例。

B5 对外分享的过期与总开关。分享链接默认关闭，开启必须设过期时间并记录访问日志，平台管理员保留全局禁用开关，关闭后既有链接立即失效。会员端只走站内受控视图，不直接暴露文档链接。

B6 AI 回答强制引用并遵守权限。检索前先按用户角色与 org_id 过滤，回答只引用过滤后的片段，引用附文档标题、版本号与定位；没有可用片段时明确拒答并给出提单入口。三款产品都做到了「引用」和「权限」，但没有一家把「无来源拒答」写成硬约束。

B7 数据库式台账。用字段建模状态、内容负责人、生效日期、下次复审日期、关联制度，用视图切出「待复审 / 已过期 / 按部门」。这让复审从人的记忆变成系统任务，也是三款工具都没有替我们完成的一步。

## 四、不适用点

X1 以页面为中心的通用协作模型。三款工具以页面树组织一切，权限是页面树上的例外；本项目以 SOP 条目为中心，需要审批流、生效与失效、复审周期、版本基线，这些在通用工具里只能靠约定，不能作为系统约束，照搬会把业务规则做丢。

X2 「空间即租户」的边界。本项目一个平台服务约 100 家会员企业，数据按 org_id 与 site_id 隔离，同时存在平台运营方视角；通用工具的工作区与空间模型没有「平台—会员企业」双层边界，直接照搬会让会员企业互相可见。

X3 境外 SaaS 的数据位置。Notion 与 Confluence 为境外托管服务，数据存储与模型调用在境外，与本项目「私有化部署在客户自有云账号、数据主权归客户」以及「不引入向境外发送数据的第三方 SDK」的约定冲突，只能借鉴模型与交互，不引入其服务；飞书虽为境内服务，仍属第三方托管，一期同样不纳入。

X4 引用模型自带知识与联网检索。三款产品在站内内容不足时会用模型自身知识补答，飞书还提供联网模式；本项目员工助手必须只依据站内 SOP 作答，无来源即拒答，因此检索与引用校验必须自建，不能复用产品行为。

## 五、公开来源

以下 24 条均为官方页面，访问日期统一为 2026-12-14，逐条登记见 docs/sources.csv；编号与权限矩阵、问答机制中的引用编号一一对应。

- N1｜Notion｜Sharing & permissions settings in Notion｜访问日期 2026-12-14｜https://www.notion.com/help/sharing-and-permissions
- N2｜Notion｜Intro to teamspaces in Notion｜访问日期 2026-12-14｜https://www.notion.com/help/intro-to-teamspaces
- N3｜Notion｜Search for pages & content in Notion｜访问日期 2026-12-14｜https://www.notion.com/help/search
- N4｜Notion｜Understanding how Q&A finds answers｜访问日期 2026-12-14｜https://www.notion.com/help/guides/understanding-how-q-and-a-finds-answers-can-help-you-get-better-results
- N5｜Notion｜Intro to databases in Notion｜访问日期 2026-12-14｜https://www.notion.com/help/intro-to-databases
- N6｜Notion｜Duplicate, delete & restore content in Notion｜访问日期 2026-12-14｜https://www.notion.com/help/duplicate-delete-and-restore-content
- N7｜Notion｜Notion 官方模板库｜访问日期 2026-12-14｜https://www.notion.com/templates
- F1｜飞书知识库｜快速了解知识库权限｜访问日期 2026-12-14｜https://www.feishu.cn/hc/zh-CN/articles/821998241087-快速了解知识库权限
- F2｜飞书知识库｜成员快速上手飞书知识库｜访问日期 2026-12-14｜https://www.feishu.cn/hc/zh-CN/articles/582922484818-成员快速上手飞书知识库
- F3｜飞书知识库｜用链接分享云文档｜访问日期 2026-12-14｜https://www.feishu.cn/hc/zh-CN/articles/360049067526-用链接分享云文档
- F4｜飞书知识库｜知识问答安全说明｜访问日期 2026-12-14｜https://www.feishu.cn/hc/zh-CN/articles/961189047591-知识问答安全说明
- F5｜飞书知识库｜飞书知识问答入门｜访问日期 2026-12-14｜https://www.feishu.cn/content/article/7594399781179395261
- F6｜飞书知识库｜使用我的文档库（知识库与云盘对比）｜访问日期 2026-12-14｜https://www.feishu.cn/hc/zh-CN/articles/918479526636-使用我的文档库
- F7｜飞书知识库｜对外分享知识库整体｜访问日期 2026-12-14｜https://www.feishu.cn/hc/zh-CN/articles/328843312369-对外分享知识库整体
- C1｜Confluence｜Confluence permissions structure｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/what-are-confluence-cloud-permissions-and-restrictions/
- C2｜Confluence｜Change who can find content and what they can do with it｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/add-or-remove-page-restrictions/
- C3｜Confluence｜Manage permissions at the space level｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/manage-permissions-on-the-space-level/
- C4｜Confluence｜Share content externally with public links｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/share-content-externally-with-public-links/
- C5｜Confluence｜Search for answers using Rovo｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/search-for-answers-using-atlassian-intelligence/
- C6｜Confluence｜Get started with Confluence databases｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/get-started-with-confluence-databases/
- C7｜Confluence｜Create a template｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/create-a-template/
- C8｜Confluence｜Use labels to organize your content｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/use-labels-to-organize-your-content/
- C9｜Confluence｜Request and manage approvals in Confluence｜访问日期 2026-12-14｜https://support.atlassian.com/confluence-cloud/docs/request-and-manage-approvals-in-confluence/
- N8｜Notion｜Assign custom database permissions｜访问日期 2026-12-14｜https://www.notion.com/help/guides/assign-custom-database-permissions
