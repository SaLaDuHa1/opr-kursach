$ErrorActionPreference = 'Stop'
$docx = 'C:\Users\user\Desktop\www\OPR_Kursach\report\Курсач ОПР (Ластовые правки полсе ОК) — итог.docx'
$pdf  = 'C:\Users\user\Desktop\www\OPR_Kursach\report\Курсач ОПР (Ластовые правки полсе ОК) — итог.pdf'

$started = $false
$word = $null
try {
    try {
        $word = [Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
        Write-Output 'attached to running Word'
    } catch {
        $word = New-Object -ComObject Word.Application
        $started = $true
        Write-Output 'started new Word instance'
    }
    $word.Visible = $false
    $word.DisplayAlerts = 0

    $doc = $word.Documents.Open($docx, $false, $false, $false)
    Write-Output ('opened, paragraphs: ' + $doc.Paragraphs.Count + ', shapes: ' + $doc.InlineShapes.Count)

    $doc.Fields.Update() | Out-Null
    if ($doc.TablesOfContents.Count -gt 0) {
        $doc.TablesOfContents.Item(1).Update()
        Write-Output 'TOC updated'
    } else {
        Write-Output 'no TOC found'
    }
    $doc.Repaginate()
    Write-Output ('pages: ' + $doc.ComputeStatistics(2))

    $doc.Save()
    $doc.ExportAsFixedFormat($pdf, 17, $false)
    Write-Output 'saved docx and pdf'
    $doc.Close(0)
} finally {
    if ($started -and $word -ne $null) {
        $word.Quit()
        Write-Output 'quit Word instance'
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
