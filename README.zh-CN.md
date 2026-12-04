# Flint Remote

[English](README.md) · [安全规范](SECURITY.md) · [开发路线](docs/ROADMAP.md)

一个独立开源、可自托管、显式授权的 MCP 设备接入项目，复用 Desktop Commander 本地工具引擎。

**v0.2.0 是只读预览版，不是完整的远程终端控制产品。** 当前服务端仅监听回环地址；跨公网部署尚未验收。

## 快速体验

需要 Node.js 22.12+，在仓库目录执行：

```bash
npm ci --ignore-scripts
node src/cli.mjs init
node src/cli.mjs gateway
```

网关启动后，可打开本地设备管理页 http://127.0.0.1:8787/，输入私有配置中的管理员令牌，生成配对码、刷新设备列表和撤销授权。网页不持久保存令牌。也可在另一个终端生成一次性配对码：

```bash
node src/cli.mjs enroll
```

被控端先安装固定版本的上游工具（仅设备端需要）：

```bash
npm install --no-save --package-lock=false --ignore-scripts @wonderwhy-er/desktop-commander@0.3.4
```

选择已存在的、本人拥有的非敏感测试目录（例如 ./demo），启动设备端：

```bash
node src/cli.mjs connect --relay http://127.0.0.1:8787 --workspace ./demo
```

输入 YES 和配对码。Ctrl+C 断开并请求撤销当前设备授权；若断网导致撤销未确认，需要由网关管理员撤销。不会后台安装服务。

配对前可运行 `node src/cli.mjs doctor --workspace ./demo` 检查 Node.js、执行引擎和目录。

MCP 地址：`http://127.0.0.1:8787/mcp`。控制端令牌由 init 生成，存储在本地私有 gateway.json 中；不得共享管理员令牌。

| MCP 工具 | 功能 |
| --- | --- |
| list_devices | 查看已配对设备 |
| device_status | 检查在线状态 |
| list_workspace | 通过 Desktop Commander 查看设备端选定目录 |

## 架构

```mermaid
flowchart TD
    A["控制端 MCP 客户端"] <-->|"控制端身份认证"| B["Flint Gateway"]
    C["设备端前台适配器"] <-->|"主动请求 / 独立设备身份"| B
    C --> D["Desktop Commander 本地执行引擎"]
    D --> E["本地选择的测试目录"]
```

## 安全边界

一次性配对、独立凭据、显式本地同意、撤销授权、固定只读工具。不得绕过客户安全策略，不得公开暴露当前预览服务。完整终端权限、跨网 TLS 连接、持久化设备身份和独立安全验收仍是后续门槛。

MIT 许可证；与 Desktop Commander 官方远程服务独立。

## 设备安装包预览

Device package preview 工作流会构建包含固定版本本地执行引擎的 npm 压缩包。
工作流成功后，从 GitHub Actions 下载并解压产物，可使用 Node.js 22.12+ 在本地检查：

```bash
npm exec --yes --ignore-scripts --package=./flint-remote-device-preview-0.2.0.tgz -- flint-remote doctor
```

这是本地只读预览包，尚未发布 npm 正式版本或签名安装包。

## 独立账号中心

账号服务采用 Django，支持邀请码注册、登录和独立的个人设备目录。设备目录不代表真实机器在线或远程执行授权。参见 [账号中心预览](https://flintw.com/tools/flint-remote/account/login/) 和 [自托管文档](docs/account-service.md)。


### 设备状态登记（账号预览）

登录账号中心生成一次性状态登记码，再在授权设备下载并检查
[状态客户端](https://flintw.com/tools/flint-remote/status-client.mjs)，执行 `node status-client.mjs`。
客户端仅上报选择的标签、操作系统和状态时间，不支持远程命令或文件读取。
状态会话最长 8 小时，Ctrl+C 请求断开。此功能和本地只读 MCP 网关相互独立。

### Claude Code 账号状态查询

新增独立、可撤销的只读 MCP 授权（有效期 8 小时）。详见 [控制端配置](docs/claude-controller.md)。不包含公网命令执行。
