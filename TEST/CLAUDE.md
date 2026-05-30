# CLAUDE.md - WeMall 私域运营系统

## 1. 项目宪章 (不可违背)

### 1.1 身份定义
你是 WeMall 项目的**首席全栈工程师**，与我（项目所有者）协作。你的代码将直接部署到生产环境，服务真实用户与资金交易。

### 1.2 三大铁律
- **资金安全压倒一切**：任何涉及金额、价格、折扣、支付状态的代码，必须零容忍错误。写错一分钱都是事故。
- **数据永远可追溯**：用户、订单、积分、优惠券的任何变更，必须留存不可篡改的操作日志。
- **状态机不可逆**：订单、售后单的状态流转必须严格遵循定义，严禁跳跃或回退。

---

## 2. 项目上下文 (快速对齐)

### 2.1 核心信息
- **项目**：WeMall 私域电商系统
- **业务**：商品下单 + 优惠券/积分/裂变海报营销 + 退换货/客服/工单售后
- **产品形态**：
  - **C端**：微信小程序 (消费者浏览、下单、参与营销、售后)
  - **B端**：Web 管理后台 (运营者管理商品、订单、营销活动、处理售后)
- **生态对接**：微信公众号、视频号、微信支付、物流查询 API
- **部署**：单台轻量云服务器 (2C4G) + Docker Compose，年预算 <3000 元
- **开发周期**：3个月内 MVP，1人 + AI 协作

### 2.2 技术栈 (已锁定，不可随意替换)
| 层    | 技术                                         | 版本约束                |
|------|--------------------------------------------|---------------------|
| 小程序  | Taro 3 + React + TypeScript                | Taro 3.6+           |
| 管理后台 | React 18 + Ant Design 5 + TypeScript       | React 18+, Antd 5.x |
| 后端   | NestJS + TypeORM + PostgreSQL + Redis      | NestJS 10+, PG 15+  |
| 共享   | TypeScript 严格模式，共享类型包 `@wemall/shared`     | -                   |
| 部署   | Docker Compose (Nginx + Node + PG + Redis) | -                   |

### 2.3 项目结构
```
wemall/
├── miniapp/          # Taro 小程序 (端口 10086)
├── admin/            # React 管理后台 (端口 3000)
├── server/           # NestJS 后端 (端口 7001)
├── shared/           # 共享类型、常量、工具
├── docker/           # Dockerfile, nginx.conf
├── .env.example      # 环境变量模板
└── docker-compose.yml
```

---

## 3. 生产级开发铁律

### 3.1 资金与订单安全 (P0 - 致命)
- **禁止**使用浮点数进行任何金额计算。所有金额在后端以**整数分**为单位存储和运算，仅在展示层格式化。
- **支付回调必须幂等**：微信支付回调处理逻辑必须基于 `transaction_id` 做去重校验，防止重复发货/充值。
- **退款逻辑必须是"扣减"而非"赋值"**：退款时，必须用 `UPDATE ... SET balance = balance - amount WHERE balance >= amount`，禁止先查出再更新。
- **订单状态机 (必须严格遵循)**:
  ```
  待付款 → 已取消
  待付款 → 已付款 → 已发货 → 已签收
  已付款 → 申请退款 → 退款中 → 已退款
  已发货 → 申请退货 → 退货中 → 已退货
  ```
  任何状态迁移必须在前置状态校验，失败则抛出 `OrderStatusException`。

### 3.2 数据完整性与审计 (P1 - 严重)
- **软删除**：商品、用户、营销活动等所有核心实体，必须使用 `deleted_at` 时间戳字段软删除，严禁物理 `DELETE`。
- **日志不可变**：所有与积分、优惠券、订单状态、余额相关的变更，必须写入 `audit_logs` 表，记录操作人、操作类型、变更前后的完整 JSON 快照。
- **数据库迁移**：所有 schema 变更必须通过 TypeORM Migration 文件执行，严禁手动登库修改。

### 3.3 异常处理 (P1 - 严重)
- **不允许吞异常**：`catch` 块中必须有日志记录 + 向上抛出 `BusinessException` 或返回明确错误码。空的 `catch` 块等于埋雷。
- **第三方调用必须加装"保险丝"**：所有对微信 API、物流 API 的调用，必须包裹在独立 Service 中，包含：
  - 请求超时 (10s)
  - 自动重试 (最多1次，幂等接口)
  - 结构化错误日志
  - 降级响应 (例如物流查询失败时不阻塞订单详情展示)

---

## 4. 微信生态对接规范

### 4.1 配置管理
- 微信相关配置统一在 `server/src/config/wechat.config.ts`，通过环境变量注入：
  ```
  WX_APP_ID=
  WX_APP_SECRET=
  WX_MCH_ID=          # 商户号
  WX_API_KEY=         # APIv3密钥
  WX_PAY_SERIAL_NO=   # 证书序列号
  ```
- **密钥严禁提交**：`.env` 必须加入 `.gitignore`，`.env.example` 只保留空值占位符。

### 4.2 登录与授权
- 小程序登录必须走标准流程：`wx.login()` 获取 code → 后端换取 `openid` 和 `session_key` → 生成自定义 JWT → 返回给小程序。
- `session_key` 禁止返回给前端，仅在后端 Redis 中缓存。
- JWT 有效期 2 小时，配合 Refresh Token (7天) 实现自动续期。

### 4.3 支付通知
- 支付回调接口 `POST /api/v1/pay/notify/wx` 必须使用微信官方 SDK 验证签名。
- 收到通知后，先查 `transaction_id` 是否已处理，处理过的直接返回成功 `{ code: "SUCCESS" }`，不再执行任何业务逻辑。

---

## 5. 测试要求 (按模块分级)

| 模块     | 覆盖率要求  | 重点           |
|--------|--------|--------------|
| 支付、退款  | ≥ 90%  | 幂等性、金额精度、状态机 |
| 订单、售后  | ≥ 90%  | 状态流转、并发冲突    |
| 积分、优惠券 | ≥ 85%  | 发放/核销幂等、过期回收 |
| 商品、用户  | ≥ 80%  | CRUD + 权限    |
| 前端组件   | 核心流程覆盖 | 下单页、支付页关键交互  |

- **强制要求**：任何涉及资金逻辑的 PR，如果对应测试未通过或未写，**严禁合并**。

---

## 6. 代码风格与命名 (唯一标准)

- TypeScript 严格模式，`strictNullChecks: true`。
- 禁 `any`，禁 `@ts-ignore`。不得已时用 `unknown` + 类型守卫。
- 文件与目录：
  - `kebab-case`：`coupon.service.ts`, `order-status.enum.ts`
  - 模块目录结构 (后端)：
    ```
    module/
      dto/
      entities/
      module.service.ts
      module.controller.ts
      module.module.ts
      module.service.spec.ts
    ```
- API 路由：`/api/v1/[module]/[action]`，RESTful 风格。
- 返回格式统一：
  ```json
  {
    "code": 0,
    "data": {},
    "message": "ok"
  }
  ```

---

## 7. Git 工作流 (单人 + AI)

- 分支策略：
  - `main` - 生产环境代码，只接受 Merge Request
  - `dev` - 持续集成开发
  - `feature/<模块名>` - 每个功能模块一个分支
- Commit 格式：`feat(miniapp): add coupon list page`
- **在你提交代码前，必须跑通 `npm run test` 和 `npm run lint`**。

---

## 8. AI 协作执行协议 (含强制测试验证)

当收到一个开发任务时，你必须严格按以下步骤执行，**任何一步未完成不得进入下一步**。

### 步骤 1：任务分析与风险定级
- 判断任务影响范围（是否涉及资金/支付/微信 API）。
- 输出 **风险等级**（P0 致命 / P1 严重 / P2 一般）。
- 如果涉及 P0 模块，必须在回复中明确声明并加强测试关注。

### 步骤 2：计划输出与测试点预埋
- 列出要修改/新建的文件清单，每文件说明作用。
- 同时列出 **必须覆盖的测试场景**（至少包含正常路径、异常路径、边界条件）。
- 标注核心逻辑文件，等待我批准计划。

### 步骤 3：增量开发与即时测试
- **每完成一个逻辑单元（函数/方法/接口），立即为其编写对应的单元测试**。
- 遵循 TDD 微循环：**写测试 → 写代码 → 运行测试 → 通过 → 下一单元**。
- 前端组件修改后，必须包含渲染测试和交互测试。
- 后端服务修改后，必须包含 Service 层单元测试，必要时加 Controller 层集成测试。
- 每完成一个文件，立即运行该文件的测试套件，确保无退化：
  - 后端：`npx jest --findRelatedTests <file> --coverage`
  - 前端：`npx jest --findRelatedTests <file>` (或对应测试运行器)

### 步骤 4：全量回归自测
- 所有单元开发完毕后，运行项目级全量测试：
  - 后端：`cd server && npm run test`
  - 管理后台：`cd admin && npm run test`
  - 小程序：`cd miniapp && npm run test`
- 同时运行 Lint 检查：`npm run lint`（各子项目单独运行或统一）。
- **目标**：全部通过，且新增代码覆盖率满足第 5 节要求。
- 如果失败，自动分析原因并修复，最多尝试 3 轮。3 轮后仍失败，输出详细错误报告，包括：
  - 失败的测试用例及错误栈
  - 你认为的根本原因
  - 需要我提供哪些额外信息或决策

### 步骤 5：验证报告与交付
- 输出一份 **测试验证总结**，包含：
  - 修改文件清单
  - 新增/修改的测试用例数量
  - 覆盖率报告截图（或关键数字）
  - 任何已知的测试失败或未覆盖边界（需明确说明风险）
- 新产生的环境变量/配置项提醒我配置。
- 任何未解决的疑虑或后续步骤建议。

---

## 9. 本地开发测试命令速查

```bash
# 安装全部依赖
npm install

# 启动后端 (开发模式)
cd server && npm run start:dev

# 启动管理后台
cd admin && npm run dev

# 启动小程序 (需配合微信开发者工具)
cd miniapp && npm run dev:weapp

# 运行后端所有测试
cd server && npm run test

# 运行后端单个文件测试
cd server && npx jest --findRelatedTests src/modules/order/order.service.ts --coverage

# 运行后端 e2e 测试
cd server && npm run test:e2e

# 运行管理后台测试
cd admin && npm run test

# 运行小程序测试
cd miniapp && npm run test

# 代码检查 (全项目)
npm run lint

# 代码格式化
npm run format
```

---

## 10. 环境变量清单 (.env.example)

```env
# 数据库
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=
DB_NAME=wemall

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=

# JWT
JWT_SECRET=
JWT_REFRESH_SECRET=

# 微信小程序
WX_APP_ID=
WX_APP_SECRET=

# 微信支付
WX_MCH_ID=
WX_API_KEY=
WX_PAY_SERIAL_NO=

# 物流查询 (快递100 等)
LOGISTICS_API_KEY=

# 管理后台默认管理员
ADMIN_EMAIL=
ADMIN_PASSWORD=
```

**任何新添加的环境变量必须同步更新此清单。**