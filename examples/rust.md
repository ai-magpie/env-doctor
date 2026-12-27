# 样例：rust 环境

> 数据来自 2026-12-26 在 macOS（Darwin x86_64，zsh）上的真实只读检查，用户名与路径已脱敏。

**用户**：帮我看看 rust 环境

**env-doctor**：

能用，但有两个坑。

在用：rustc 1.92.0（rustup 装的，`~/.cargo/bin/rustc`），有新稳定版 1.101.0 可以升。

1. 终端里 `cargo` 正常，但脚本和 IDE 任务里找不到
   原因：`cargo` 的环境只在 `~/.zshenv` 和 `~/.bash_profile` 里加载；非交互 bash（`bash -c`）不读启动文件。
   证据：`env -i HOME=$HOME bash -c 'command -v cargo'` → 无输出
   修法：在脚本开头加 `source ~/.cargo/env`；或者给任务设 `BASH_ENV=~/.cargo/env`。

2. IDE 补全用不了
   原因：`~/.cargo/bin/rust-analyzer` 只是指向 rustup 的空壳，组件本身没装。
   证据：`rust-analyzer --version` → `error: Unknown binary 'rust-analyzer' in official toolchain`
   修法：`rustup component add rust-analyzer`

另外，磁盘只剩 9.6G（96% 已用），升大版本前先清一下。

其余正常：交互 zsh 和登录 bash 里 `rustc` / `cargo` 都正常；只有 rustup 一份安装，没有被系统旧版抢占 PATH。

需要我修吗？（两条命令：`rustup component add rust-analyzer`，再决定要不要 `rustup update`）
