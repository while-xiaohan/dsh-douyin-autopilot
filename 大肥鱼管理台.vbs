' 大肥鱼抖音助手 · 启动器（无黑窗）
Option Explicit
Dim sh, http, ok, chrome, appDir
Set sh = CreateObject("WScript.Shell")
appDir = "E:\AI\dafeiyu-douyin"
chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"

' 先看服务在不在，不在就拉起来
ok = False
On Error Resume Next
Set http = CreateObject("MSXML2.XMLHTTP")
http.open "GET", "http://127.0.0.1:8765/api/overview", False
http.send
If Err.Number = 0 And http.status = 200 Then ok = True
Err.Clear
On Error GoTo 0

If Not ok Then
  sh.CurrentDirectory = appDir
  sh.Run """" & "E:\Python\pythonw.exe" & """ webapp.py", 0, False
  WScript.Sleep 3500
End If

' 注意：启动器不再直接起后台。打开面板 3 秒后页面会弹确认框，
' 3 秒内没取消才自动启动后台（逻辑在 web/index.html 的 autoStartFlow）。

' 独立应用窗口（无地址栏、无标签页）
sh.Run """" & chrome & """ --app=http://127.0.0.1:8765 --window-size=1360,940 " & _
       "--user-data-dir=""" & appDir & "\.webapp-profile"" --no-first-run", 1, False
