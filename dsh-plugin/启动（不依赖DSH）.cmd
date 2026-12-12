@echo off
chcp 65001 >nul
rem 抖音助手 · 不用 DSH 也能开
rem 用的是应用目录里的原装启动器：先探活、没跑就拉起后台，再用 Chrome 的“应用窗口”打开面板。
rem 服务是被 wscript 拉起来的，不属于 DSH 进程树，所以开着 DSH 或关掉 DSH 都不影响。
start "" wscript.exe "%~dp0..\大肥鱼管理台.vbs"
