# Export a .docx to PDF with Microsoft Word: powershell -File docs/pa2/tools/docx_to_pdf.ps1 path\to\file.docx
param([Parameter(Mandatory = $true)][string]$Docx)
$full = (Resolve-Path $Docx).Path
$pdf = [System.IO.Path]::ChangeExtension($full, ".pdf")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($full, $false, $true)
    $doc.ExportAsFixedFormat($pdf, 17)
    $doc.Close($false)
} finally {
    $word.Quit()
}
Write-Output $pdf
