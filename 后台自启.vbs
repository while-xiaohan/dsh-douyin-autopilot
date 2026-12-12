' 大肥鱼抖音助手 · 登录自启（无窗口，只起后台调度，不开面板）
' 电脑登录后先跑一轮，之后每 2 小时一轮；进程被关掉就不会再跑，下次启动重新计时。
Option Explicit
Dim sh
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "E:\AI\dafeiyu-douyin"
sh.Run """E:\Python\pythonw.exe"" runner.py", 0, False
