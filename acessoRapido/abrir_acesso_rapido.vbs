Option Explicit

Dim fso, shell, baseDir, batPath, cmd
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
batPath = baseDir & "\abrir_acesso_rapido.bat"

If Not fso.FileExists(batPath) Then
  MsgBox "Arquivo nao encontrado: " & batPath, vbCritical, "Facilitador de Acesso"
  WScript.Quit 1
End If

cmd = "cmd.exe /c """ & batPath & """"
shell.Run cmd, 0, False
