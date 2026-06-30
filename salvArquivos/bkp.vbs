Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

scriptDir = FSO.GetParentFolderName(WScript.ScriptFullName)
batPath = Chr(34) & scriptDir & "\bkp.bat" & Chr(34)

WshShell.CurrentDirectory = scriptDir
WshShell.Run batPath, 0, True
