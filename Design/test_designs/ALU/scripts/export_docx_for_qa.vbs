Option Explicit
Dim app, doc, inputPath, outputPath
inputPath = WScript.Arguments(0)
outputPath = WScript.Arguments(1)
Set app = CreateObject("Word.Application")
app.Visible = False
app.DisplayAlerts = 0
app.AutomationSecurity = 3
Set doc = app.Documents.Open(inputPath, False, True, False)
doc.Repaginate
doc.ExportAsFixedFormat outputPath, 17
doc.Close False
app.Quit
Set doc = Nothing
Set app = Nothing
