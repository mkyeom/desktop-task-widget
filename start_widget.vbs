' Launch widget silently (for Startup folder registration)
Set shell = CreateObject("WScript.Shell")
shell.CurrentDirectory = "C:\Users\milvus\Desktop\mkyeom\tools\task-widget"
shell.Run """C:\Users\milvus\anaconda3\pythonw.exe"" widget.py", 0, False
